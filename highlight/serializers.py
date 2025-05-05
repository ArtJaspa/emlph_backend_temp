from rest_framework.serializers import ModelSerializer

from .models import Highlight

class HighlightSerializer(ModelSerializer):
    class Meta:
        model = Highlight
        fields = ['id','highlighted_text','start_offset','length','note','created_at','updated_at','color']
        read_only_fields = ['user', 'created_at', 'updated_at']
