from django.db import models


class VolunteerAssignmentFields(models.Model):
    assigned_role = models.CharField(max_length=100, blank=True)
    reporting_time = models.TimeField(null=True, blank=True)
    shift_start = models.TimeField(null=True, blank=True)
    shift_end = models.TimeField(null=True, blank=True)
    duty_zone = models.CharField(max_length=100, blank=True)

    class Meta:
        abstract = True