from rest_framework import serializers

from .models import Brand, Industry, Review


class IndustrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Industry
        fields = ("id", "name", "slug")


class TopReviewSnippetSerializer(serializers.ModelSerializer):
    excerpt = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ("title", "slug", "rating", "reviewer_name", "excerpt")

    def get_excerpt(self, obj: Review) -> str:
        text = " ".join(obj.body.split())
        if len(text) <= 160:
            return text
        return text[:157].rstrip() + "…"


class BrandListSerializer(serializers.ModelSerializer):
    industry = IndustrySerializer(read_only=True)
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.IntegerField(read_only=True)
    top_review = serializers.SerializerMethodField()

    class Meta:
        model = Brand
        fields = (
            "name",
            "slug",
            "industry",
            "average_rating",
            "review_count",
            "short_description",
            "top_review",
        )

    def get_average_rating(self, obj: Brand):
        rating = getattr(obj, "computed_average_rating", None)
        if rating is None:
            return None
        return round(float(rating), 1)

    def get_top_review(self, obj: Brand):
        """
        "Top" review = highest rating, then most recently published as a
        tie-breaker. Attached by the view via prefetch to avoid N+1.
        """
        reviews = getattr(obj, "prefetched_top_reviews", None)
        if reviews is not None:
            review = reviews[0] if reviews else None
        else:
            review = (
                obj.reviews.order_by("-rating", "-published_at").first()
            )
        if not review:
            return None
        return TopReviewSnippetSerializer(review).data
