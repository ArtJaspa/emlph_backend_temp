from rest_framework.serializers import ModelSerializer, SerializerMethodField
from .models import Statute
import xml.etree.ElementTree as ET
from .helpers import convert_statute_xml_to_html

class StatuteSerializer(ModelSerializer):
    html=SerializerMethodField()
    class Meta:
        model = Statute
        fields = ['id', 'slug','short_name','html']

    def get_html(self, obj):
        raw_xml = obj.raw_xml

        # Step 2: Parse XML
        ns = {'ns': 'redphil/resources/schema'}
        root = ET.fromstring(raw_xml)

        # Step 3: Get <body> element
        body_elem = root.find('.//ns:body', ns)
        if body_elem is not None:
            return  convert_statute_xml_to_html(body_elem, ns)
        return ''
