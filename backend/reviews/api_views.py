from django.db.models import Prefetch
from rest_framework import generics

from .models import Brand, Industry, Review
from .pagination import BrandPageNumberPagination
from .serializers import BrandListSerializer, IndustrySerializer

ORDERING_MAP = {
    "average_rating": "computed_average_rating",
    "-average_rating": "-computed_average_rating",
    "review_count": "review_count",
    "-review_count": "-review_count",
    "name": "name",
    "-name": "-name",
}


class BrandListAPIView(generics.ListAPIView):
    """
    GET /api/brands/

    Query params:
      - industry: slug (repeatable) e.g. ?industry=retail&industry=finance
      - ordering: average_rating | -average_rating | review_count | -review_count | name | -name
      - page, page_size

    Top review snippet: highest rating, then newest published_at.
    """

    serializer_class = BrandListSerializer
    pagination_class = BrandPageNumberPagination

    def get_queryset(self):
        qs = Brand.objects.with_stats().select_related("industry")

        industry_slugs = self.request.query_params.getlist("industry")
        if industry_slugs:
            qs = qs.filter(industry__slug__in=industry_slugs)

        ordering = self.request.query_params.get("ordering", "name")
        qs = qs.order_by(ORDERING_MAP.get(ordering, "name"))

        # Prefetch ordered so serializer can take reviews[0] as "top".
        top_reviews = Review.objects.order_by("-rating", "-published_at")
        qs = qs.prefetch_related(
            Prefetch(
                "reviews",
                queryset=top_reviews,
                to_attr="prefetched_top_reviews",
            )
        )
        return qs


class IndustryListAPIView(generics.ListAPIView):
    """Helper endpoint so the React filter can load industry options."""

    queryset = Industry.objects.all()
    serializer_class = IndustrySerializer
    pagination_class = None
