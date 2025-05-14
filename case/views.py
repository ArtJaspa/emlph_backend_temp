from config.permissions import IsStaffUser
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework.permissions import IsAdminUser
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from xml.etree import ElementTree as ET
from rest_framework.serializers import ModelSerializer
from case.models import (Case, PracticeArea, ExternalPrecedingCase, RecentlyOpenedCase)
from case.serializers import (CaseContentSerializer, CaseMetadataSerializer, CaseCitationsSerializer, ExternalPrecedingCaseSerializer, RecentlyOpenedCasesSerializer)
from highlight.models import Highlight
from rest_framework import serializers
from highlight.serializers import HighlightSerializer
from case.utils import (
    linkify_case_citations
)
from case.helpers import (
    create_new_ref_to_xml
)
import uuid

class PrecedingCasesView(APIView):
    parser_classes = (MultiPartParser, FormParser)
    def post(self, request, case_id):
        related_case = get_object_or_404(Case, pk = case_id)
        serializer = ExternalPrecedingCaseSerializer(data = request.data)
        if serializer.is_valid():
            serializer.save(related_case = related_case)
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



    def get(self, request, slug = None, case_id=None):
        if not slug and not case_id:
            return Response({'error':'Case ID or slug is required.'}, status=status.HTTP_400_BAD_REQUEST)
        case_obj = get_object_or_404(Case, slug=slug) if slug else get_object_or_404(Case, pk=case_id)
        preceding_cases_in_db = Case.objects.filter(primary_case_number = case_obj.primary_case_number).order_by('-decision_date')
        # serializer = CaseMetadataSerializer(preceding_cases, many=True)
        preceding_cases = []
        for p in preceding_cases_in_db:
            preceding_cases.append({
                "id":p.id,
                "primary_case_number":p.primary_case_number,
                "decision_date":p.decision_date,
                "fallo":p.fallo,
                "pdf_file": None
            })
        external_preceding_cases = case_obj.external_preceding_cases
        for p in external_preceding_cases.all():
            preceding_cases.append({
                "id":"None",
                "primary_case_number":p.primary_case_number,
                "decision_date":p.decision_date,
                "fallo":p.fallo,
                "pdf_file": p.pdf_file.url if p.pdf_file else None
            })
        return Response(preceding_cases, status=status.HTTP_200_OK)

class CaseView(APIView):
    def get(self, request, slug_or_id=None):
        if slug_or_id:
            case_obj = get_case_by_slug_or_id(slug_or_id)
            print('called')
            #Populate citations with links
            if request.user.is_staff:
                if case_obj.status == 'raw':
                    print('linkifying called')
                    updated_xml = linkify_case_citations(case_obj.raw_xml)
                    case_obj.status = 'processing'
                    case_obj.raw_xml = updated_xml
                    case_obj.save()

            serializer = CaseContentSerializer(case_obj)

            #Log to recently opened cases
            RecentlyOpenedCase.objects.update_or_create(
                user = request.user,
                case = case_obj,
            )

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

class RecentlyOpenedCasesView(APIView):
    def get(self, request):
        print(request.user)
        opened_cases = RecentlyOpenedCase.objects.filter(user = request.user).order_by('-last_viewed')
        serializer = RecentlyOpenedCasesSerializer(opened_cases, many=True)
        return Response(serializer.data,status=status.HTTP_200_OK)

#get cases with highlights
class AnnotationsSerializer(ModelSerializer):
    first_highlight = serializers.SerializerMethodField()

    class Meta:
        model = Case
        fields = [
            'id',
            'primary_title',
            'primary_case_number',
            'first_highlight'
        ]

    def get_first_highlight(self, obj):
        request = self.context.get('request')
        if not request:
            return None

        highlight = Highlight.objects.filter(user=request.user, case=obj).order_by('created_at').first()
        if highlight:
            return HighlightSerializer(highlight).data
        return None
class MyAnnotationsView(APIView):
    def get(self, request):
        case_ids_with_highlights = Highlight.objects.filter(user = request.user).values_list('case_id', flat=True).distinct()
        cases = Case.objects.filter(id__in = case_ids_with_highlights)
        serializer = AnnotationsSerializer(cases, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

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
    case_obj = get_object_or_404(Case, pk = case_id)
    case_obj.motion = motion
    case_obj.save()
    return  Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['POST'])
def add_document_id_to_citation(request, case_id):
    target_text = request.data.get('target_text','')
    target_case_id = request.data.get('case_id','')
    print(target_text)

    if target_text is None or target_case_id is None:
        return Response({'error':'Target body is required'}, status=status.HTTP_400_BAD_REQUEST)

    current_case = get_object_or_404(Case, pk = case_id)

    target_case_obj = get_object_or_404(Case, pk = target_case_id)

    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(current_case.raw_xml)
        refs = root.findall('.//phillaw:ref',ns)
        for ref in refs:
            if ref.text and ref.text.strip() == target_text.strip():
                ref.attrib['href'] = f'{target_case_obj.id}'
                ref.attrib['doc-id'] = target_case_obj.id

        current_case.raw_xml = ET.tostring(root, encoding='utf-8').decode('utf-8')
        current_case.save()
        return Response({'success':'true'}, status=status.HTTP_200_OK)
    except ET.ParseError as e:
        print(e)
        return Response({'error':'XML parse error'}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def update_treatment_to_citation(request, case_id):
    target_text = request.data.get('target_text','')
    target_case_id = request.data.get('case_id','')
    treatment = request.data.get('treatment','')
    print(target_text)

    if target_text is None or target_case_id is None or treatment is None:
        return Response({'error':'Target body is required'}, status=status.HTTP_400_BAD_REQUEST)

    current_case = get_object_or_404(Case, pk = case_id)

    target_case_obj = get_object_or_404(Case, pk = target_case_id)

    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(current_case.raw_xml)
        refs = root.findall('.//phillaw:ref',ns)
        for ref in refs:
            if ref.text and ref.text.strip() == target_text.strip():
                ref.attrib['treatment'] = treatment

        current_case.raw_xml = ET.tostring(root, encoding='utf-8').decode('utf-8')
        current_case.save()
        return Response({'success':'true'}, status=status.HTTP_200_OK)
    except ET.ParseError as e:
        print(e)
        return Response({'error':'XML parse error'}, status=status.HTTP_400_BAD_REQUEST)
@api_view(['POST'])
def update_citation_type(request, case_id):
    target_text = request.data.get('target_text','')
    citation_type = request.data.get('type','')

    if target_text is None or citation_type is None:
        return Response({'error':'Target body is required'}, status=status.HTTP_400_BAD_REQUEST)

    current_case = get_object_or_404(Case, pk = case_id)


    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(current_case.raw_xml)
        refs = root.findall('.//phillaw:ref',ns)
        for ref in refs:
            if ref.text and ref.text.strip() == target_text.strip():
                ref.attrib['type'] = citation_type
                print('ref', f'{ref.text} - {ref.attrib['type']}')

        current_case.raw_xml = ET.tostring(root, encoding='utf-8',method='xml').decode('utf-8')
        current_case.save()
        return Response({'success':'true'}, status=status.HTTP_200_OK)
    except ET.ParseError as e:
        print(e)
        return Response({'error':'XML parse error'}, status=status.HTTP_400_BAD_REQUEST)


def get_matching_refs(case_obj, target_text):
    ns = {'phillaw': 'redphil/resources/schema'}
    root = ET.fromstring(case_obj.raw_xml)
    refs = root.findall('.//phillaw:ref', ns)
    matches = [ref for ref in refs if ref.text and ref.text.strip() == target_text.strip()]
    return root, matches
