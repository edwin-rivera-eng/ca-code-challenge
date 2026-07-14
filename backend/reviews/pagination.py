from rest_framework.pagination import PageNumberPagination


class BrandPageNumberPagination(PageNumberPagination):
    """
    Page-number pagination (page / page_size query params).

    Chosen over cursor pagination so the React list can deep-link to a page
    and surface "Page X of Y" without needing opaque cursors. Fine for this
    dataset size; would revisit with high-churn feeds.
    """

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50
