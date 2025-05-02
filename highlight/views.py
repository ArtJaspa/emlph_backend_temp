from django.shortcuts import render
from .models import Highlight

from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from .serializers import (
    HighlightSerializer
)
from case.models import Case
from django.shortcuts import get_object_or_404

class HighlightsView(APIView):
    def get(self, request, case_id):
        case_obj =get_object_or_404(Case, pk = case_id)
        highlights = Highlight.objects.filter(user = request.user, case = case_obj)
        serializer = HighlightSerializer(highlights, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, case_id):
        case = get_object_or_404(Case, pk = case_id)
        serializer = HighlightSerializer(data = request.data)
        if serializer.is_valid():
            serializer.save(user = request.user, case = case)
            return Response(status=status.HTTP_201_CREATED, data = serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
