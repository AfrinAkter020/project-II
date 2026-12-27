from django.db import models


class VolunteerRequestedRoleFields(models.Model):
    requested_role = models.CharField(max_length=100)

    class Meta:
        abstract = True