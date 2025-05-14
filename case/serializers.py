from rest_framework.serializers import (
    ModelSerializer,
    CharField,
    IntegerField,
    SerializerMethodField,
    StringRelatedField,
    DateField
)

from .models import (
    Case,
    ExternalPrecedingCase,
    RecentlyOpenedCase)
from .utils import extract_citations_from_xml, extract_html_content_from_xml

class SearchCasesSerializer(ModelSerializer):
    headline = CharField( read_only = True)
    decision_date = DateField(format="%B %d, %Y",read_only=True)
    hit_count = IntegerField()
    class Meta:
        model = Case
        fields = ['id','slug','primary_title','primary_case_number','decision_date','ponente','division','headline', 'hit_count']

class CaseMetadataSerializer(ModelSerializer):
    practice_areas = StringRelatedField(many=True)
    decision_date = DateField(format="%B %d, %Y",read_only=True)
    class Meta:
        model = Case
        fields = ['id','slug','primary_title','primary_case_number','decision_date','ponente','division','fallo', 'practice_areas','opinion','motion']

class CaseContentSerializer(ModelSerializer):
    paragraphs_html = SerializerMethodField()
    class Meta:
        model = Case
        fields = ['id','paragraphs_html']

    def get_paragraphs_html(self, obj):
        return extract_html_content_from_xml(obj.raw_xml)

class CaseCitationsSerializer(ModelSerializer):
    citations = SerializerMethodField()
    class Meta:
        model = Case
        fields = ['id','citations']
    def get_citations(self, obj):
        return [citation for citation in extract_citations_from_xml(obj.raw_xml) if citation["text"] != obj.primary_case_number]
class ExternalPrecedingCaseSerializer(ModelSerializer):
    class Meta:
        model = ExternalPrecedingCase
        fields = ['fallo','primary_title','primary_case_number','decision_date','division','ponente','pdf_file']

class RecentlyOpenedCasesSerializer(ModelSerializer):
    case = CaseMetadataSerializer()
    class Meta:
        model = RecentlyOpenedCase
        fields = '__all__'
