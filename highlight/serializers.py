from rest_framework.serializers import ModelSerializer

from .models import Highlight

class HighlightSerializer(ModelSerializer):
    class Meta:
        model = Highlight
        fields = '__all__'
