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
            return Response({'error': 'Missing required fields.'}, status=status.HTTP_400_BAD_REQUEST)

        if treatment and treatment.lower().strip() not in ['cited', 'criticized', 'discussed', 'overruled_by_law', 'overruled']:
            return Response({'error': 'Invalid opinion type.'}, status=status.HTTP_400_BAD_REQUEST)

        case_to_link = Case.objects.filter(id=case_id).first()
        current_case = Case.objects.filter(id=id).first()

        if not case_to_link:
            return Response({'error': 'Case to link not found.'}, status=status.HTTP_400_BAD_REQUEST)
        if not current_case:
            return Response({'error': 'Current case not found.'}, status=status.HTTP_400_BAD_REQUEST)

        updated = False
        try:
            root = ET.fromstring(current_case.raw_xml)
            ns = {'phillaw': 'redphil/resources/schema'}
            refs = root.findall('.//phillaw:ref', ns)

            for ref in refs:
                ref_text = ''.join(ref.itertext()).strip()
                ref_past_doc_id = ref.attrib.get('doc-id')
                ref_past_treatment = ref.attrib.get('treatment')

                if ref_text == target_text:
                    ref.set('href', f"/cases/{case_to_link.id}/")
                    ref.set('opinion', opinion.lower().strip())
                    ref.set('doc-id', str(case_to_link.id))
                    ref.set('jurisdiction', jurisdiction.lower().strip())
                    ref.set('alt-cite', alt_cite.lower().strip())
                    ref.set('treatment', treatment.lower().strip())
                                    # Decrease citation count from previous doc-id
                    if ref_past_doc_id:
                        past_cited_case = Case.objects.filter(id=ref_past_doc_id).first()
                        if past_cited_case:
                            if ref_past_treatment == 'cited':
                                past_cited_case.cited = max(0, past_cited_case.cited - 1)
                            elif ref_past_treatment == 'criticized':
                                past_cited_case.criticized = max(0, past_cited_case.criticized - 1)
                            elif ref_past_treatment == 'discussed':
                                past_cited_case.discussed = max(0, past_cited_case.discussed - 1)
                            elif ref_past_treatment == 'overruled_by_law':
                                past_cited_case.overruled_by_law = max(0, past_cited_case.overruled_by_law - 1)
                            elif ref_past_treatment == 'overruled':
                                past_cited_case.overruled = max(0, past_cited_case.overruled - 1)
                            past_cited_case.save()

                    # Increase count in the new target case
                    if treatment.lower().strip() == 'cited':
                        case_to_link.cited += 1
                    elif treatment.lower().strip() == 'criticized':
                        case_to_link.criticized += 1
                    elif treatment.lower().strip() == 'discussed':
                        case_to_link.discussed += 1
                    elif treatment.lower().strip() == 'overruled_by_law':
                        case_to_link.overruled_by_law += 1
                    elif treatment.lower().strip() == 'overruled':
                        case_to_link.overruled += 1
                    else:
                        case_to_link.cited += 1

                    updated = True

            if updated:
                current_case.raw_xml = ET.tostring(root, encoding='unicode')
                current_case.save()
                case_to_link.save()
                return Response({'message': 'Citation linked successfully.'})
            else:
                return Response({'error': 'Target text not found in references.'}, status=status.HTTP_404_NOT_FOUND)

        except ET.ParseError:
            return Response({'error': 'Failed to parse XML.'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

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


@api_view(['POST'])
def link_citation(request, current_case_id):
    data = request.data
    case_id = data.get('case_id')
    target_text = data.get('target_text')

    if not case_id or not target_text:
        return Response({'error': 'Case ID and target text are required.'}, status=status.HTTP_400_BAD_REQUEST)

    current_case = get_object_or_404(Case, id=current_case_id)
    case_to_link = get_object_or_404(Case, id=case_id)

    updated = False
    try:
        root = ET.fromstring(current_case.raw_xml)
        ns = {'phillaw': 'redphil/resources/schema'}
        refs = root.findall('.//phillaw:ref', ns)

        for ref in refs:
            ref_text = ''.join(ref.itertext()).strip()
            ref_past_doc_id = ref.attrib.get('doc-id')
            ref_past_treatment = ref.attrib.get('treatment')

            # Adjust previous cited case's count
            if ref_past_doc_id:
                past_cited_case = Case.objects.filter(id=ref_past_doc_id).first()
                if past_cited_case:
                    if ref_past_treatment == 'cited':
                        past_cited_case.cited = max(0, past_cited_case.cited - 1)
                    elif ref_past_treatment == 'discussed':
                        past_cited_case.discussed = max(0, past_cited_case.discussed - 1)
                    elif ref_past_treatment == 'criticized':
                        past_cited_case.criticized = max(0, past_cited_case.criticized - 1)
                    elif ref_past_treatment == 'overruled_by_law':
                        past_cited_case.overruled_by_law = max(0, past_cited_case.overruled_by_law - 1)
                    elif ref_past_treatment == 'overruled':
                        past_cited_case.overruled = max(0, past_cited_case.overruled - 1)
                    past_cited_case.save()

            if ref_text == target_text:
                # Set new reference
                ref.set('href', f"/cases/{case_to_link.id}/")
                ref.set('doc-id', str(case_to_link.id))
                ref.set('treatment', 'cited')  # or dynamically assign
                ref.set('title', case_to_link.primary_title)
                ref.set('gr_number', case_to_link.primary_docket)
                ref.set('decision_date', str(case_to_link.decision_date))
                ref.set('ponente', case_to_link.ponente)
                updated = True

                # Update citation counts
                case_to_link.cited += 1
                case_to_link.save()
                break

        if updated:
            current_case.raw_xml = ET.tostring(root, encoding='unicode')
            current_case.save()
            return Response({'success': 'Citation linked successfully.'}, status=status.HTTP_200_OK)
        else:
            return Response({'error': 'Target text not found in references.'}, status=status.HTTP_404_NOT_FOUND)

    except ET.ParseError:
        return Response({'error': 'Invalid XML format.'}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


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
