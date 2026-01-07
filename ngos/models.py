from django.db import models
from users.models import CustomUser

class NGOProfile(models.Model):
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    description = models.TextField()
    contact_email = models.EmailField()
    logo = models.ImageField(upload_to='ngo_logos/', null=True, blank=True)

    category = models.CharField(
        max_length=100,
        choices=[
            ('Education', 'Education'),
            ('Health', 'Health'),
            ('Environment', 'Environment'),
            ('Women Empowerment', 'Women Empowerment'),
            ('General', 'General'),
        ],
        default='General'
    )

    approved = models.BooleanField(default=False)  # can keep for backwards compatibility (optional)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # New status field
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    # Additional fields
    vision = models.TextField(blank=True, null=True)
    mission = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name
