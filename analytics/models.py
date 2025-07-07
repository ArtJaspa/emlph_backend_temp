from django.db import models

class ApiLog(models.Model):
    path = models.CharField(max_length=255)
    method = models.CharField(max_length=10)
    ip = models.GenericIPAddressField()
    timestamp = models.DateTimeField(auto_now_add=True)
