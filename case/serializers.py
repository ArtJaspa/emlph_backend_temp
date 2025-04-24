from rest_framework.serializers import (
    ModelSerializer,
    CharField,
    IntegerField,
    SerializerMethodField
)

from .models import Case
from .utils import extract_case_data_from_xml

class CaseSerializer(ModelSerializer):
    headline = CharField( read_only = True)
    hit_count = IntegerField()
    class Meta:
        model = Case
        fields = ['id','primary_title','primary_docket','decision_date','ponente','division','headline', 'hit_count']

class CaseDetailSerializer(ModelSerializer):
    title_numbers = SerializerMethodField()
    paragraphs = SerializerMethodField()
    notes = SerializerMethodField()
    class Meta:
        model = Case
        fields = ['id','primary_title','primary_docket','decision_date','ponente','division','title_numbers','notes','paragraphs']

    def _extract_case_data(self, obj):
        if not hasattr(self,'_extracted_data'):
            title_numbers, paragraphs, notes =extract_case_data_from_xml(obj.raw_xml)
            self._extracted_data = {
                'title_numbers':title_numbers,
                'paragraphs': paragraphs,
                'notes':notes
            }
        return self._extracted_data

    def get_title_numbers(self, obj):
        title_numbers = self._extract_case_data(obj)['title_numbers']
        return title_numbers

    def get_paragraphs (self, obj):
        return self._extract_case_data(obj)['paragraphs']

    def get_notes(self, obj):
        return self._extract_case_data(obj)['notes']

class CreateCitationSerializer(ModelSerializer):
    pass
