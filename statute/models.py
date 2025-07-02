from django.db import models
from django.utils.text import slugify

class Statute(models.Model):
    STATUTE_STATUS_CHOICES = [
        ('active', 'Active'),
        ('amended', 'Amended'),
        ('repealed', 'Repealed'),
    ]

    CODE_TYPE_CHOICES = [
        ('civil', 'Civil'),
        ('penal', 'Penal'),
        ('labor', 'Labor'),
        ('tax', 'Tax'),
        ('commercial', 'Commercial'),
        ('constitutional', 'Constitutional'),
        ('administrative', 'Administrative'),
    ]

    id = models.CharField(max_length=100, primary_key=True)
    slug = models.SlugField(max_length=100)
    title = models.CharField(max_length=255)
    short_name = models.CharField(max_length=100)
    code_type = models.CharField(max_length=30, choices=CODE_TYPE_CHOICES, null=True, blank=True)
    jurisdiction = models.CharField(max_length=100, default='Philippines', null=True, blank=True)
    enactment_date = models.DateField(null=True, blank=True)
    effective_date = models.DateField(null=True, blank=True)
    enacting_body = models.CharField(max_length=255, null=True, blank=True)
    republic_act_no = models.CharField(max_length=50, blank=True, null=True)
    full_text_url = models.URLField(max_length=500, blank=True, null=True)
    raw_xml = models.TextField(null=True)
    status = models.CharField(max_length=20, choices=STATUTE_STATUS_CHOICES, null=True, blank=True)
    description = models.TextField(blank=True)
    subject_areas = models.JSONField(default=list, null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.short_name or self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.short_name} ({self.id})"
