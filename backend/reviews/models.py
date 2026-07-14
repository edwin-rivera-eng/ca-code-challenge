from django.db import models
from django.db.models import Avg, Count


class Industry(models.Model):
    """WP taxonomy term `industry` mapped to a first-class table."""

    wp_id = models.PositiveIntegerField(unique=True, help_text="WordPress term_id")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "industries"

    def __str__(self) -> str:
        return self.name


class Reviewer(models.Model):
    """
    WP user who authored reviews. Separate from Django auth users —
    we are not migrating login/auth, only the reviewer identity.
    """

    wp_id = models.PositiveIntegerField(unique=True, help_text="WordPress user id")
    display_name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=150, unique=True)

    class Meta:
        ordering = ["display_name"]

    def __str__(self) -> str:
        return self.display_name


class BrandQuerySet(models.QuerySet):
    def with_stats(self):
        return self.annotate(
            review_count=Count("reviews", distinct=True),
            computed_average_rating=Avg("reviews__rating"),
        )


class Brand(models.Model):
    """
    Clean relational stand-in for the WP `brand` CPT + ACF profile fields.

    average_rating is NOT stored. Source of truth is Review.rating aggregates
    (see BrandQuerySet.with_stats). The WP ACF `average_rating` is ignored on
    import so Django never drifts from the review set.
    """

    wp_id = models.PositiveIntegerField(unique=True, help_text="WordPress post id")
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    short_description = models.TextField(
        blank=True,
        help_text="Plain-text excerpt used on cards / API list rows",
    )
    website_url = models.URLField(blank=True)
    founded_year = models.PositiveIntegerField(null=True, blank=True)
    headquarters = models.CharField(max_length=255, blank=True)
    industry = models.ForeignKey(
        Industry,
        on_delete=models.PROTECT,
        related_name="brands",
        null=True,
        blank=True,
    )
    # Yoast title/description only — rest of yoast_* postmeta dropped.
    seo_title = models.CharField(max_length=255, blank=True)
    seo_description = models.TextField(blank=True)
    published_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    objects = BrandQuerySet.as_manager()

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Review(models.Model):
    """
    WP `review` CPT + ACF fields.

    reviewer_name / reviewer_location are denormalized snapshots of what was
    written on the review (as in WP ACF). `author` links to the WP user who
    posted it when that user was imported.
    """

    wp_id = models.PositiveIntegerField(unique=True, help_text="WordPress post id")
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    body = models.TextField()
    rating = models.PositiveSmallIntegerField()
    reviewer_name = models.CharField(max_length=150, blank=True)
    reviewer_location = models.CharField(max_length=150, blank=True)
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name="reviews")
    author = models.ForeignKey(
        Reviewer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
    )
    published_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        ordering = ["-published_at"]

    def __str__(self) -> str:
        return self.title
