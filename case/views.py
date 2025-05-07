from config.permissions import IsStaffUser
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework.permissions import IsAdminUser
from rest_framework.views import APIView
from xml.etree import ElementTree as ET
from case.models import (Case, PracticeArea)
from case.serializers import (CaseContentSerializer, CaseMetadataSerializer, CaseCitationsSerializer)
from case.utils import (
    linkify_case_citations
)
from case.helpers import (
    create_new_ref_to_xml
)
import uuid


class PrecedingCasesView(APIView):
    def get(self, request, slug = None, case_id=None):
        if not slug and not case_id:
            return Response({'error':'Case ID or slug is required.'}, status=status.HTTP_400_BAD_REQUEST)
        case_obj = get_object_or_404(Case, slug=slug) if slug else get_object_or_404(Case, pk=case_id)
        preceding_cases = Case.objects.filter(primary_case_number = case_obj.primary_case_number).order_by('-decision_date')
        serializer = CaseMetadataSerializer(preceding_cases, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class CaseView(APIView):
    def get(self, request, slug_or_id=None):
        if slug_or_id:
            case_obj = get_case_by_slug_or_id(slug_or_id)

            #Populate citations with links
            if request.user.is_staff:
                updated_xml = linkify_case_citations(case_obj.raw_xml)
                case_obj.raw_xml = updated_xml
                case_obj.save()

            serializer = CaseContentSerializer(case_obj)
            return Response(serializer.data, status=status.HTTP_200_OK)
        if request.user.is_staff:
            my_cases = Case.objects.filter(assigned_to = request.user)
            serializer = CaseMetadataSerializer(my_cases, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)
class CaseMetadataView(APIView):
    def get(self, request, slug_or_id):
        case_obj = get_case_by_slug_or_id(slug_or_id)
        serializer = CaseMetadataSerializer(case_obj)
        return Response(serializer.data, status=status.HTTP_200_OK)

class CaseCitationsView(APIView):
    def get(self, request, slug_or_id):
        case_obj = get_case_by_slug_or_id(slug_or_id)
        serializer = CaseCitationsSerializer(case_obj)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PullCaseView(APIView):
    permission_classes = [IsStaffUser]
    def get(self, request):
        random_case = Case.objects.filter(assigned_to = None).first()
        random_case.assigned_to = request.user
        random_case.save()
        return Response(status=status.HTTP_204_NO_CONTENT)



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

class CaseSummaryView(APIView):
    def get(self, request, case_id):
        case_obj = get_object_or_404(Case, pk = case_id)
        return Response({"summary": case_obj.summary}, status=status.HTTP_200_OK)

    def post(self, request, case_id):
        summary = request.data.get('summary','')
        if not summary:
            return Response({'error':'summary is required'}, status=status.HTTP_400_BAD_REQUEST)
        case_obj = get_object_or_404(Case, pk = case_id)
        case_obj.summary = summary
        case_obj.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
def get_total_cases(request):
    total = Case.objects.count()
    return Response({"total":total}, status=status.HTTP_200_OK)
@api_view(['GET'])
def get_ponentes(request):
    ponentes = Case.objects.exclude(ponente__isnull=True).values_list('ponente', flat=True).distinct()

    return Response(ponentes, status=status.HTTP_200_OK)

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


def get_case_by_slug_or_id(identifier):
    try:
        uuid_obj = uuid.UUID(identifier)
        return get_object_or_404(Case, pk=uuid_obj)
    except (ValueError, Case.DoesNotExist):
        return get_object_or_404(Case, slug=identifier)

@api_view(['PATCH'])
def update_fallo(request, case_id):
    fallo = request.data.get('fallo','')
    if not fallo:
        return Response({'error':'Fallo is required'}, status=status.HTTP_400_BAD_REQUEST)
    case_obj = get_object_or_404(Case, pk = case_id)
    case_obj.fallo = fallo
    case_obj.save()
    return  Response(status=status.HTTP_204_NO_CONTENT)

@api_view(['PATCH'])
def update_opinion(request, case_id):
    opinion = request.data.get('opinion','')
    if not opinion:
        return Response({'error':'Fallo is required'}, status=status.HTTP_400_BAD_REQUEST)
    case_obj = get_object_or_404(Case, pk = case_id)
    case_obj.opinion = opinion
    case_obj.save()
    return  Response(status=status.HTTP_204_NO_CONTENT)

@api_view(['PATCH'])
def update_motion(request, case_id):
    motion = request.data.get('pendingIncident','')
    if not motion:
        return Response({'error':'Fallo is required'}, status=status.HTTP_400_BAD_REQUEST)
    case_obj = get_object_or_404(Case, pk = case_id)
    case_obj.motion = motion
    case_obj.save()
    return  Response(status=status.HTTP_204_NO_CONTENT)
