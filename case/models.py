from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings
import uuid
from django.utils.text import slugify
from .handlers import CaseXMLHandler

USER = settings.AUTH_USER_MODEL

class PracticeArea(models.Model):
    name = models.CharField(max_length=100)
    def __str__(self):
        return f'{self.name}'

class Case(models.Model):
    id = models.CharField(primary_key=True, max_length=50, editable=False)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, null=True)
    slug = models.CharField(max_length=255, null=True, blank=True,  unique=True)
    primary_title = models.TextField()
    primary_case_number = models.CharField(max_length=255)
    decision_date = models.DateField()
    full_text = models.TextField()
    ponente = models.CharField(max_length = 255, null=True, blank=True)
    division = models.CharField(max_length = 255,null=True, blank=True)
    practice_areas = models.ManyToManyField(PracticeArea, blank=True)
    motion = models.CharField(max_length=500, null=True, blank=True)
    opinion = models.CharField(max_length=100, null=True, blank=True)
    summary = models.TextField(null=True, blank=True)
    preceding_case = models.OneToOneField(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    relationship_to_preceding_case = models.TextField(null=True, blank=True)
    raw_xml = models.TextField(null=True, blank=True)
    #Case analysis
    cited = models.IntegerField(default=0)
    discussed = models.IntegerField(default=0)
    criticized = models.IntegerField(default=0)
    overruled_by_law = models.IntegerField(default=0)
    overruled = models.IntegerField(default=0)
    bookmarked_by = models.ManyToManyField(USER, related_name='bookmarked_cases', blank=True)

    CASE_STATUS_CHOICES = [
         ('live', 'LIVE'),
         ('raw','RAW'),
         ('processing','PROCESSING'),
         ('onhold', 'ONHOLD')
    ]
    status = models.CharField(max_length=50, choices=CASE_STATUS_CHOICES, default='raw')
    fallo = models.TextField(null=True, blank=True)

    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    views = models.PositiveIntegerField(default=0)


    @property
    def xml_handler(self):
        return CaseXMLHandler(self.raw_xml)


    def save(self, *args, **kwargs):
        if not self.slug and self.primary_case_number and self.decision_date:
            date_str = self.decision_date.strftime('%B-%d-%Y')
            base_slug = f"{self.primary_case_number}-{date_str}".lower().replace(',', '')
            self.slug = slugify(base_slug)
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()  # Call parent clean method
        # Check if the combination of primary_number and decision_date already exists
        if Case.objects.filter(primary_case_number=self.primary_case_number, decision_date=self.decision_date).exclude(id=self.id).exists():
            raise ValidationError(
                {'primary_number': f"A case with the GR Number {self.primary_case_number} and Decision Date {self.decision_date} already exists."}
            )

    class Meta:
        unique_together = ('primary_case_number', 'decision_date')

    def __str__(self):
        return f'{self.primary_case_number} |  {self.decision_date}'

# class Citation(models.Model):
#      TREATMENT_CHOICES = [
#           ('cited', 'CITED'),
#           ('discussed','DISCUSSED'),
#           ('criticized','CRITICIZED'),
#           ('overruled by law', 'OVERRULED BY LAW'),
#           ('overruled','OVERRULED')
#      ]
#      CITE_TYPE_CHOICES = [
#          ('statute','STATUTE'),
#          ('rule','RULE'),
#          ('case','CASE'),
#      ]
#      cite_type = models.CharField(max_length=50, choices=CITE_TYPE_CHOICES, null=True, blank=True)
#      case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='citations')
#      text = models.TextField()
#      treatment = models.CharField(max_length=50, choices=TREATMENT_CHOICES)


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

    pdf_file = models.FileField(upload_to="documents/", null=True, blank=True)
