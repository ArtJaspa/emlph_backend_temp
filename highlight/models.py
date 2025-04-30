from django.db import models
from case.models import Case
from accounts.models import User

class Highlight(models.Model):
    highlighted_text = models.TextField(null=True, blank=True)


    start_index = models.IntegerField(null=True)
    start_offset = models.PositiveIntegerField(null=True)

    end_index = models.IntegerField(null=True)
    end_offset = models.PositiveIntegerField(null=True)

    note = models.TextField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    case = models.ForeignKey(Case, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
