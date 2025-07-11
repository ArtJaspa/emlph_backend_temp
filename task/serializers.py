from rest_framework.serializers import ModelSerializer, SerializerMethodField, Serializer, CharField, EmailField, IntegerField, BooleanField
from case.serializers import CaseContentSerializer, CaseMetadataSerializer
from .models import Task
from accounts.serializers import UserSerializer
from django.utils.timezone import localtime
from case.utils import calculate_case_size, format_bytes


class TaskSerializer(ModelSerializer):
    case = CaseMetadataSerializer()
    processing_time = SerializerMethodField(read_only=True)
    start_time = SerializerMethodField()
    end_time = SerializerMethodField()
    date_assigned = SerializerMethodField()
    assigned_to = UserSerializer()
    byte_size = SerializerMethodField()
    readable_byte_size = SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            'id', 'case', 'assigned_to', 'date_assigned',
            'start_time', 'end_time', 'processing_time', 'status','case','byte_size','readable_byte_size'
        ]

    def get_processing_time(self, obj: Task):
        return obj.get_processing_time()

    def get_start_time(self, obj: Task):
        if obj.main_start_time:
            return localtime(obj.main_start_time).strftime("%b %d, %Y %I:%M:%S %p")
        return None

    def get_date_assigned(self, obj: Task):
        if obj.date_assigned:
            return localtime(obj.date_assigned).strftime("%b %d, %Y %I:%M:%S %p")
        return None

    def get_end_time(self, obj: Task):
        if obj.main_end_time:
            return localtime(obj.main_end_time).strftime("%b %d, %Y %I:%M:%S %p")
        return None
    def get_byte_size(self,obj):
        return calculate_case_size(obj.case)


    def get_readable_byte_size(self,obj):
        return format_bytes(self.get_byte_size(obj))

class SMEProductivitySerializer(Serializer):
    id = IntegerField()
    name = CharField()
    email = EmailField()
    total_assigned_cases = IntegerField()
    total_completed_cases = IntegerField()
    average_duration = SerializerMethodField()
    total_allotted_time = SerializerMethodField()
    is_online = BooleanField()


    def get_average_duration(self, obj):
        avg = obj.get("average_duration")
        if avg:
            total_seconds = int(avg.total_seconds())
            hours, remainder = divmod(total_seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            return f"{hours:02}:{minutes:02}:{seconds:02}"
        return "00:00:00"

    def get_total_allotted_time(self, obj):
        total = obj.get("total_allotted_time")
        if total:
            total_seconds = int(total.total_seconds())
            hours, remainder = divmod(total_seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            return f"{hours:02}:{minutes:02}:{seconds:02}"
        return "00:00:00"
