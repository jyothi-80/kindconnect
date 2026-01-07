from django.shortcuts import render
from datetime import datetime
from ngos.models import NGOProfile

def home(request):
    categories = NGOProfile.objects.values_list('category', flat=True).distinct()
    return render(request, 'home.html', {'categories': categories})
