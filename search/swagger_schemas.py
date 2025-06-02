# swagger_schemas.py
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from case.serializers import SearchCasesSerializer

search_query_parameters = [
    openapi.Parameter(
        "q",
        openapi.IN_QUERY,
        description="Search keyword (min 2 chars, max 200 chars)",
        type=openapi.TYPE_STRING,
        required=True
    ),
    openapi.Parameter(
        "division",
        openapi.IN_QUERY,
        description="Filter by division",
        type=openapi.TYPE_STRING,
        required=False
    ),
    openapi.Parameter(
        "area",
        openapi.IN_QUERY,
        description="Filter by practice area",
        type=openapi.TYPE_STRING,
        required=False
    ),
    openapi.Parameter(
        "ponente",
        openapi.IN_QUERY,
        description="Filter by ponente",
        type=openapi.TYPE_STRING,
        required=False
    ),
    openapi.Parameter(
        "sortBy",
        openapi.IN_QUERY,
        description="Sort field (hit_count, decision_date, rank)",
        type=openapi.TYPE_STRING,
        default="hit_count",
        enum=['hit_count', 'decision_date', 'rank']
    ),
    openapi.Parameter(
        "order",
        openapi.IN_QUERY,
        description="Order (asc or desc)",
        type=openapi.TYPE_STRING,
        default="desc",
        enum=['asc', 'desc']
    ),
]

search_responses = {
    200: openapi.Response(
        description="Successful response with paginated search results",
        schema=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'links': openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'next': openapi.Schema(type=openapi.TYPE_STRING, format='uri', nullable=True),
                        'previous': openapi.Schema(type=openapi.TYPE_STRING, format='uri', nullable=True),
                    }
                ),
                'total_pages': openapi.Schema(type=openapi.TYPE_INTEGER),
                'current_page': openapi.Schema(type=openapi.TYPE_INTEGER),
                'has_next': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                'has_previous': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                'count': openapi.Schema(type=openapi.TYPE_INTEGER),
                'results': openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Items(type=openapi.TYPE_OBJECT)  # Fallback object
                )
            }
        )
    ),
    400: openapi.Response(
        description="Bad Request - Invalid parameters",
        examples={
            "application/json": {
                "error": "Search query must be at least 2 characters long."
            }
        }
    ),
    500: openapi.Response(
        description="Internal Server Error",
        examples={
            "application/json": {
                "error": "An error occurred while processing your search"
            }
        }
    )
}
