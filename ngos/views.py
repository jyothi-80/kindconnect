from .models import NGOProfile
from django.shortcuts import render, get_object_or_404
from events.models import Event


def ngo_list(request):
    # Show only approved NGOs
    ngos = NGOProfile.objects.filter(approved=True)
    return render(request, 'ngos/ngo_list.html', {'ngos': ngos})

from django.core.paginator import Paginator

def ngo_detail(request, ngo_id):
    ngo = get_object_or_404(NGOProfile, id=ngo_id)
    events_list = Event.objects.filter(ngo=ngo).order_by('-date')  # latest first
    paginator = Paginator(events_list, 12)  # 12 events per page
    page_number = request.GET.get('page')
    events = paginator.get_page(page_number)
    
    context = {
        'ngo': ngo,
        'events': events
    }
    return render(request, 'ngos/ngo_detail.html', context)