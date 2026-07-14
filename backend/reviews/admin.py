from django.contrib import admin

from .models import Brand, Industry, Review, Reviewer


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "wp_id")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Reviewer)
class ReviewerAdmin(admin.ModelAdmin):
    list_display = ("display_name", "slug", "wp_id")
    search_fields = ("display_name", "slug")


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "industry", "headquarters", "wp_id")
    list_filter = ("industry",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("title", "brand", "rating", "reviewer_name", "published_at")
    list_filter = ("rating", "brand")
    search_fields = ("title", "reviewer_name", "slug")
