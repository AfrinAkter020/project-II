from django.db import models


class VolunteerCheckInFields(models.Model):
    checked_in_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True