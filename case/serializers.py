from rest_framework.serializers import (
    ModelSerializer,
    CharField,
    IntegerField,
    SerializerMethodField,
    StringRelatedField,
    DateField
)

from .models import Case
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

# class CaseDetailSerializer(ModelSerializer):
#     citations = SerializerMethodField()
#     paragraphs_html = SerializerMethodField()
#     practice_areas = StringRelatedField(many=True)

#     class Meta:
#         model = Case
#         fields = ['id','slug','primary_title','primary_case_number','decision_date','ponente','division','citations','paragraphs_html', 'practice_areas']

#     def _extract_case_data(self, obj):
#         if not hasattr(self,'_extracted_data'):

#             citations, paragraphs_html = extract_case_data_from_xml(obj.raw_xml)
#             self._extracted_data = {
#                 'citations':citations,
#                 'paragraphs_html':paragraphs_html,
#             }

#         return self._extracted_data

#     def get_paragraphs_html (self, obj):
#         return self._extract_case_data(obj)['paragraphs_html']

#     def get_citations(self,obj):
#         citations =  self._extract_case_data(obj)['citations']
#         #filter out the case main gr number from citations
#         return [citation for citation in citations if citation["text"] != obj.primary_case_number]
