from django.shortcuts import render
from rest_framework.views import APIView
from case.models import Case
from .serializers import CaseDetailSerializer
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import  api_view
from django.http import HttpResponse, Http404

class CaseDetail(APIView):
    def get(self, request, id=None):
        if id:
            case = Case.objects.filter(id = id).first()
            serializer = CaseDetailSerializer(case)
            return Response(serializer.data, status=status.HTTP_200_OK)

class CaseMetadataView(APIView):
    def get(self, request):
        pass


class CaseStatsView(APIView):
    def get(self, request):
        cases = Case.objects.all()
        total = cases.count()
        raw = cases.filter(status = 'raw').count()
        live = cases.filter(status = 'live').count()
        processing = cases.filter(status = 'processing').count()

        stats = {
            "total":total,
            "raw":raw,
            "live":live,
            "processing":processing
        }

        return Response(stats, status=status.HTTP_200_OK)

@api_view(['GET'])
def get_total_cases(request):
    total = Case.objects.count()
    return Response({"total":total}, status=status.HTTP_200_OK)
