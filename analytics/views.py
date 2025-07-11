from rest_framework.views import APIView
from .utils import get_signup_metrics, get_highlight_and_note_metrics, get_login_and_traffic_metrics
from rest_framework import status
from rest_framework.response import Response
from config.permissions import IsStaffUser


class SignupMetricsView(APIView):
    permission_classes = [IsStaffUser]
    def get(self, request):
        group_by = request.GET.get('groupBy','daily')
        data = get_signup_metrics(group_by)
        return Response(data, status=status.HTTP_200_OK)

class HighlightMetricsView(APIView):
    permission_classes = [IsStaffUser]
    def get(self, request):
        group_by = request.GET.get('groupBy','daily')
        data = get_highlight_and_note_metrics(group_by)
        return Response(data, status=status.HTTP_200_OK)



class LoginAndTrafficMetricsView(APIView):
    permission_classes = [IsStaffUser]

    def get(self, request):
        group_by = request.GET.get('groupBy', 'daily')
        data = get_login_and_traffic_metrics(group_by)
        return Response(data, status=status.HTTP_200_OK)
