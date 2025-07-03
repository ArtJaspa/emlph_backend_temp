from rest_framework.serializers import ModelSerializer, DateTimeField
from .models import Highlight

class HighlightSerializer(ModelSerializer):
    created_at = DateTimeField(format="%b %d, %Y %I:%M %p")
    updated_at = DateTimeField(format="%b %d, %Y %I:%M %p")

    class Meta:
        model = Highlight
        fields = [
            'id',
            'highlighted_text',
            'start_offset',
            'length',
            'note',
            'created_at',
            'updated_at',
            'color'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']
