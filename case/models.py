from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings
import uuid
from django.utils.text import slugify
import random
import re, hashlib

USER = settings.AUTH_USER_MODEL


class PracticeArea(models.Model):
    name = models.CharField(max_length=100)
    def __str__(self):
        return f'{self.name}'

class Keyword(models.Model):
    text = models.CharField(max_length=500)
    def __str__(self) -> str:
        return f'{self.text}'

def generate_case_id(primary_case_number, decision_date):
    # Remove "No.", spaces, dots, dashes, etc.
    cleaned_number = re.sub(r'[^A-Za-z0-9]', '', primary_case_number.replace("No", ""))
    # Format date to YYYYMMDD
    date_str = decision_date.strftime("%Y%m%d")
    raw  =  f"{cleaned_number}{date_str}"
    hash_val = hashlib.sha256(raw.encode()).hexdigest()[:8]
    return hash_val.upper()

class Case(models.Model):
    id = models.CharField(primary_key=True, max_length=50, editable=False)
    uuid = models.CharField(max_length=50, editable=False, unique=True)
    slug = models.CharField(max_length=255, null=True, blank=True,  unique=True)
    publication = models.CharField(max_length=100, null=True, blank=True)
    identification = models.CharField(max_length=100, null=True, blank=True)
    primary_title = models.TextField()
    primary_case_number = models.CharField(max_length=255)
    decision_date = models.DateField()
    full_text = models.TextField()
    ponente = models.CharField(max_length = 255, null=True, blank=True)
    division = models.CharField(max_length = 255,null=True, blank=True)
    practice_areas = models.ManyToManyField(PracticeArea, blank=True)
    motion = models.CharField(max_length=500, null=True, blank=True)
    opinion = models.CharField(max_length=100, null=True, blank=True)

    preceding_case = models.OneToOneField(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    relationship_to_preceding_case = models.TextField(null=True, blank=True)
    raw_xml = models.TextField(null=True, blank=True)

    bookmarked_by = models.ManyToManyField(USER, related_name='bookmarked_cases', blank=True)
    downloaded_by = models.ManyToManyField(USER,related_name='downloaded_cases', blank=True)

    CASE_STATUS_CHOICES = [
         ('live', 'LIVE'),
         ('raw','RAW'),
         ('processing','PROCESSING'),
         ('onhold', 'ONHOLD')
    ]
    status = models.CharField(max_length=50, choices=CASE_STATUS_CHOICES, default='raw')
    fallo = models.TextField(null=True, blank=True)

    views = models.PositiveIntegerField(default=0)
    is_linked = models.BooleanField(default=False) 
    is_assigned = models.BooleanField(default=False)
    download_count = models.PositiveIntegerField(default=0)

    migrated_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)
    keywords = models.ManyToManyField(Keyword, related_name="cases", blank=True)

    def save(self, *args, **kwargs):
        if not self.slug and self.primary_case_number and self.decision_date:
            date_str = self.decision_date.strftime('%B-%d-%Y')
            base_slug = f"{self.primary_case_number}-{date_str}".lower().replace(',', '')
            self.slug = slugify(base_slug)
        
        # Generate case ID if not set
        if not self.id:
            self.id = generate_case_id(self.primary_case_number, self.decision_date)

        super().save(*args, **kwargs)

    def clean(self):
        super().clean() 
        if Case.objects.filter(primary_case_number=self.primary_case_number, decision_date=self.decision_date).exclude(id=self.id).exists():
            raise ValidationError(
                {'primary_number': f"A case with the GR Number {self.primary_case_number} and Decision Date {self.decision_date} already exists."}
            )

    class Meta:
        unique_together = ('primary_case_number', 'decision_date')

    def __str__(self):
        return f'{self.primary_case_number} |  {self.decision_date}'

class CaseCitation(models.Model):
    citing_case = models.ForeignKey('Case', on_delete=models.CASCADE, related_name='citations_made')
    cited_case = models.ForeignKey('Case', on_delete=models.CASCADE, related_name='citations_received')
    treatment = models.CharField(
        max_length=50,
        choices=[
            ('cited', 'Cited'),
            ('discussed', 'Discussed'),
            ('criticized', 'Criticized'),
            ('overruled_by_law', 'Overruled by Law'),
            ('overruled', 'Overruled'),
        ],
        null=True,
        blank=True
    )
    citation_type = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    ref_text = models.CharField(max_length=100, null=True, blank=True)

    # class Meta:
    #     unique_together = ('citing_case', 'cited_case')

class RecentlyOpenedCase(models.Model):
    user = models.ForeignKey(USER, on_delete=models.CASCADE)
    case = models.ForeignKey(Case, on_delete=models.CASCADE)
    first_viewed = models.DateTimeField(auto_now_add=True)
    last_viewed = models.DateTimeField(auto_now=True)

class ExternalPrecedingCase(models.Model):
    related_case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='external_preceding_cases')
    fallo = models.TextField(max_length=500, null=True, blank=True)
    primary_title = models.TextField()
    primary_case_number = models.CharField(max_length=255)
    decision_date = models.DateField()
    ponente = models.CharField(max_length = 255, null=True, blank=True)
    division = models.CharField(max_length = 255,null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    pdf_file = models.FileField(upload_to="documents/", null=True, blank=True)

class CaseSummary(models.Model):
    general = models.TextField(null=True, blank=True)
    key_facts = models.TextField(null=True, blank=True)
    legal_issues = models.TextField(null=True, blank=True)
    decision = models.TextField(null=True, blank=True)
    relevant_principles = models.TextField(null=True, blank=True)
    implications = models.TextField(null=True, blank=True)
    case = models.OneToOneField(Case, on_delete=models.CASCADE, related_name="summary")

    def __str__(self):
        return f'{self.case} summary'



class CaseXMLHistory(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="xml_history")
    xml_content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_undo = models.BooleanField(default=False)  # for redo tracking

    class Meta:
        ordering = ['-created_at']
