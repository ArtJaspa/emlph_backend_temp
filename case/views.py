from django.shortcuts import render
from rest_framework.views import APIView
from case.models import (
    Case,
    PracticeArea
)
from .serializers import CaseDetailSerializer
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import  api_view
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404
from .utils import (
    create_new_ref_to_xml
)

from xml.etree import ElementTree as ET

class CaseDetail(APIView):
    def get(self, request, id):
        case = Case.objects.filter(id = id).first()
        serializer = CaseDetailSerializer(case, context={"request":request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, id):
        data = request.data
        case_id = data.get('case_id')
        target_text = data.get('target_text')
        opinion = data.get('opinion') or ''
        jurisdiction = data.get('jurisdiction') or ''
        alt_cite = data.get('alt_cite') or ''
        treatment = data.get('treatment') or ''


        if not case_id or not target_text:
             return Response({'error':'Missing required fields.'}, status=status.HTTP_400_BAD_REQUEST)

        if treatment and treatment.lower().strip() not in ['cited','criticized','discussed','overruled_by_law','overruled']:
            return Response({'error':'Invalid opinion type'}, status=status.HTTP_400_BAD_REQUEST)


        case_to_link = Case.objects.filter(id = case_id).first()
        current_case = Case.objects.filter(id = id).first()

        if not case_to_link:
            return Response({'error':'Case to link not found.'}, status=status.HTTP_400_BAD_REQUEST)
        if not current_case:
            return Response({'error':'Current case not found.'}, status=status.HTTP_400_BAD_REQUEST)

        updated = False
        try:
            root = ET.fromstring(current_case.raw_xml)
            ns = {'phillaw': 'redphil/resources/schema'}
            refs = root.findall('.//phillaw:ref', ns)
            for ref in refs:
                ref_text = ''.join(ref.itertext()).strip()
                if ref_text == target_text:
                    ref.set('href', f"/cases/{case_to_link.id}/")
                    ref.set('opinion', opinion.lower().strip())
                    ref.set('doc-id', current_case.id)
                    ref.set('jurisdiction', jurisdiction.lower().strip())
                    ref.set('alt-cite', alt_cite.lower().strip())
                    ref.set('treatment', treatment.lower().strip() if treatment else "cited")

                    if treatment.lower() == 'cited':
                        current_case.cited_count = current_case.cited_count + 1
                    elif treatment.lower() == 'discussed':
                        current_case.discussed_count = current_case.discussed_count + 1
                    elif treatment.lower() == 'criticized':
                        current_case.criticized_count = current_case.criticized_count + 1
                    elif treatment.lower() == 'overruled_by_law':
                        current_case.overruled_by_law_count = current_case.overruled_by_law_count + 1
                    elif treatment.lower() == 'overruled':
                        current_case.overruled_count = current_case.overruled_count + 1

                    updated_xml = ET.tostring(root, encoding='unicode')
                    current_case.raw_xml = updated_xml
                    current_case.save()
                    updated = True
            if not updated:
                return Response({'error':'Target not found', "detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
            return Response({'message':'successful'},status=status.HTTP_201_CREATED)
        except ET.ParseError as e:
             return Response({"error": "Invalid XML",}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as error:
            return Response({'error':'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CaseCitationsView(APIView):
    def get(self, request, case_id):
        pass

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
    case = Case.objects.filter(id = case_id).first()
    target_text = request.data.get('target_text')
    if not target_text:
        return Response({'error':'Target text is required.'}, status=status.HTTP_400_BAD_REQUEST)
    if case is None:
        return Response({'error':'Case is not found'}, status=status.HTTP_400_BAD_REQUEST)

    xml_root =create_new_ref_to_xml(case.raw_xml, target_text)
    if not xml_root:
        return Response({'error':'Failed to add citation'}, status=status.HTTP_400_BAD_REQUEST)
    case.raw_xml = xml_root
    case.save()
    return Response({'message':'Success'},status=status.HTTP_204_NO_CONTENT)

@api_view(['POST'])
def add_practice_area(request, case_id):
    practice_areas = request.data.get('areas',[])

    case_obj = get_object_or_404(Case, id = case_id)
    case_obj.practice_areas.clear()
    for area_name in practice_areas:
        area, _ = PracticeArea.objects.get_or_create(name = area_name)
        case_obj.practice_areas.add(area)
    return Response({'message':'Practice areas added'}, status=status.HTTP_201_CREATED)

@api_view(['DELETE'])
def remove_practice_area(request, case_id):
    practice_area = request.data.get('area')

    if not practice_area:
        return Response({'error': 'tags must be a list of strings'}, status=400)

    case_obj = get_object_or_404(Case, id = case_id)
    area, _ = PracticeArea.objects.get_or_create(name = practice_area)
    case_obj.practice_areas.remove(area)
    return Response({'message':'Practice areas removed'}, status=status.HTTP_201_CREATED)
