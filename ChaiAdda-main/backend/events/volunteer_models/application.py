from django.conf import settings
from django.db import models

from .assignment import VolunteerAssignmentFields
from .check_in import VolunteerCheckInFields
from .completion import VolunteerCompletionFields
from .requested_role import VolunteerRequestedRoleFields


class VolunteerApplicationFields(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
    ]

    event = models.ForeignKey('events.Event', on_delete=models.CASCADE, related_name='volunteer_applications')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='volunteer_applications')
    skills = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class VolunteerApplication(
    VolunteerApplicationFields,
    VolunteerRequestedRoleFields,
    VolunteerAssignmentFields,
    VolunteerCheckInFields,
    VolunteerCompletionFields,
):
    class Meta:
        ordering = ['created_at']
        constraints = [
            models.UniqueConstraint(fields=('event', 'user'), name='unique_volunteer_application_per_event_user'),
        ]

    def __str__(self):
        return f"{self.user} - {self.event.title} ({self.status})"