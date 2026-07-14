"""
Idempotent WordPress → Django content import.

Usage:
  python manage.py import_wordpress
  python manage.py import_wordpress --base-url http://localhost:8080/wp-json/wp/v2

Strategy: hit the WP REST API (ACF already exposed under `acf`), upsert by
`wp_id` via update_or_create. Safe to re-run — never creates duplicate rows.

At 100x scale I'd switch to direct MariaDB reads (or paginated REST with
bulk_create/bulk_update batches) and track a last-synced watermark.
"""

from __future__ import annotations

import html
import re
from datetime import datetime
from typing import Any

import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from reviews.models import Brand, Industry, Review, Reviewer


def strip_html(value: str) -> str:
    if not value:
        return ""
    text = BeautifulSoup(value, "html.parser").get_text(" ", strip=True)
    return html.unescape(text)


def make_short_description(html_content: str, word_limit: int = 22) -> str:
    words = strip_html(html_content).split()
    if len(words) <= word_limit:
        return " ".join(words)
    return " ".join(words[:word_limit]) + "…"


def parse_wp_datetime(value: str):
    dt = parse_datetime(value)
    if dt is None:
        dt = datetime.fromisoformat(value)
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.utc)
    return dt


def fetch_all(session: requests.Session, url: str, params: dict | None = None) -> list[dict]:
    """Follow WP page headers until every item is collected."""
    params = dict(params or {})
    params.setdefault("per_page", 100)
    page = 1
    results: list[dict] = []

    while True:
        params["page"] = page
        response = session.get(url, params=params, timeout=30)
        if response.status_code == 400 and page > 1:
            # WP returns 400 when page is out of range.
            break
        response.raise_for_status()
        batch = response.json()
        if not batch:
            break
        results.extend(batch)
        total_pages = int(response.headers.get("X-WP-TotalPages", "1"))
        if page >= total_pages:
            break
        page += 1
    return results


class Command(BaseCommand):
    help = "Import brands, reviews, industries, and reviewers from the WordPress REST API (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--base-url",
            default=None,
            help="WP REST root, e.g. http://localhost:8080/wp-json/wp/v2",
        )

    def handle(self, *args, **options):
        base = (options["base_url"] or settings.WP_API_BASE).rstrip("/")
        self.stdout.write(f"Importing from {base} …")

        session = requests.Session()
        session.headers.update({"Accept": "application/json"})

        try:
            industries = fetch_all(session, f"{base}/industry")
            users = fetch_all(session, f"{base}/users", {"per_page": 100})
            brands = fetch_all(session, f"{base}/brands")
            reviews = fetch_all(session, f"{base}/reviews")
        except requests.RequestException as exc:
            raise CommandError(
                f"Failed to reach WordPress API at {base}: {exc}\n"
                "Is `docker compose up` running?"
            ) from exc

        with transaction.atomic():
            industry_by_wp = self._upsert_industries(industries)
            reviewer_by_wp = self._upsert_reviewers(users)
            brand_by_wp = self._upsert_brands(brands, industry_by_wp)
            self._upsert_reviews(reviews, brand_by_wp, reviewer_by_wp)

        self.stdout.write(
            self.style.SUCCESS(
                f"Done. industries={Industry.objects.count()} "
                f"reviewers={Reviewer.objects.count()} "
                f"brands={Brand.objects.count()} "
                f"reviews={Review.objects.count()}"
            )
        )

    def _upsert_industries(self, items: list[dict[str, Any]]) -> dict[int, Industry]:
        mapping: dict[int, Industry] = {}
        for item in items:
            obj, _ = Industry.objects.update_or_create(
                wp_id=item["id"],
                defaults={
                    "name": html.unescape(item["name"]),
                    "slug": item["slug"],
                },
            )
            mapping[item["id"]] = obj
        self.stdout.write(f"  industries: {len(mapping)}")
        return mapping

    def _upsert_reviewers(self, items: list[dict[str, Any]]) -> dict[int, Reviewer]:
        mapping: dict[int, Reviewer] = {}
        for item in items:
            # Skip empty scaffolding; keep admin + reviewer accounts.
            slug = item.get("slug") or f"user-{item['id']}"
            obj, _ = Reviewer.objects.update_or_create(
                wp_id=item["id"],
                defaults={
                    "display_name": html.unescape(item.get("name") or slug),
                    "slug": slug,
                },
            )
            mapping[item["id"]] = obj
        self.stdout.write(f"  reviewers: {len(mapping)}")
        return mapping

    def _upsert_brands(
        self,
        items: list[dict[str, Any]],
        industry_by_wp: dict[int, Industry],
    ) -> dict[int, Brand]:
        mapping: dict[int, Brand] = {}
        for item in items:
            acf = item.get("acf") or {}
            industry_ids = item.get("industry") or []
            industry = industry_by_wp.get(industry_ids[0]) if industry_ids else None
            yoast = item.get("yoast_head_json") or {}

            content_html = (item.get("content") or {}).get("rendered") or ""
            title = html.unescape((item.get("title") or {}).get("rendered") or "")

            obj, _ = Brand.objects.update_or_create(
                wp_id=item["id"],
                defaults={
                    "name": title,
                    "slug": item["slug"],
                    "description": content_html,
                    "short_description": make_short_description(content_html),
                    "website_url": acf.get("website_url") or "",
                    "founded_year": acf.get("founded_year") or None,
                    "headquarters": acf.get("headquarters") or "",
                    "industry": industry,
                    "seo_title": yoast.get("title") or "",
                    "seo_description": yoast.get("description") or "",
                    "published_at": parse_wp_datetime(item["date_gmt"]),
                    "updated_at": parse_wp_datetime(item["modified_gmt"]),
                },
            )
            mapping[item["id"]] = obj
        self.stdout.write(f"  brands: {len(mapping)}")
        return mapping

    def _upsert_reviews(
        self,
        items: list[dict[str, Any]],
        brand_by_wp: dict[int, Brand],
        reviewer_by_wp: dict[int, Reviewer],
    ) -> None:
        created_or_updated = 0
        skipped = 0
        for item in items:
            acf = item.get("acf") or {}
            brand_wp_id = acf.get("brand")
            brand = brand_by_wp.get(int(brand_wp_id)) if brand_wp_id else None
            if brand is None:
                skipped += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"  skip review wp_id={item['id']}: missing brand {brand_wp_id}"
                    )
                )
                continue

            title = html.unescape((item.get("title") or {}).get("rendered") or "")
            body_html = (item.get("content") or {}).get("rendered") or ""
            # Store readable plain-ish body; keep paragraphs as newlines.
            body = strip_html(body_html.replace("</p>", "</p>\n"))
            body = re.sub(r"\n{3,}", "\n\n", body).strip()

            author_id = item.get("author")
            Review.objects.update_or_create(
                wp_id=item["id"],
                defaults={
                    "title": title,
                    "slug": item["slug"],
                    "body": body,
                    "rating": int(acf.get("rating") or 0),
                    "reviewer_name": acf.get("reviewer_name") or "",
                    "reviewer_location": acf.get("reviewer_location") or "",
                    "brand": brand,
                    "author": reviewer_by_wp.get(author_id),
                    "published_at": parse_wp_datetime(item["date_gmt"]),
                    "updated_at": parse_wp_datetime(item["modified_gmt"]),
                },
            )
            created_or_updated += 1
        self.stdout.write(f"  reviews: {created_or_updated} (skipped={skipped})")
