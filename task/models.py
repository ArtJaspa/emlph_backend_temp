from django.db import models
from django.conf import settings

from case.models import Case
from datetime import datetime, timedelta
from django.utils import timezone

USER = settings.AUTH_USER_MODEL


class Task(models.Model):
    STATUS_CHOICES = [
        ('onhold', 'ONHOLD'),
        ('processing', 'PROCESSING'),
        ('complete','COMPLETE'),
        ('assigned', 'ASSIGNED')
    ]
    case = models.ForeignKey(Case, on_delete=models.CASCADE)
    assigned_to = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="tasks")
    date_assigned = models.DateTimeField(auto_now_add=True)
    last_edited = models.DateTimeField(auto_now=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="assigned")
    main_start_time = models.DateTimeField(null=True, blank=True)
    main_end_time = models.DateTimeField(null=True, blank=True)

    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    total_duration = models.DurationField(default=timedelta)


    def get_processing_time(self):
        if(self.status != "complete"):
            return None
        total = self.total_duration
        if self.start_time and not self.end_time:
            total += timezone.now() - self.start_time
        total_seconds = int(total.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02}:{minutes:02}:{seconds:02}"

    def get_status_overview(self):
        case = self.case
        status = []

        if not case.summary:
            status.append("Lacking Summary")
        if not case.practice_areas.exists():
            status.append("No Practice Areas")
        if not case.motion:
            status.append("Missing Motion")
        if not case.opinion:
            status.append("Missing Opinion")
        return status if status else ["Complete"]


    def __str__(self):
        return f'Task {self.case} assigned to {self.assigned_to}'
