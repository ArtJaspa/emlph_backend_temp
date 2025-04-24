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
        case_id = data.get('case_id')
        target_text = data.get('text')

        if not case_id or not target_text:
             return Response({'error':'Missing required fields.', "detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


        case_to_link = Case.objects.filter(id = case_id).first()
        current_case = Case.objects.filter(id = id).first()

        if not case_to_link:
            return Response({'error':'Case to link not found.', "detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        if not current_case:
            return Response({'error':'Current case not found.', "detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        updated = False
        try:
            root = ET.fromstring(current_case.raw_xml)
            ns = {'phillaw': 'redphil/resources/schema'}
            refs = root.findall('.//phillaw:ref', ns)
            for ref in refs:
                ref_text = ''.join(ref.itertext()).strip()
                if ref_text == target_text:
                    ref.set('href', f"/cases/{case_to_link.id}/")
                    # ref.set('class', "internal-citation")
                    updated_xml = ET.tostring(root, encoding='unicode')
                    current_case.raw_xml = updated_xml
                    current_case.save()
                    updated = True
            if not updated:
                return Response({'error':'Target not found', "detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ET.ParseError as e:
             return Response({"error": "Invalid XML", "detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as error:
            return Response({'error':'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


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

#Create a new ref tag in xml to mark it as citation but empty href only
@api_view(['POST'])
def add_new_ref_citation(request, case_id):

    return Response(status=status.HTTP_204_NO_CONTENT)
