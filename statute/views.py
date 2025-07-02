from django.shortcuts import render, get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from statute.models import Statute
import xml.etree.ElementTree as ET
from django.http import HttpResponse

from .helpers import convert_statute_xml_to_html
from .serializers import StatuteSerializer
from rest_framework.permissions import AllowAny

class CivilCodeView(APIView):
    permission_classes=[AllowAny]
    def get(self, request):
        # Step 1: Get the statute
        civil_code = get_object_or_404(Statute, id="6ebd7413-c076-4bc6-bf5b-bcc6dcb2f1b4")
        serializer = StatuteSerializer(civil_code)
        return Response(serializer.data, status=status.HTTP_200_OK)
