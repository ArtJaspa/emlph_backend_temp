from rest_framework.views import APIView
from case.models import Case
from django.shortcuts import get_object_or_404
from rest_framework.serializers import ModelSerializer
from rest_framework.response import Response
from rest_framework import status
class CaseSerializer(ModelSerializer):
    class Meta:
        model = Case
        fields = '__all__'

class PrecedingCasesView(APIView):
    def get(self, request, case_id):
        case_obj = get_object_or_404(Case, pk = case_id)
        preceding_cases = Case.objects.filter(primary_case_number = case_obj.primary_case_number).exclude(pk = case_obj.pk).order_by('-decision_date')
        serializer = CaseSerializer(preceding_cases, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class CaseDetailView(APIView):
    pass
