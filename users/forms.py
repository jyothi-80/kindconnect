from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser
from ngos.models import NGOProfile


class CustomUserCreationForm(UserCreationForm):
    # Extra fields for NGO registration
    vision = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Enter NGO Vision'})
    )
    mission = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Enter NGO Mission'})
    )
    category = forms.ChoiceField(
        required=False,
        choices=[
            ('Education', 'Education'),
            ('Health', 'Health'),
            ('Environment', 'Environment'),
            ('Women Empowerment', 'Women Empowerment'),
            ('General', 'General'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    logo = forms.ImageField(required=False)

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'password1', 'password2', 'user_type']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter email'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'}),
            'password2': forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password'}),
            'user_type': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        user_type = cleaned_data.get("user_type")

        # If user is NGO, then vision, mission, category are mandatory
        if user_type == "ngo":
            if not cleaned_data.get("vision"):
                self.add_error("vision", "Vision is required for NGO users.")
            if not cleaned_data.get("mission"):
                self.add_error("mission", "Mission is required for NGO users.")
            if not cleaned_data.get("category"):
                self.add_error("category", "Category is required for NGO users.")

        return cleaned_data


class CustomAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter username'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'})
    )
