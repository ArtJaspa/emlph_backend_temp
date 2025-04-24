from django.shortcuts import render
from rest_framework.views import APIView
from case.models import Case
from .serializers import CaseDetailSerializer
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import  api_view
from django.http import HttpResponse, Http404

from xml.etree import ElementTree as ET

class CaseDetail(APIView):
    def get(self, request, id):
        case = Case.objects.filter(id = id).first()
        serializer = CaseDetailSerializer(case)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, id):
        data = request.data
        case_id = data['case_id']
        target_text = data['text']

        case_to_link = Case.objects.filter(id = case_id).first()
        current_case = Case.objects.filter(id = id).first()
        if not case_to_link:
            print('NOt found')
        if not current_case:
            print('NOtr found')

        ns = {'phillaw': 'redphil/resources/schema'}
        root = ET.fromstring(current_case.raw_xml)
        refs = root.findall('.//phillaw:ref', ns)
        for ref in refs:
            ref_text = ''.join(ref.itertext()).strip()
            if ref_text == target_text:
                ref.set('href', f"/cases/{case_to_link.id}/")
                print('UPDATED')
                updated_xml = ET.tostring(root, encoding='unicode')
                current_case.raw_xml = updated_xml
                current_case.save()


        return Response(status=status.HTTP_204_NO_CONTENT)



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
