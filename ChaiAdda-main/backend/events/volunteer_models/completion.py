from django.db import models


class VolunteerCompletionFields(models.Model):
    completed_at = models.DateTimeField(null=True, blank=True)
    certificate_note = models.CharField(max_length=255, blank=True)

    class Meta:
        abstract = True