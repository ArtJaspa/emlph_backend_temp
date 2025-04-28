from django.db import models
from .helpers import generate_unique_case_id
from django.core.exceptions import ValidationError


class PracticeArea(models.Model):
    name = models.CharField(max_length=100)
    def __str__(self):
        return f'{self.name}'




class Case(models.Model):
    id = models.CharField(primary_key=True, max_length=50, editable=False)
    primary_title = models.TextField()
    primary_docket = models.CharField(max_length=255)
    decision_date = models.DateField()
    full_text = models.TextField()
    ponente = models.CharField(max_length = 255)
    division = models.CharField(max_length = 255)
    practice_areas = models.ManyToManyField(PracticeArea, blank=True)
    motion = models.CharField(max_length=500, null=True, blank=True)
    preceding_case = models.OneToOneField(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    relationship_to_preceding_case = models.TextField(null=True, blank=True)
    raw_xml = models.TextField(null=True, blank=True)
    #Case analysis
    cited_count = models.IntegerField(default=0)
    discussed_count = models.IntegerField(default=0)
    criticized_count = models.IntegerField(default=0)
    overruled_by_law_count = models.IntegerField(default=0)
    overruled_count = models.IntegerField(default=0)

    CASE_STATUS_CHOICES = [
         ('live', 'LIVE'),
         ('raw','RAW'),
         ('processing','PROCESSING')
    ]
    status = models.CharField(max_length=50, choices=CASE_STATUS_CHOICES, default='raw')
    matter_result = models.TextField(null=True, blank=True)


    def clean(self):
        super().clean()  # Call parent clean method
        # Check if the combination of primary_number and decision_date already exists
        if Case.objects.filter(primary_docket=self.primary_docket, decision_date=self.decision_date).exclude(id=self.id).exists():
            raise ValidationError(
                {'primary_number': f"A case with the GR Number {self.primary_docket} and Decision Date {self.decision_date} already exists."}
            )

    class Meta:
        unique_together = ('primary_docket', 'decision_date')

    def __str__(self):
        return f'{self.primary_docket} |  {self.decision_date}'


class Citation(models.Model):

     TREATMENT_CHOICES = [
          ('cited', 'CITED'),
          ('discussed','DISCUSSED'),
          ('criticized','CRITICIZED'),
          ('overruled by law', 'OVERRULED BY LAW'),
          ('overruled','OVERRULED')
     ]
     case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='citations')
     selected_text = models.TextField()
     external_link =  models.CharField(max_length=255, null=True, blank=True)
     jurisdiction = models.CharField(max_length=255, null=True, blank=True)
     pattern = models.CharField(max_length=255, blank=True, null=True)
     treatment = models.CharField(max_length=50, choices=TREATMENT_CHOICES)
