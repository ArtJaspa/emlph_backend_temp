from rest_framework.serializers import (
    ModelSerializer,
    CharField,
    IntegerField,
    SerializerMethodField
)

from .models import Case
from .utils import extract_title_numbers_from_xml

class CaseSerializer(ModelSerializer):
    headline = CharField( read_only = True)
    hit_count = IntegerField()
    class Meta:
        model = Case
        fields = ['id','title','number','decision_date','ponente','division','headline', 'hit_count']

class CaseDetailSerializer(ModelSerializer):
    title_numbers = SerializerMethodField()
    class Meta:
        model = Case
        fields = ['id','decision_date','ponente','division','title_numbers']

    def get_title_numbers(self, obj):

        title_numbers = extract_title_numbers_from_xml(obj.raw_xml)
        return title_numbers
