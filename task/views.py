from django.shortcuts import get_object_or_404
from django.utils.timezone import now
from django.db.models import Count, Q, Sum, Avg, F, Value, CharField,Case
from django.db.models.functions import Concat
from django.http import HttpResponse

import zipfile




from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from case.models import Case

from .models import Task
from .serializers import TaskSerializer, SMEProductivitySerializer


from config.permissions import IsStaffUser
from rest_framework.permissions import AllowAny
from accounts.models import User
from .pagination import TaskPagination

from datetime import timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
import io


class TaskView(APIView):
    pagination_class = TaskPagination
    permission_classes = [AllowAny]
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
            task.case.status = 'live'
            task.case.save()

        task.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def get(self, request,id=None):

        if id:
            task = get_object_or_404(Task, id=id)
            serializer = TaskSerializer(task)
            return Response(serializer.data, status=status.HTTP_200_OK)
        if request.user.is_superuser:
            tasks = Task.objects.all().order_by('-last_edited')
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(tasks, request)
            serializer = TaskSerializer(paginated_queryset, many=True)
            return paginator.get_paginated_response(serializer.data)

        status_filter = request.GET.get('status')
        my_tasks = Task.objects.filter(assigned_to = request.user).order_by('-last_edited')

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
        # random_case = Case.objects.filter(is_assigned = False, id="fdcfbe9e-0790-459e-8425-f7ecdaa04594").first()
        if not random_case:
            return Response({'detail': 'No unassigned cases left.'}, status=status.HTTP_404_NOT_FOUND)
        task = Task.objects.create(
            case = random_case,
            assigned_to = request.user,
        )
        random_case.is_assigned = True
        random_case.status = 'processing'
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



class ExportStaffProductivityExcel(APIView):
    def get(self, request, staff_id=None):
        staff_ids = request.GET.getlist('staff_ids')
        # Collect staff_ids either from path or query params
        if staff_id:
            staff_ids = [staff_id]
        else:
            staff_ids = request.GET.getlist('staff_ids')

        if not staff_ids:
            return HttpResponse("No staff IDs provided", status=400)

        # ✅ Check if we are using query param but with only one staff_id
        is_zip = not staff_id and len(staff_ids) > 1

        zip_stream = io.BytesIO() if is_zip else None

        def format_duration(duration: timedelta):
            total_seconds = int(duration.total_seconds())
            hours, remainder = divmod(total_seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            return f"{hours:02}:{minutes:02}:{seconds:02}"

        def build_excel(staff):
            tasks = Task.objects.filter(assigned_to=staff)
            completed = tasks.filter(status='complete')
            processing = tasks.filter(status='processing')
            onhold = tasks.filter(status='onhold')

            total_duration = sum((t.total_duration for t in completed if t.total_duration), timedelta())
            avg_duration = total_duration / completed.count() if completed.count() > 0 else timedelta()

            wb = Workbook()
            ws = wb.active
            ws.title = "Productivity Report"

            bold = Font(bold=True)
            header_fill = PatternFill(start_color="CCE5FF", end_color="CCE5FF", fill_type="solid")
            title_font = Font(size=14, bold=True)
            center = Alignment(horizontal="center")

            ws.merge_cells("A1:E1")
            ws["A1"] = "Staff Productivity Report"
            ws["A1"].font = title_font
            ws["A1"].alignment = center

            ws.append([])
            ws.append(["Name", staff.get_full_name()])
            ws.append(["Email", staff.email])
            ws.append(["Total Completed", completed.count()])
            ws.append(["Total Processing", processing.count()])
            ws.append(["Total On Hold", onhold.count()])
            ws.append(["Total Allotted Time", format_duration(total_duration)])
            ws.append(["Average Duration", format_duration(avg_duration)])
            ws.append([])

            def write_section(title, data, headers):
                ws.append([title])
                row = ws.max_row
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=len(headers))
                ws.cell(row=row, column=1).font = title_font
                ws.cell(row=row, column=1).alignment = center
                ws.append(headers)

                for col in range(1, len(headers) + 1):
                    cell = ws.cell(row=ws.max_row, column=col)
                    cell.font = bold
                    cell.fill = header_fill
                    cell.alignment = center

                for item in data:
                    ws.append(item)
                ws.append([])

            completed_data = [
                [
                    task.case.id,
                    task.case.primary_case_number,
                    task.date_assigned.strftime('%Y-%m-%d %H:%M'),
                    task.main_end_time.strftime('%Y-%m-%d %H:%M') if task.main_end_time else '',
                    task.get_processing_time()
                ]
                for task in completed
            ]
            write_section("Completed Tasks", completed_data, ["Case ID", "Case Number", "Assigned Date", "Completed At", "Duration"])

            processing_data = [
                [
                    task.case.id,
                    task.case.primary_case_number,
                    task.date_assigned.strftime('%Y-%m-%d %H:%M'),
                    task.status,
                ]
                for task in processing
            ]
            write_section("Processing Tasks", processing_data, ["Case ID", "Case Number", "Assigned Date", "Status"])

            onhold_data = [
                [
                    task.case.id,
                    task.case.primary_case_number,
                    task.date_assigned.strftime('%Y-%m-%d %H:%M'),
                    task.status
                ]
                for task in onhold
            ]
            write_section("On Hold Tasks", onhold_data, ["Case ID", "Case Number", "Assigned Date", "Status"])

            stream = io.BytesIO()
            wb.save(stream)
            stream.seek(0)
            return stream

        if is_zip:
            with zipfile.ZipFile(zip_stream, 'w') as zip_file:
                for sid in staff_ids:
                    try:
                        staff = User.objects.get(pk=sid)
                        stream = build_excel(staff)
                        filename = f"{staff.get_full_name().replace(' ', '_').lower()}_productivity.xlsx"
                        zip_file.writestr(filename, stream.read())
                    except User.DoesNotExist:
                        continue  # skip invalid staff
            zip_stream.seek(0)
            response = HttpResponse(zip_stream, content_type='application/zip')
            response['Content-Disposition'] = 'attachment; filename="staff_productivity_reports.zip"'
            return response
        else:
            try:
                staff = User.objects.get(pk=staff_ids[0])
                stream = build_excel(staff)
                filename = f"{staff.get_full_name().replace(' ', '_').lower()}_productivity.xlsx"
                response = HttpResponse(stream, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            except User.DoesNotExist:
                return HttpResponse("Staff not found", status=404)
