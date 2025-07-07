from django.db import models
from django.conf import settings
from case.models import Case

from django.utils import timezone
from django.core.validators import MinValueValidator
import json

USER = settings.AUTH_USER_MODEL


class SearchLog(models.Model):
    # Basic search info
    query = models.CharField(max_length=500, db_index=True)
    user = models.ForeignKey(USER, on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(db_index=True)
    user_agent = models.TextField(blank=True)

    # Search filters (store as JSON for flexibility)
    filters = models.JSONField(default=dict, blank=True)

    # Results info
    result_count = models.IntegerField(validators=[MinValueValidator(0)])
    execution_time = models.FloatField(help_text="Search execution time in seconds")

    # Metadata
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    session_id = models.CharField(max_length=50, blank=True, db_index=True)

    # Analytics fields
    clicked_result = models.BooleanField(default=False)
    clicked_result_id = models.IntegerField(null=True, blank=True)
    clicked_result_position = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = 'search_logs'
        indexes = [
            models.Index(fields=['query', 'timestamp']),
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
        ]
        ordering = ['-timestamp']

    def __str__(self):
        return f"Search: '{self.query}' at {self.timestamp}"

    @property
    def filters_display(self):
        """Human readable filters display"""
        if not self.filters:
            return "No filters"

        display_parts = []
        for key, value in self.filters.items():
            if value:
                display_parts.append(f"{key}: {value}")
        return ", ".join(display_parts) if display_parts else "No filters"

class PopularSearch(models.Model):
    """Aggregated popular searches for performance"""
    query = models.CharField(max_length=500, unique=True, db_index=True)
    search_count = models.IntegerField(default=0)
    last_searched = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'popular_searches'
        ordering = ['-search_count', '-last_searched']

    def __str__(self):
        return f"'{self.query}' ({self.search_count} searches)"

class SearchQueryLog(models.Model):
    pass
