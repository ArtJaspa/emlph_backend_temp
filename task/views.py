from django.shortcuts import get_object_or_404
from django.utils.timezone import now
from django.db.models import Count, Q, Sum, Avg, F, Value, CharField,Case
from django.db.models.functions import Concat


from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from case.models import Case

from .models import Task
from .serializers import TaskSerializer, SMEProductivitySerializer


from config.permissions import IsStaffUser
from accounts.models import User
from .pagination import TaskPagination

from datetime import timedelta


class TaskView(APIView):
    pagination_class = TaskPagination
    permission_classes = [IsStaffUser]
    def patch(self, request, id):
        action = request.GET.get('action')
        task = get_object_or_404(Task, id=id)

        if action not in ["start", "pause", "end"]:
            return Response({"error": "Action not allowed"}, status=status.HTTP_400_BAD_REQUEST)

        if action == "start":
            if not task.main_start_time:
                task.main_start_time = now()
            if task.status != "processing":
                task.start_time = now()
                task.status = "processing"

        elif action == "pause":
            if task.status == "processing" and task.start_time:
                task.total_duration += now() - task.start_time
                task.start_time = None
                task.status = "onhold"

        elif action == "end":
            if task.status == "processing" and task.start_time:
                task.total_duration += now() - task.start_time
                task.end_time = now()
                task.main_end_time = now()
            task.status = "complete"

        task.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def get(self, request,id=None):
        if request.user.is_superuser:
            tasks = Task.objects.all()
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(tasks, request)
            serializer = TaskSerializer(paginated_queryset, many=True)
            return paginator.get_paginated_response(serializer.data)

        if id:
            task = get_object_or_404(Task, id=id)
            serializer = TaskSerializer(task)
            return Response(serializer.data, status=status.HTTP_200_OK)


        status_filter = request.GET.get('status')
        my_tasks = Task.objects.filter(assigned_to = request.user)

        if status_filter:
            my_tasks = my_tasks.filter(status=status_filter)
        paginator = self.pagination_class()
        paginated_queryset = paginator.paginate_queryset(my_tasks, request)
        serializer = TaskSerializer(paginated_queryset, many=True)
        return paginator.get_paginated_response(serializer.data)

class PullCaseView(APIView):
    permission_classes = [IsStaffUser]
    def post(self, request):
        existing_task = Task.objects.filter(
            assigned_to=request.user,
            status__in=['processing', 'assigned']
        ).first()

        if existing_task:
            return Response(
                {'detail': 'You already have a task in processing or assigned status.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        random_case = Case.objects.filter(is_assigned = False).first()
        if not random_case:
            return Response({'detail': 'No unassigned cases left.'}, status=status.HTTP_404_NOT_FOUND)
        task = Task.objects.create(
            case = random_case,
            assigned_to = request.user,
        )
        random_case.is_assigned = True
        random_case.save()
        serializer = TaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)
class TaskStatusView(APIView):
    def get(self, request, id):
        task = get_object_or_404(Task, id=id)
        overview = task.get_status_overview()
        return Response(overview, status=status.HTTP_200_OK)
class ProductivityView(APIView):
    def get(self, request):
        ONLINE_THRESHOLD = timedelta(minutes=5)

        sme_productivity = User.objects.filter(is_staff=True).annotate(
            name=Concat(F('first_name'), Value(' '), F('last_name'), output_field=CharField()),
            total_assigned_cases=Count('tasks', distinct=True),
            total_completed_cases=Count('tasks', filter=Q(tasks__status='complete'), distinct=True),
            average_duration=Avg('tasks__total_duration'),
            total_allotted_time=Sum('tasks__total_duration'),
        )


        sme_data = []
        for sme in sme_productivity:
            sme_data.append({
                'id': sme.id,
                'name': sme.name,
                'email': sme.email,
                'total_assigned_cases': sme.total_assigned_cases,
                'total_completed_cases': sme.total_completed_cases,
                'average_duration': sme.average_duration,
                'total_allotted_time': sme.total_allotted_time,
                'is_online': sme.is_online
            })

        serializer = SMEProductivitySerializer(sme_data,many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)
