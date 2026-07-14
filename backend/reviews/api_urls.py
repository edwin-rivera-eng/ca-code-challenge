from django.urls import path

from .api_views import BrandListAPIView, IndustryListAPIView

urlpatterns = [
    path("brands/", BrandListAPIView.as_view(), name="api-brand-list"),
    path("industries/", IndustryListAPIView.as_view(), name="api-industry-list"),
]
