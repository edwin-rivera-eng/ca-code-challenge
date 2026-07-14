# Brand Reviews — WordPress → Django Migration

Django replacement for the seeded WordPress consumer-reviews site, plus a React `<BrandList />` and an SCSS source tree.

WordPress source docs (Docker stack, seed data): see [WORDPRESS.md](WORDPRESS.md). Challenge brief: [CHALLENGE.md](CHALLENGE.md).

## Quick start

### 1. WordPress source (for migration)

```bash
cp .env.example .env   # if not already present
docker compose up -d
# wait ~20s — site at http://localhost:8080
```

### 2. Django app

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

cd backend
python manage.py migrate
python manage.py import_wordpress   # requires WP on :8080
python manage.py runserver
```

- Home: http://127.0.0.1:8000/
- Brand detail: http://127.0.0.1:8000/brand/urbanretail-co/
- Review detail: http://127.0.0.1:8000/review/return-policy-is-generous-with-caveats/
- Brand list (React): http://127.0.0.1:8000/brand/
- API: http://127.0.0.1:8000/api/brands/

### 3. React `<BrandList />` (dev or rebuild)

Production assets are already built into `frontend/dist/` and served by Django staticfiles. To rebuild:

```bash
cd frontend/brand-list
npm install
npm run build
```

Dev server (proxies `/api` → Django):

```bash
# terminal A
cd backend && python manage.py runserver

# terminal B
cd frontend/brand-list && npm run dev
```

### 4. Compile SCSS

```bash
npx sass frontend/scss/main.scss backend/static/css/theme.css --no-source-map
```

Structure lives under `frontend/scss/` (tokens → base → layout → components). Output is served as `static/css/theme.css`.

---

## Migration

```bash
cd backend
python manage.py import_wordpress
# optional:
python manage.py import_wordpress --base-url http://localhost:8080/wp-json/wp/v2
```

**How it works:** paginated WP REST pulls (`/industry`, `/users`, `/brands`, `/reviews`), then `update_or_create` keyed on `wp_id`. Re-runs update rows in place — no duplicates.

**Scale note:** at 100× I’d swap REST for direct MariaDB reads (or batched export), use `bulk_create` / `bulk_update`, and track a sync watermark.

---

## API — `GET /api/brands/`

| Param | Behavior |
|-------|----------|
| `industry` | Repeatable slug filter (`?industry=retail&industry=finance`) |
| `ordering` | `average_rating`, `-average_rating`, `review_count`, `-review_count`, `name`, `-name` |
| `page`, `page_size` | Page-number pagination (default 10, max 50) |

Each row: `name`, `slug`, `industry`, `average_rating`, `review_count`, `short_description`, `top_review`.

**Top review:** highest `rating`, then newest `published_at` as tie-breaker. Snippet is a ≤160-char plain-text excerpt.

Helper: `GET /api/industries/` for filter options.

---

## Modeling decisions

1. **Average rating is derived, not stored.** WP’s ACF `average_rating` is ignored on import. `BrandQuerySet.with_stats()` annotates `Avg(reviews__rating)`. Avoids drift between denormalized ACF and the review set. If listing volume grew, I’d add a cached column updated on review save/delete.

2. **Reviewers are a `Reviewer` model, not Django auth users.** No login to migrate. Reviews still keep denormalized `reviewer_name` / `reviewer_location` (the ACF snapshot at submit time) plus an optional FK to `Reviewer` (WP author).

3. **Postmeta → first-class vs dropped.** Kept as columns: `website_url`, `founded_year`, `headquarters`, and Yoast `seo_title` / `seo_description`. Dropped: ACF internals, the rest of `_yoast_wpseo_*`, and WP’s denormalized `average_rating`.

4. **API:** DRF + page-number pagination. Page numbers make URL-synced React state trivial; fine for this dataset.

5. **`<BrandList />`:** vanilla CSS (theme CSS variables) over Tailwind/styled-components — one component, no design-system lock-in. Filter/sort/page mirrored to the query string.

6. **SCSS:** tokens in `_tokens.scss`, element defaults in `_base.scss`, layout primitives separate from one partial per UI surface under `components/`.

### With more time

- Soft-delete / orphan cleanup when WP removes content
- Tests for import idempotency and API filters
- SSR brand archive as progressive enhancement alongside React
- Cached average rating with invalidation

### AI defaults I pushed back on

- Did not mirror `wp_posts` / EAV postmeta — relational schema instead
- Did not treat ACF `average_rating` as source of truth
- Did not put reviewers on `django.contrib.auth.User`

---

## Layout

```
backend/                 Django project (config + reviews app)
frontend/
  scss/                  Theme SCSS source
  brand-list/            Vite + React <BrandList />
  dist/                  Built JS/CSS served by Django
reference/theme.css      Compiled WP CSS (do not edit)
WORDPRESS.md             Original WP Docker/source README
CHALLENGE.md             Assignment brief
```
