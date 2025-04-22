from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, pagination
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector, SearchHeadline
from django.db.models.expressions import RawSQL
from django.db import connection
import time

from case.models import Case
from case.serializers import CaseSerializer

class CasePagination(pagination.PageNumberPagination):
    page_size = 10
    max_page_size=20
    page_size_query_param = 'page_size'
    page_query_param = 'page'
    def get_paginated_response(self, data):
        return Response({
            'links': {
                'next': self.get_next_link(),
                'previous': self.get_previous_link()
            },
            'total_pages': self.page.paginator.num_pages,
            'current_page': self.page.number,
            'has_next': self.page.has_next(),
            'has_previous': self.page.has_previous(),
            'count': self.page.paginator.count,
            'results': data
        },status=status.HTTP_200_OK)

class SearchView(APIView):
    pagination_class = CasePagination
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                "q", openapi.IN_QUERY,
                description="Search keyword",
                type=openapi.TYPE_STRING,
                required=False
            )
        ],
        responses={200: "List of matching cases and statutes"}
    )
    def get(self, request):
        query = self.request.GET.get('q','')


        #Filters
        division = self.request.GET.get('division','')
        practice_area = self.request.GET.get('practice_area','')
        ponente = self.request.GET.get('ponente','')

        #Sort
        sort_by = self.request.GET.get('sortBy','hit_count')
        order = self.request.GET.get('order','desc')

        if order == 'desc':
            sort_by = f'-{sort_by}'

        print(sort_by)


        search_vector = SearchVector("title","full_text")
        search_query = SearchQuery(query)
        search_headline = SearchHeadline(
                "full_text",
                search_query,
                start_sel="<b>",
                stop_sel="</b>",
                max_words=25,
                min_words=20,
                short_word=3,
                highlight_all=True,
                max_fragments=1
            )

        word_hit_sql = """
            (length(lower(full_text)) - length(replace(lower(full_text), lower(%s), ''))) / length(%s)
        """


        cases_results =Case.objects.annotate(rank=SearchRank(search_vector, search_query)).annotate(headline = search_headline,
         hit_count=RawSQL(word_hit_sql, (query, query))
        ).filter(rank__gte = 0.001).order_by(sort_by)


        # if division:
        #     cases_results = cases_results.filter(division__icontains=division)
        # if practice_area:
        #     cases_results = cases_results.filter(practice_area__name__icontains = practice_area)
        # if ponente:
        #     cases_results = cases_results.filter(ponente__icontains = ponente)



        for p in cases_results:
            print(p)
        paginator = self.pagination_class()
        paginated_cases = paginator.paginate_queryset(cases_results, request)
        serializer = CaseSerializer(paginated_cases, many=True)

        return paginator.get_paginated_response(serializer.data)
