from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector, SearchHeadline
from django.db.models.expressions import RawSQL
from rest_framework.permissions import AllowAny
import re

from case.models import Case
from case.serializers import CaseMetadataSerializer, SearchCasesSerializer
from case.pagination import CasePagination
from logs.models import SearchLog
from config.utils import get_client_ip
from .swagger_schemas import search_query_parameters, search_responses


# ✅ Custom stopword list (can be moved to utils)
STOPWORDS = {
    'a', 'an', 'the', 'and', 'or', 'but', 'if', 'while', 'with', 'about',
    'against', 'between', 'into', 'through', 'during', 'before', 'after',
    'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under',
    'again', 'further', 'then', 'once', 'here', 'there', 'all', 'any',
    'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no',
    'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very',
    'can', 'will', 'just', 'don', 'should', 'now', 'of', 'for', 'at', 'by'
}


class SearchView(APIView):
    pagination_class = CasePagination
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=search_query_parameters,
    )
    def get(self, request):
        query = self.request.GET.get('q', '').strip().lower()
        division = self.request.GET.get('division', '')
        practice_area = self.request.GET.get('area', '')
        ponente = self.request.GET.get('ponente', '')
        sort_by = self.request.GET.get('sortBy', 'hit_count')
        order = self.request.GET.get('order', 'desc')
        date_from = self.request.GET.get('dateFrom', '')
        date_to = self.request.GET.get('dateTo', '')

        if not query:
            return Response({'message': 'query is required.'}, status=status.HTTP_400_BAD_REQUEST)

        if len(query) < 2:
            return Response(
                {'error': 'Search query must be at least 2 characters long.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # ✅ Tokenize and filter stopwords
        raw_words = re.findall(r'\b\w+\b', query)
        search_terms = [word for word in raw_words if word not in STOPWORDS]

        if not search_terms:
            return Response({'message': 'Query must contain at least one non-stop word.'}, status=status.HTTP_400_BAD_REQUEST)

        search_vector = (
            SearchVector("primary_title", weight='A') +
            SearchVector("full_text", weight='A')
        )

        search_query = SearchQuery(query)
        search_headline = SearchHeadline(
            "full_text",
            search_query,
            start_sel="<b class='headline'>",
            stop_sel="</b>",
            max_words=25,
            min_words=20,
            short_word=3,
            highlight_all=True,
            max_fragments=1
        )

        # ✅ Build dynamic hit count SQL
        hit_count_sql_parts = []
        sql_params = []
        for word in search_terms:
            hit_count_sql_parts.append("""
                (length(lower(full_text)) - length(replace(lower(full_text), lower(%s), ''))) / length(%s)
            """)
            sql_params.extend([word, word])
        hit_count_sql = " + ".join(hit_count_sql_parts)

        # Validate sort_by
        if sort_by not in ['hit_count', 'decision_date']:
            sort_by = 'hit_count'
        if order == 'desc':
            sort_by = f'-{sort_by}'

        cases_results = Case.objects.annotate(
            rank=SearchRank(search_vector, search_query),
            headline=search_headline,
            hit_count=RawSQL(hit_count_sql, sql_params)
        ).filter(rank__gt=0.001).order_by(sort_by).distinct()

        # ✅ Apply filters
        if practice_area:
            cases_results = cases_results.filter(practice_areas__name__icontains=practice_area)
        if division:
            cases_results = cases_results.filter(division__icontains=division)
        if ponente:
            cases_results = cases_results.filter(ponente__icontains=ponente)
        if date_from and date_to:
            cases_results = cases_results.filter(decision_date__lte=date_to, decision_date__gte=date_from)

        # ✅ Paginate and respond
        paginator = self.pagination_class()
        paginated_cases = paginator.paginate_queryset(cases_results, request)
        serializer = SearchCasesSerializer(paginated_cases, many=True)

        SearchLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            query=query,
            ip_address=get_client_ip(request)
        )

        return paginator.get_paginated_response(serializer.data)





# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status
# from drf_yasg.utils import swagger_auto_schema
# from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector, SearchHeadline
# from django.db.models.expressions import RawSQL


# from case.models import Case
# from case.serializers import CaseMetadataSerializer, SearchCasesSerializer
# from case.pagination import CasePagination
# from rest_framework.permissions import AllowAny

# from logs.models import SearchLog
# from config.utils import get_client_ip

# from .swagger_schemas import search_query_parameters, search_responses


# class SearchView(APIView):
#     pagination_class = CasePagination
#     permission_classes = [AllowAny]

#     @swagger_auto_schema(
#         manual_parameters=search_query_parameters,
#     )
#     def get(self, request):
#         query = self.request.GET.get('q','')
#         division = self.request.GET.get('division','')
#         practice_area = self.request.GET.get('area','')
#         ponente = self.request.GET.get('ponente','')
#         sort_by = self.request.GET.get('sortBy','hit_count')
#         order = self.request.GET.get('order','desc')
#         date_from = self.request.GET.get('dateFrom', '')
#         date_to = self.request.GET.get('dateTo', '')


#         if not query:
#             return Response({'message':'query is required.'}, status=status.HTTP_400_BAD_REQUEST)

#         if not query or len(query) < 2:  # Minimum search length
#             return Response(
#                 {'error': 'Search query must be at least 2 characters long.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )


#         search_vector = (
#             SearchVector("primary_title", weight='A') +
#             SearchVector("full_text", weight='A')
#             # SearchVector("keywords__text", weight='B')
#         )

#         search_query = SearchQuery(query)
#         search_headline = SearchHeadline(
#                 "full_text",
#                 search_query,
#                 start_sel="<b class='headline'>",
#                 stop_sel="</b>",
#                 max_words=25,
#                 min_words=20,
#                 short_word=3,
#                 highlight_all=True,
#                 max_fragments=1
#             )


#         word_hit_sql = """
#             (length(lower(full_text)) - length(replace(lower(full_text), lower(%s), ''))) / length(%s)
#         """

#         if sort_by not in ['hit_count', 'decision_date']:
#             sort_by = 'hit_count'
#         if order == 'desc':
#             sort_by = f'-{sort_by}'

#         cases_results = Case.objects.annotate(
#             rank=SearchRank(search_vector, search_query),
#             headline=search_headline,
#             hit_count=RawSQL(word_hit_sql, (query, query))
#         ).order_by(sort_by).distinct()


#         if practice_area:
#             cases_results = cases_results.filter(practice_areas__name__icontains = practice_area)
#         if division:
#             cases_results = cases_results.filter(division__icontains=division)
#         if ponente:
#             cases_results = cases_results.filter(ponente__icontains = ponente)

#         if date_from and date_to:
#             cases_results = cases_results.filter(decision_date__lte = date_to, decision_date__gte = date_from)

#         paginator = self.pagination_class()
#         paginated_cases = paginator.paginate_queryset(cases_results, request)
#         serializer = SearchCasesSerializer(paginated_cases, many=True)
#         SearchLog.objects.create(
#             user=request.user if request.user.is_authenticated else None,
#             query=query,
#             ip_address=get_client_ip(request)
#         )

#         return paginator.get_paginated_response(serializer.data)



# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status
# from drf_yasg.utils import swagger_auto_schema
# from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector, SearchHeadline
# from django.db.models.expressions import RawSQL


# from case.models import Case
# from case.serializers import CaseMetadataSerializer, SearchCasesSerializer
# from case.pagination import CasePagination
# from rest_framework.permissions import AllowAny

# from logs.models import SearchLog
# from config.utils import get_client_ip

# from .swagger_schemas import search_query_parameters, search_responses


# class SearchView(APIView):
#     pagination_class = CasePagination
#     permission_classes = [AllowAny]

#     @swagger_auto_schema(
#         manual_parameters=search_query_parameters,
#     )
#     def get(self, request):
#         query = self.request.GET.get('q','')
#         division = self.request.GET.get('division','')
#         practice_area = self.request.GET.get('area','')
#         ponente = self.request.GET.get('ponente','')
#         sort_by = self.request.GET.get('sortBy','hit_count')
#         order = self.request.GET.get('order','desc')
#         date_from = self.request.GET.get('dateFrom', '')
#         date_to = self.request.GET.get('dateTo', '')


#         if not query:
#             return Response({'message':'query is required.'}, status=status.HTTP_400_BAD_REQUEST)

#         if not query or len(query) < 2:  # Minimum search length
#             return Response(
#                 {'error': 'Search query must be at least 2 characters long.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )


#         search_vector = SearchVector("primary_title","full_text")
#         search_query = SearchQuery(query)
#         search_headline = SearchHeadline(
#                 "full_text",
#                 search_query,
#                 start_sel="<b class='headline'>",
#                 stop_sel="</b>",
#                 max_words=25,
#                 min_words=20,
#                 short_word=3,
#                 highlight_all=True,
#                 max_fragments=1
#             )


#         word_hit_sql = """
#             (length(lower(full_text)) - length(replace(lower(full_text), lower(%s), ''))) / length(%s)
#         """

#         if sort_by not in ['hit_count', 'decision_date']:
#             sort_by = 'hit_count'
#         if order == 'desc':
#             sort_by = f'-{sort_by}'


#         cases_results =Case.objects.annotate(rank=SearchRank(search_vector, search_query)).annotate(headline = search_headline,

#          hit_count=RawSQL(word_hit_sql, (query, query))
#         ).filter(rank__gte = 0.001).order_by(sort_by)


#         if practice_area:
#             cases_results = cases_results.filter(practice_areas__name__icontains = practice_area)
#         if division:
#             cases_results = cases_results.filter(division__icontains=division)
#         if ponente:
#             cases_results = cases_results.filter(ponente__icontains = ponente)

#         if date_from and date_to:
#             cases_results = cases_results.filter(decision_date__lte = date_to, decision_date__gte = date_from)

#         paginator = self.pagination_class()
#         paginated_cases = paginator.paginate_queryset(cases_results, request)
#         serializer = SearchCasesSerializer(paginated_cases, many=True)
#         SearchLog.objects.create(
#             user=request.user if request.user.is_authenticated else None,
#             query=query,
#             ip_address=get_client_ip(request)
#         )

#         return paginator.get_paginated_response(serializer.data)
