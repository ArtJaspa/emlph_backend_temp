from django.contrib import admin
from .models import (
    Case,
    Citation,
    PracticeArea,

)
# Register your models here.
admin.site.register(Case)
admin.site.register(Citation)
admin.site.register(PracticeArea)
