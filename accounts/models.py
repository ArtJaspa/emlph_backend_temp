from django.contrib.auth.models import AbstractUser
from django.db import models
from .managers import UserManager
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import timedelta

class User(AbstractUser):
    OCCUPATION_CHOICES = [
        ('law student', "LAW STUDENT"),
        ('lawyer', "LAWYER"),
        ('bar candidate', "BAR CANDIDATE"),
    ]


    email = models.EmailField(_("email address"), unique=True)
    occupation = models.CharField(max_length=100, choices=OCCUPATION_CHOICES, null=True, blank=True)
    company = models.CharField(max_length=255, null=True, blank=True)
    username = models.CharField(max_length=255, null=True, blank=True, unique=True)
    last_activity = models.DateTimeField(null=True, blank=True)
    profile_image = models.ImageField(upload_to="profiles/", null=True, blank=True)



    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()


    @property
    def is_online(self):
        if not self.last_activity:
            return False
        return self.last_activity >= timezone.now() - timedelta(minutes=5)



    def __str__(self):
        return self.email
