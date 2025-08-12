from re import IGNORECASE
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.serializers import ModelSerializer
from case.models import (Case, PracticeArea, RecentlyOpenedCase, CaseCitation, Keyword, CaseSummary, ExternalPrecedingCase, CaseXMLHistory)
from task.models import Task
from case.serializers import (CaseMetadataSerializer, CaseCitationsSerializer, ExternalPrecedingCaseSerializer, RecentlyOpenedCasesSerializer, CaseContentSerializer, MostSearchedCaseSerializer, CitationAnalysisSerializer,  CaseSummarySerializer, CaseDownloadCountSerializer, CaseUndoRedoStatusSerializer)
from task.serializers import TaskSerializer
from highlight.models import Highlight
from rest_framework import serializers
from highlight.serializers import HighlightSerializer
from .signals import case_viewed
from .handlers import CaseXMLHandler
from django.db.models import Count, Q
from django.db.models.functions import Extract
from datetime import datetime, timedelta
import uuid
from django.http import HttpResponse
import io
import zipfile
import os
from django.conf import settings
from config.permissions import IsStaffUser
from case.pagination import CasePagination
from .helpers import embed_highlights_into_html_lxml_safe
from django.utils.text import slugify
from xhtml2pdf import pisa
from django.http import FileResponse
from .utils import save_case_history

class RawCasesView(APIView):
    permission_classes = [IsStaffUser]
    pagination_class = CasePagination
    def get(self, request):
        paginator = self.pagination_class()
        queryset = Case.objects.filter(is_assigned=False).order_by('id')
        paginated_queryset = paginator.paginate_queryset(queryset, request)
        serializer = CaseMetadataSerializer(paginated_queryset, many=True)
        return paginator.get_paginated_response(serializer.data)




class PrecedingCasesView(APIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, case_id):
        related_case = get_object_or_404(Case, pk=case_id)
        serializer = ExternalPrecedingCaseSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(related_case=related_case)
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    def get(self, request, slug=None, case_id=None):
        if not (slug or case_id):
            return Response({'error': 'Case ID or slug is required.'}, status=status.HTTP_400_BAD_REQUEST)

        case_obj = get_object_or_404(Case, slug=slug) if slug else get_object_or_404(Case, pk=case_id)

        def _serialize_case(case, is_external=False):
            return {
                "id": None if is_external else case.id,
                "primary_title": case.primary_title,
                "primary_case_number": case.primary_case_number,
                "decision_date": case.decision_date.strftime('%B %d, %Y'),
                "fallo": case.fallo,
                "pdf_file": case.pdf_file.url if is_external and case.pdf_file else None
            }

        internal_cases = Case.objects.filter(
            primary_case_number=case_obj.primary_case_number
        ).order_by('-decision_date').exclude(id=case_obj.id)

        internal_serialized = [_serialize_case(c) for c in internal_cases]
        external_serialized = [_serialize_case(c, is_external=True) for c in case_obj.external_preceding_cases.all()]

        return Response(internal_serialized + external_serialized, status=status.HTTP_200_OK)

class CaseView(APIView):
    def get(self, request, slug_or_id=None):
        if slug_or_id:
            return self._get_case_detail(request, slug_or_id)
        elif request.user.is_staff:
            return self._get_assigned_cases(request)
        return Response({"detail": "Invalid request."}, status=status.HTTP_400_BAD_REQUEST)

    def _get_case_detail(self, request, slug_or_id):
        case_obj = get_case_by_slug_or_id(slug_or_id)
        case_viewed.send(sender= self.__class__, user = request.user, case = case_obj)
        serializer = CaseContentSerializer(case_obj)

        if not request.user.is_staff:
            case_obj.views = case_obj.views  + 1
            case_obj.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def _get_assigned_cases(self, request):
        my_tasks = Task.objects.filter(assigned_to=request.user)
        serializer = TaskSerializer(my_tasks, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class CaseMetadataView(APIView):
    def get(self, request, slug_or_id):
        case_obj = get_case_by_slug_or_id(slug_or_id)
        serializer = CaseMetadataSerializer(case_obj, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

class CaseCitationsView(APIView):
    def get(self, request, slug_or_id):
        case_obj = get_case_by_slug_or_id(slug_or_id)
        serializer = CaseCitationsSerializer(case_obj)
        return Response(serializer.data)

class CaseStatsView(APIView):
    def get(self, request):
        queryset = Case.objects.all()
        stats = {
            "total": queryset.count(),
            "raw": queryset.filter(status='raw').count(),
            "live": queryset.filter(status='live').count(),
            "processing": queryset.filter(status='processing').count(),
        }
        return Response(stats)

class CaseSummaryView(APIView):
    def get(self, request, case_id):
        case_obj = get_object_or_404(Case, pk=case_id)
        summary = case_obj.summary
        if summary:
            serializer = CaseSummarySerializer(summary)
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response({'error':'Not Found'}, status=status.HTTP_404_NOT_FOUND)

    def patch(self, request, summary_id):
        summary = get_object_or_404(CaseSummary, id = summary_id)
        serializer = CaseSummarySerializer(summary, data= request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({'error':'Error patching summary'}, status=status.HTTP_400_BAD_REQUEST)

class RecentlyOpenedCasesView(APIView):
    def get(self, request):
        opened_cases = RecentlyOpenedCase.objects.filter(user=request.user).order_by('-last_viewed')
        serializer = RecentlyOpenedCasesSerializer(opened_cases, many=True)
        return Response(serializer.data)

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

class PracticeAreaView(APIView):
    def post(self, request, case_id):
        practice_areas = request.data.get('areas', [])
        if not isinstance(practice_areas, list):
            return Response({'error': 'Areas must be a list of strings.'}, status=status.HTTP_400_BAD_REQUEST)

        case_obj = get_object_or_404(Case, id=case_id)
        case_obj.practice_areas.clear()
        for area_name in practice_areas:
            area, _ = PracticeArea.objects.get_or_create(name=area_name)
            case_obj.practice_areas.add(area)
        return Response({'message': 'Practice areas added'}, status=status.HTTP_201_CREATED)

    def delete(self, request, case_id):
        practice_area = request.data.get('area')
        if not practice_area:
            return Response({'error': 'Practice area name is required.'}, status=status.HTTP_400_BAD_REQUEST)

        case_obj = get_object_or_404(Case, id=case_id)

        try:
            area = PracticeArea.objects.get(name=practice_area)
        except PracticeArea.DoesNotExist:
            return Response({'error': 'Practice area does not exist.'}, status=status.HTTP_400_BAD_REQUEST)

        case_obj.practice_areas.remove(area)
        return Response({'message': 'Practice area removed'}, status=status.HTTP_200_OK)

class BookmarkCaseView(APIView):
    def post(self, request, case_id):
        case_to_save = get_object_or_404(Case,id = case_id)
        bookmarked = case_to_save.bookmarked_by.filter(id=request.user.id).exists()
        if not bookmarked:
            case_to_save.bookmarked_by.add(request.user)
        else:
            case_to_save.bookmarked_by.remove(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def get(self, request):
        bookmarked_cases = request.user.bookmarked_cases.all()
        serializer = CaseMetadataSerializer(bookmarked_cases,many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class MostSearchedCaseView(APIView):
    def get(self, request):
        most_searched = Case.objects.all().order_by('-views')[:5]
        serializer = MostSearchedCaseSerializer(most_searched, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CaseXMLExportView(APIView):
    def get(self, request, case_id=None):
        # If a single case_id is provided via URL
        if case_id:
            try:
                case = Case.objects.get(id=case_id)
                if not case.raw_xml:
                    return Response({"detail": "This case has no raw_xml content."}, status=status.HTTP_404_NOT_FOUND)
                filename = f"{case.slug or case.primary_case_number or 'case'}.xml"
                response = HttpResponse(case.raw_xml, content_type='application/xml')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            except Case.DoesNotExist:
                return Response({"detail": "Case not found."}, status=status.HTTP_404_NOT_FOUND)

        # If multiple case_ids are provided via query string
        case_ids = request.GET.getlist('case_ids')
        if not case_ids:
            return Response({"detail": "Provide at least one case_id or use /<case_id>/ URL."}, status=status.HTTP_400_BAD_REQUEST)

        cases = Case.objects.filter(id__in=case_ids)
        if not cases.exists():
            return Response({"detail": "No valid cases found."}, status=status.HTTP_404_NOT_FOUND)

        # Create a zip file in memory
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zip_file:
            for case in cases:
                if case.raw_xml:
                    filename = f"{case.slug or case.primary_case_number or f'case_{case.id}'}.xml"
                    zip_file.writestr(filename, case.raw_xml)

        zip_buffer.seek(0)
        response = HttpResponse(zip_buffer.read(), content_type='application/zip')
        response['Content-Disposition'] = 'attachment; filename="cases_export.zip"'
        return response

class ExportAllCasesAsZipView(APIView):
    def get(self, request):
        buffer = io.BytesIO()
        zip_file = zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED)

        cases = Case.objects.exclude(raw_xml__isnull=True).exclude(raw_xml__exact='')

        for case in cases:
            filename = f"{case.slug or case.primary_case_number or case.id}.xml"
            try:
                content = case.raw_xml.encode('utf-8')
                zip_file.writestr(filename, content)
            except Exception as e:
                print(f"Failed to add case {case.id} to ZIP: {e}")

        zip_file.close()
        buffer.seek(0)

        response = HttpResponse(buffer, content_type='application/zip')
        response['Content-Disposition'] = 'attachment; filename="cases_export.zip"'
        return response
class CitationAnalysisView(APIView):
    def get(self, request, case_id):
        case = get_object_or_404(Case, id = case_id)
        citations = CaseCitation.objects.filter(cited_case = case)

class CitationAnalysisView(APIView):
    def get(self, request, case_id):
        case = get_object_or_404(Case, id=case_id)

        # Get all citations where this case is cited (incoming citations)
        incoming_citations = CaseCitation.objects.filter(cited_case=case)

        # Get all citations made by this case (outgoing citations)
        outgoing_citations = CaseCitation.objects.filter(citing_case=case)

        # Analysis of incoming citations (how others treat this case)
        incoming_analysis = self._analyze_citations(incoming_citations, 'citing_case')

        # Analysis of outgoing citations (how this case treats others)
        outgoing_analysis = self._analyze_citations(outgoing_citations, 'cited_case')

        # Get recent critical citations (last 5 years)
        five_years_ago = datetime.now() - timedelta(days=5*365)

        recent_critical = incoming_citations.filter(
            treatment__in=['criticized', 'overruled', 'overruled_by_law'],
            created_at__gte=five_years_ago
        ).select_related('citing_case')

        # Calculate citation authority score
        authority_score = self._calculate_authority_score(incoming_analysis)

        response_data = {
            'case_id': case_id,
            'case_name': case.name if hasattr(case, 'name') else f"Case {case_id}",

            # Incoming citations analysis
            'citations_received': {
                'total_count': incoming_citations.count(),
                'by_treatment': incoming_analysis['by_treatment'],
                'by_year': incoming_analysis['by_year'],
                'treatment_percentages': incoming_analysis['percentages'],
            },

            # Outgoing citations analysis
            'citations_made': {
                'total_count': outgoing_citations.count(),
                'by_treatment': outgoing_analysis['by_treatment'],
                'by_year': outgoing_analysis['by_year'],
                'treatment_percentages': outgoing_analysis['percentages'],
            },

            # Key metrics
            'key_metrics': {
                'times_overruled': incoming_analysis['by_treatment'].get('overruled', 0),
                'times_overruled_by_law': incoming_analysis['by_treatment'].get('overruled_by_law', 0),
                'times_criticized': incoming_analysis['by_treatment'].get('criticized', 0),
                'times_positively_cited': incoming_analysis['by_treatment'].get('cited', 0) ,
                'times_discussed':incoming_analysis['by_treatment'].get('discussed', 0),
                'authority_score': authority_score,
                'is_frequently_overruled': incoming_analysis['by_treatment'].get('overruled', 0) > 2,
            },

            # Recent critical treatment
            'recent_negative_treatment': [
                {
                    'citing_case_id': citation.citing_case.id,
                    'citing_case_name': getattr(citation.citing_case, 'name', f"Case {citation.citing_case.id}"),
                    'treatment': citation.treatment,
                    'date': citation.created_at.strftime('%Y-%m-%d'),
                }
                for citation in recent_critical[:10]  # Limit to 10 most recent
            ],

        }

        return Response(response_data, status=status.HTTP_200_OK)

    def _analyze_citations(self, citations, related_case_field):
        """Analyze citations and return statistics"""

        # Count by treatment type
        treatment_counts = citations.values('treatment').annotate(
            count=Count('id')
        ).order_by('-count')

        by_treatment = {item['treatment'] or 'unspecified': item['count']
                       for item in treatment_counts}

        # Count by year - FIXED: Using Django's Extract function for PostgreSQL compatibility
        year_counts = citations.annotate(
            year=Extract('created_at', 'year')
        ).values('year').annotate(
            count=Count('id')
        ).order_by('year')

        # Convert year to string for consistency with original format
        by_year = {str(item['year']): item['count'] for item in year_counts if item['year']}

        # Calculate percentages
        total = citations.count()
        percentages = {}
        if total > 0:
            for treatment, count in by_treatment.items():
                percentages[treatment] = round((count / total) * 100, 1)

        return {
            'by_treatment': by_treatment,
            'by_year': by_year,
            'percentages': percentages,
            'total': total
        }

    def _calculate_authority_score(self, incoming_analysis):
        """Calculate a simple authority score based on citation patterns"""
        treatment_counts = incoming_analysis['by_treatment']

        # Weighted scoring system
        positive_weight = 2  # cited, discussed
        negative_weight = -3  # criticized, overruled

        positive_citations = (treatment_counts.get('cited', 0) +
                            treatment_counts.get('discussed', 0))
        negative_citations = (treatment_counts.get('criticized', 0) +
                            treatment_counts.get('overruled', 0) +
                            treatment_counts.get('overruled_by_law', 0))

        score = (positive_citations * positive_weight) + (negative_citations * negative_weight)

        # Normalize to 0-100 scale
        total_citations = positive_citations + negative_citations
        if total_citations > 0:
            normalized_score = max(0, min(100, 50 + (score / total_citations) * 50))
        else:
            normalized_score = 50  # Neutral if no citations

        return round(normalized_score, 1)

class KeywordsView(APIView):
    def get(self, request):
        q = request.GET.get('q')
        if q:
            # Start with matches
            startswith_qs = Keyword.objects.filter(text__istartswith=q).values_list('text', flat=True)

            contains_qs = Keyword.objects.filter(
                text__icontains=q
            ).exclude(
                text__istartswith=q
            ).values_list('text', flat=True)

            keywords = list(startswith_qs[:10]) + list(contains_qs[:10])
            return Response(keywords, status=status.HTTP_200_OK)

        keywords = Keyword.objects.all().values_list('text', flat=True)
        return Response(keywords, status=status.HTTP_200_OK)

class MostDownloadedCasesView(APIView):
    def get(self, request):
        queryset = Case.objects.filter(~Q(download_count=0)).order_by('-download_count')[:10]
        serializer = CaseDownloadCountSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class ExternalPrecedingCasesView(APIView):
    permission_classes = [IsStaffUser]
    pagination_class = CasePagination
    def get(self, request):
        paginator = self.pagination_class()
        queryset = ExternalPrecedingCase.objects.all()
        paginated_queryset = paginator.paginate_queryset(queryset, request)
        serializer = ExternalPrecedingCaseSerializer(paginated_queryset, many=True)
        return paginator.get_paginated_response(serializer.data)


@api_view(['POST'])
def download(request, case_id):
    case_obj = get_object_or_404(Case,id=case_id)
    case_obj.download_count += 1
    downloaded = case_obj.downloaded_by.filter(id=request.user.id).exists()
    if not downloaded:
        case_obj.downloaded_by.add(request.user)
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
    save_case_history(case)
    xml_handler = CaseXMLHandler(case)
    xml_handler.create_new_ref(target_text)
    xml_root = xml_handler.get_updated_xml()

    if not xml_root:
        return Response({'error':'Failed to add citation'}, status=status.HTTP_400_BAD_REQUEST)

    case.raw_xml = xml_root
    case.save()
    return Response({'message':'Success'},status=status.HTTP_204_NO_CONTENT)

def get_case_by_slug_or_id(identifier):
    # Check if identifier is exactly 8 hex characters (your PK format)
    import re
    if re.fullmatch(r"[0-9A-Fa-f]{8}", identifier, re.IGNORECASE):
        return get_object_or_404(Case, pk=identifier.upper())
    else:
        return get_object_or_404(Case, slug=identifier)

@api_view(['PATCH'])
def update_fallo(request, case_id):
    try:
        case_obj = Case.objects.get(id = case_id)
    except Exception as error:
        pass
    return update_case_field(request, case_id, field_name='fallo')


@api_view(['PATCH'])
def update_opinion(request, case_id):
    try:
        case_obj = Case.objects.get(id = case_id)
    except Exception as error:
        pass
    return update_case_field(request, case_id, field_name='opinion', field_label='Opinion')


@api_view(['PATCH'])
def update_motion(request, case_id):
    try:
        case_obj = Case.objects.get(id = case_id)
    except Exception as error:
        pass
    return update_case_field(request, case_id, field_name='motion', field_label='Pending incident', request_key='pendingIncident')

@api_view(['DELETE'])
def delete_citation(request, case_id):
    target_text = request.data.get('target_text')
    print(target_text)
    if not target_text:
        return Response({'error': '"target_text" is required.'}, status=status.HTTP_400_BAD_REQUEST)
    current_case = get_object_or_404(Case, id = case_id)
    save_case_history(current_case)

    xml_handler = CaseXMLHandler(current_case)
    xml_handler.remove_ref_tags(target_text)
    current_case.raw_xml = xml_handler.get_updated_xml()
    current_case.save()
    return Response(status=status.HTTP_204_NO_CONTENT)



@api_view(['POST'])
def update_citation_ref(request, case_id):
    target_text = request.data.get('target_text')
    target_case_id = request.data.get('case_id')
    treatment = request.data.get('treatment')
    citation_type = request.data.get('type')

    current_case = get_object_or_404(Case, pk=case_id)
    save_case_history(current_case)
    xml_handler = CaseXMLHandler(current_case)
    if not target_text:
        return Response({'error': '"target_text" is required.'}, status=status.HTTP_400_BAD_REQUEST)

    update_kwargs = {'ref_text': target_text}

    if target_case_id:
        try:
            target_case = Case.objects.get(pk=target_case_id)
            print(target_case.primary_case_number)
            update_kwargs['doc_id'] = target_case.pk
            update_kwargs['new_href'] = str(target_case.pk)
            update_kwargs['decision_date'] = target_case.decision_date.strftime('%B %d, %Y')
            update_kwargs['ponente'] = target_case.ponente
            update_kwargs['title'] = target_case.primary_title
            update_kwargs['primary_case_number'] = target_case.primary_case_number
        except Case.DoesNotExist:
            return Response({'error': 'Target case not found.'}, status=status.HTTP_404_NOT_FOUND)
    else:
        xml_handler.unlink_ref(target_text)
        current_case.raw_xml = xml_handler.get_updated_xml()
        current_case.save()
        return Response({'success': True}, status=status.HTTP_200_OK)

    if treatment:
        update_kwargs['treatment'] = treatment

    if citation_type:
        update_kwargs['citation_type'] = citation_type
    if xml_handler.update_ref(**update_kwargs):
        current_case.raw_xml = xml_handler.get_updated_xml()
        current_case.save()
        return Response({'success': True}, status=status.HTTP_200_OK)

    return Response({'error': 'Failed to update citation.'}, status=status.HTTP_400_BAD_REQUEST)


def update_case_field(request, case_id, field_name, field_label=None, request_key=None):
    key = request_key or field_name
    if key not in request.data:
        return Response({'error': f'{field_label or field_name.capitalize()} is required'}, status=status.HTTP_400_BAD_REQUEST)

    value = request.data.get(key)
    case_obj = get_object_or_404(Case, pk=case_id)
    setattr(case_obj, field_name, value)
    case_obj.save()
    return Response(status=status.HTTP_204_NO_CONTENT)

# views.py

@api_view(['POST'])
def undo_case_edit(request, case_id):
    case = get_object_or_404(Case, id=case_id)
    current_xml = case.raw_xml

    last_history = CaseXMLHistory.objects.filter(case=case, is_undo=False).first()
    if not last_history:
        return Response({'error': 'No undo history available.'}, status=status.HTTP_400_BAD_REQUEST)

    # Save current state to redo stack
    CaseXMLHistory.objects.create(case=case, xml_content=current_xml, is_undo=True)

    # Restore previous state
    case.raw_xml = last_history.xml_content
    case.save()

    # Remove it from undo stack
    last_history.delete()

    return Response({'message': 'Undo successful.'}, status=status.HTTP_200_OK)


@api_view(['POST'])
def redo_case_edit(request, case_id):
    case = get_object_or_404(Case, id=case_id)
    current_xml = case.raw_xml

    redo_entry = CaseXMLHistory.objects.filter(case=case, is_undo=True).first()
    if not redo_entry:
        return Response({'error': 'No redo history available.'}, status=status.HTTP_400_BAD_REQUEST)

    # Save current state to undo stack
    CaseXMLHistory.objects.create(case=case, xml_content=current_xml, is_undo=False)

    # Restore redo state
    case.raw_xml = redo_entry.xml_content
    case.save()

    # Remove from redo stack
    redo_entry.delete()

    return Response({'message': 'Redo successful.'}, status=status.HTTP_200_OK)


@api_view(['GET'])
def case_undo_redo_status(request, case_id):
    case = get_object_or_404(Case, id=case_id)
    serializer = CaseUndoRedoStatusSerializer(instance=case)
    return Response(serializer.data, status=200)
