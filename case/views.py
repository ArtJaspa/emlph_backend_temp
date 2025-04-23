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
        if not id:
            raise Http404("Case ID not provided")

        case = Case.objects.filter(id=id).first()
        if not case:
            raise Http404("Case not found")

        return HttpResponse(case.raw_xml, content_type="application/xml")
        cases = Case.objects.all()
        serializer = CaseDetailSerializer(cases, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class CaseMetadataView(APIView):
    def get(self, request):
        pass


class CaseStatsView(APIView):
    def get(self, request):
        total = Case.objects.count()
        return

@api_view(['GET'])
def get_total_cases(request):
    total = Case.objects.count()
    return Response({"total":total}, status=status.HTTP_200_OK)
