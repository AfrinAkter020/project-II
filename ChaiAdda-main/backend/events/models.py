from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone



class User(AbstractUser):
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    university = models.CharField(max_length=100, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_admin = models.BooleanField(default=False)


class Category(models.Model):
    """Event categories like Academic, Cultural, Sports, etc."""
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default='#6366f1')  # Hex color code
    
    class Meta:
        verbose_name_plural = "Categories"
    
    def __str__(self):
        return self.name


class Club(models.Model):
    name = models.CharField(max_length=200, unique=True)
    category = models.CharField(max_length=100, default='Student Club')
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='club_logos/', blank=True, null=True)
    cover_image = models.ImageField(upload_to='club_covers/', blank=True, null=True)
    contact_name = models.CharField(max_length=100, blank=True)
    contact_email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class ClubFollow(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='club_follows')
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'club')

    def __str__(self):
        return f'{self.user.username} follows {self.club.name}'


class Event(models.Model):
    """Event model for campus events"""
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='events')
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_events')
    
    # Event details
    date = models.DateField()
    time = models.TimeField()
    location = models.CharField(max_length=200)
    capacity = models.PositiveIntegerField(default=50)
    image = models.ImageField(upload_to='event_images/', blank=True, null=True)
    club = models.ForeignKey(Club, on_delete=models.SET_NULL, blank=True, null=True, related_name='events')
    volunteer_needed = models.BooleanField(default=False)
    volunteer_roles = models.TextField(blank=True)
    
    # Event status
    is_active = models.BooleanField(default=True)
    requires_registration = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', '-time']
    
    def __str__(self):
        return f"{self.title} - {self.date}"
    
    @property
    def is_past(self):
        """Check if event is in the past"""
        from datetime import datetime, time
        event_datetime = datetime.combine(self.date, self.time)
        return timezone.now() > timezone.make_aware(event_datetime)
    
    @property
    def attendee_count(self):
        """Get number of attendees"""
        return self.attendances.filter(status='attending').count()
    
    @property
    def available_spots(self):
        """Get available spots for the event"""
        return max(0, self.capacity - self.attendee_count)

class Attendance(models.Model):
    """Attendance model for event participation"""
    STATUS_CHOICES = [
        ('attending', 'Attending'),
        ('maybe', 'Maybe'),
        ('not_attending', 'Not Attending'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='attendances')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='attending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('user', 'event')
    
    def __str__(self):
        return f"{self.user.first_name} - {self.event.title} ({self.status})"


class EventHighlight(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.SET_NULL,
        related_name='highlights',
        blank=True,
        null=True,
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='event_highlights',
    )
    image = models.ImageField(upload_to='event_highlights/')
    caption = models.CharField(max_length=240)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.event.title if self.event else 'Community'} highlight by {self.user.first_name}"


from .volunteer_models.application import VolunteerApplication
