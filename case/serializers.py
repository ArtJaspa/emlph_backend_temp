from rest_framework.serializers import (
    ModelSerializer,
    CharField,
    IntegerField,
    SerializerMethodField,
    StringRelatedField,
    DateField,
    Serializer,
    DictField,
    ListField
)

from .handlers import CaseXMLHandler
from .utils import calculate_case_size, format_bytes

from .models import (
    Case,
    ExternalPrecedingCase,
    RecentlyOpenedCase,
    CaseSummary
    )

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
    migrated_at = DateField(format="%B %d, %Y",read_only=True)
    is_bookmarked = SerializerMethodField()
    byte_size = SerializerMethodField()
    readable_byte_size = SerializerMethodField()

    class Meta:
        model = Case
        fields = ['id','slug','primary_title','primary_case_number','decision_date','ponente','division','fallo', 'practice_areas','opinion','motion','is_bookmarked','migrated_at','byte_size','readable_byte_size']


    def get_is_bookmarked(self, obj):
        request = self.context.get('request')
        user = request.user if request else None
        if not user or user.is_anonymous:
            return False
        return obj.bookmarked_by.filter(id=user.id).exists()

    def get_byte_size(self,obj):
        return calculate_case_size(obj)

    def get_readable_byte_size(self,obj):
        return format_bytes(self.get_byte_size(obj))

class CaseUndoRedoStatusSerializer(Serializer):
    can_undo = SerializerMethodField()
    can_redo = SerializerMethodField()

    def get_can_undo(self, obj):
        return obj.xml_history.filter(is_undo=False).exists()

    def get_can_redo(self, obj):
        return obj.xml_history.filter(is_undo=True).exists()


class CaseDownloadCountSerializer(ModelSerializer):
    downloads = SerializerMethodField()
    class Meta:
        model = Case
        fields = ['id','slug','primary_title','primary_case_number','decision_date','ponente','division','downloads']

    def get_downloads(self, obj):
        return obj.download_count

class CaseContentSerializer(ModelSerializer):
    paragraphs_html = SerializerMethodField()
    class Meta:
        model = Case
        fields = ['id','primary_title','primary_case_number','decision_date','paragraphs_html']

    def get_paragraphs_html(self, obj):
        return CaseXMLHandler(obj).to_html()

class CaseCitationsSerializer(ModelSerializer):
    citations = SerializerMethodField()
    class Meta:
        model = Case
        fields = ['id','citations']
    def get_citations(self, obj):
        return [citation for citation in CaseXMLHandler(obj).get_citations() if citation["text"] != obj.primary_case_number]

class ExternalPrecedingCaseSerializer(ModelSerializer):
    related_case = CaseMetadataSerializer(read_only=True)

    class Meta:
        model = ExternalPrecedingCase
        fields = ['id','fallo','primary_title','primary_case_number','decision_date','division','ponente','pdf_file','related_case','created_at','updated_at']
        read_only_fields = ['created_at', 'updated_at']

class RecentlyOpenedCasesSerializer(ModelSerializer):
    case = CaseMetadataSerializer()
    class Meta:
        model = RecentlyOpenedCase
        fields = '__all__'

class MostSearchedCaseSerializer(ModelSerializer):
    class Meta:
        model = Case
        fields = ['id', 'primary_case_number', 'views']


class CitationAnalysisSerializer(Serializer):
    case_id = IntegerField()
    case_name = CharField()
    citations_received = DictField()
    citations_made = DictField()
    key_metrics = DictField()
    recent_negative_treatment = ListField()
    summary = CharField()


class CaseSummarySerializer(ModelSerializer):
    class Meta:
        model = CaseSummary
        fields= '__all__'
