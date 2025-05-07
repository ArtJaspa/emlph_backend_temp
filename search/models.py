from django.db import models
from django.conf import settings
from case.models import Case

USER = settings.AUTH_USER_MODEL


class CaseSearchQuery(models.Model):
    user = models.ForeignKey(USER, on_delete=models.CASCADE)
    query = models.CharField(max_length=500)
    filters = models.JSONField(null=True, blank=True)
    search_at = models.DateTimeField(auto_now_add=True)
    results = models.ManyToManyField(Case, related_name='search_queries')
