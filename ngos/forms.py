from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import NGOProfile
from django.contrib.auth.models import User

class NGOProfileForm(forms.ModelForm):
    class Meta:
        model = NGOProfile
        fields = ["name", "contact_email", "vision", "mission", "category"]
        widgets = {
            "vision": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Enter your vision"}),
            "mission": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Enter your mission"}),
            "category": forms.TextInput(attrs={"class": "form-control", "placeholder": "Education, Health, Environment..."}),
        }
