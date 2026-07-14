from django.shortcuts import get_object_or_404, render

from .models import Brand, Review


def home(request):
    featured_brands = (
        Brand.objects.with_stats()
        .select_related("industry")
        .order_by("-computed_average_rating")[:6]
    )
    recent_reviews = Review.objects.select_related("brand")[:6]
    return render(
        request,
        "reviews/home.html",
        {
            "featured_brands": featured_brands,
            "recent_reviews": recent_reviews,
        },
    )


def brand_list(request):
    """SSR shell that mounts the React <BrandList /> component."""
    return render(request, "reviews/brand_list.html")


def brand_detail(request, slug):
    brand = get_object_or_404(
        Brand.objects.with_stats().select_related("industry"),
        slug=slug,
    )
    reviews = brand.reviews.select_related("author").all()
    return render(
        request,
        "reviews/brand_detail.html",
        {"brand": brand, "reviews": reviews},
    )


def review_detail(request, slug):
    review = get_object_or_404(
        Review.objects.select_related("brand", "author"),
        slug=slug,
    )
    return render(request, "reviews/review_detail.html", {"review": review})
