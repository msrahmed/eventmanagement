from django.contrib.auth.models import AbstractUser
from django.db import models


class OrganizationUnit(models.Model):
    name = models.CharField(max_length=150)
    parent = models.ForeignKey('self',
                               null=True,
                               blank=True,
                               related_name='children',
                               on_delete=models.CASCADE)

    def __str__(self):
        return self.name

class User(AbstractUser):
    org_unit = models.ForeignKey(OrganizationUnit,
                                 null=True,
                                 blank=True,
                                 on_delete=models.CASCADE)

    def is_main_admin(self):
        return self.is_superuser

    def is_unit_admin(self):
        return self.org_unit is not None and not self.is_superuser
