from django.db import models
from ngos.models import NGOProfile
from users.models import CustomUser
from django.utils import timezone

class Event(models.Model):
    ngo = models.ForeignKey(NGOProfile, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField()
    date = models.DateField()
    location = models.CharField(max_length=200)
    volunteers_needed = models.PositiveIntegerField()
    is_completed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.title} by {self.ngo.name}"

class VolunteerApplication(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Accepted", "Accepted"),
        ("Rejected", "Rejected"),
        ("Completed", "Completed"),  # ✅ new
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    volunteer = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    applied_on = models.DateTimeField(default=timezone.now)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    def __str__(self):
        return f"{self.volunteer.username} - {self.event.title}"