from django.shortcuts import get_object_or_404, redirect, render
from .models import Event
from .forms import EventForm
from django.contrib.auth.decorators import login_required
from ngos.models import NGOProfile
from .models import Event, VolunteerApplication
from django.contrib import messages
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape, A5
from reportlab.lib.units import inch
from reportlab.lib import colors
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from django.shortcuts import render
from ngos.models import NGOProfile
from django.core.paginator import Paginator
from django.utils.timezone import now, timedelta
from django.db.models import Q

@login_required
def edit_event(request, event_id):

    ngo_profile = NGOProfile.objects.get(user=request.user)
    
    # Approval check
    if not ngo_profile.approved:
        return render(request, 'users/ngo_pending.html')   
 
    event = get_object_or_404(Event, id=event_id, ngo__user=request.user)
    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            return redirect('ngo_dashboard')
    else:
        form = EventForm(instance=event)
    return render(request, 'events/edit_event.html', {'form': form})

@login_required
def delete_event(request, event_id):
    
    ngo_profile = NGOProfile.objects.get(user=request.user)
    
    # Approval check
    if not ngo_profile.approved:
        return render(request, 'users/ngo_pending.html')
 
    event = get_object_or_404(Event, id=event_id, ngo__user=request.user)
    event.delete()
    return redirect('ngo_dashboard')

@login_required
def add_event(request):
    ngo_profile = NGOProfile.objects.get(user=request.user)

    if not ngo_profile.approved:
        return render(request, 'users/ngo_pending.html')
    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.ngo = ngo_profile
            event.save()
            return redirect('ngo_dashboard')
    else:
        form = EventForm()
    return render(request, 'events/add_event.html', {'form': form})

@login_required
def volunteer_dashboard(request):

    today = now().date()

    ngos = NGOProfile.objects.filter(approved=True)

    # ⚠️ NO FILTERING – show ALL events
    events_list = Event.objects.all().order_by('-date')

    query = request.GET.get("q")
    if query:
        events_list = events_list.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(location__icontains=query) |
            Q(ngo__name__icontains=query) |
            Q(date__icontains=query)
        )
    paginator = Paginator(events_list, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    applied_event_ids = VolunteerApplication.objects.filter(
        volunteer=request.user
    ).values_list("event_id", flat=True)

    return render(request, "users/volunteer_dashboard.html", {
        "ngos": ngos,
        "page_obj": page_obj,
        "query": query,
        "applied_event_ids": applied_event_ids,
        "today": today,   # ✅ REQUIRED
    })
        
@login_required
def apply_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    today = now().date()

    # ❌ Block if event is over
    if event.date < today or event.is_completed:
        messages.error(request, "This event has already ended.")
        return redirect("volunteer_dashboard")

    # ❌ Block if slots are full
    if event.volunteers_needed <= 0:
        messages.warning(request, "No volunteer slots available.")
        return redirect("volunteer_dashboard")

    # ❌ Block duplicate application
    existing_application = VolunteerApplication.objects.filter(
        volunteer=request.user, event=event
    ).first()

    if existing_application:
        messages.info(
            request,
            "You have already applied for this event. Please wait for NGO approval."
        )
        return redirect("volunteer_dashboard")

    # ✅ Create application
    VolunteerApplication.objects.create(
        volunteer=request.user,
        event=event,
        status="Pending"
    )

    messages.success(request, "Application submitted successfully!")
    return redirect("volunteer_dashboard")

@login_required
def cancel_application(request, application_id):
    application = get_object_or_404(
        VolunteerApplication,
        id=application_id,
        volunteer=request.user
    )

    event = application.event

    if event.date <= now().date():
        return render(request, "events/cancel_success.html", {
            "event": event,
            "application": application,
            "status_msg": "This event has already ended — cancellation is closed.",
            "can_undo": False
        })

    # Mark cancel instead of delete
    application.status = "Cancelled"
    application.cancelled_at = now()
    application.save()

    # Free slot
    if event.volunteers_needed is not None:
        event.volunteers_needed += 1
        event.save()

    return render(request, "events/cancel_success.html", {
        "event": event,
        "application": application,
        "status_msg": "Your application has been cancelled successfully!",
        "can_undo": True
    })
@login_required
def ngo_applications(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    # Ensure NGO owns the event
    if event.ngo.user != request.user:
        messages.error(request, "You are not authorized to view this page.")
        return redirect("ngo_dashboard")

    applications = event.volunteerapplication_set.all()

    if request.method == "POST":
        app_id = request.POST.get("application_id")
        action = request.POST.get("action")
        application = VolunteerApplication.objects.get(id=app_id)

        if action == "accept":
            if application.status != "Accepted":  # prevent double decrement
                application.status = "Accepted"
                application.save()
                
                # Reduce slots only when volunteer is approved
                if event.volunteers_needed > 0:
                    event.volunteers_needed -= 1
                    event.save()

                messages.success(request, f"{application.volunteer.username} has been approved!")
            else:
                messages.info(request, f"{application.volunteer.username} is already approved.")

        elif action == "reject":
            if application.status != "Rejected":
                application.status = "Rejected"
                application.save()
                messages.info(request, f"{application.volunteer.username}'s application has been rejected.")
            else:
                messages.warning(request, f"{application.volunteer.username} was already rejected.")

        return redirect("ngo_applications", event_id=event.id)

    return render(request, "events/ngo_applications.html", {
        "event": event,
        "applications": applications,
    })

@login_required
def my_applications(request):
    today = now().date()

    # 🔹 Mark past events as completed
    Event.objects.filter(date__lt=today, is_completed=False).update(is_completed=True)

    applications = VolunteerApplication.objects.filter(volunteer=request.user)
    return render(request, "events/my_applications.html", {
        "applications": applications,
    })

@login_required
def download_certificate(request, application_id):
    application = VolunteerApplication.objects.get(id=application_id, volunteer=request.user)

    # ✅ Certificate only if event completed
    if application.status != "Accepted" or application.event.date >= now().date():
        return HttpResponse("Certificate not available until event is completed.", status=403)

    # PDF response
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename=\"certificate_{application.event.title}.pdf\"'

    # Use smaller page size (landscape A5 looks neat for certificates)
    p = canvas.Canvas(response, pagesize=landscape(A5))
    width, height = landscape(A5)

    # ========== BORDER ==========
    margin = 25
    p.setStrokeColor(colors.darkblue)
    p.setLineWidth(3)
    p.rect(margin, margin, width - 2*margin, height - 2*margin, stroke=1, fill=0)

    # Inner thin border
    p.setStrokeColor(colors.grey)
    p.setLineWidth(1)
    p.rect(margin + 8, margin + 8, width - 2*(margin + 8), height - 2*(margin + 8), stroke=1, fill=0)

    # ========== HEADER ==========
    # NGO Logo at top center
    if hasattr(application.event.ngo, "logo") and application.event.ngo.logo:
        try:
            logo_path = application.event.ngo.logo.path
            p.drawImage(logo_path, width/2 - 40, height - 110, width=80, height=60, preserveAspectRatio=True, mask="auto")
        except:
            pass

    # Title
    p.setFont("Helvetica-Bold", 24)
    p.setFillColor(colors.darkblue)
    p.drawCentredString(width/2, height - 130, "CERTIFICATE OF APPRECIATION")

    # Subtitle
    p.setFont("Helvetica", 13)
    p.setFillColor(colors.black)
    p.drawCentredString(width/2, height - 160, "This certificate is proudly presented to")

    # Volunteer Name
    volunteer_name = application.volunteer.get_full_name() or application.volunteer.username
    p.setFont("Helvetica-Bold", 22)
    p.setFillColor(colors.darkgreen)
    p.drawCentredString(width/2, height - 190, volunteer_name)

    # Contribution line
    p.setFont("Helvetica", 12)
    p.setFillColor(colors.black)
    contrib = f"for actively volunteering in \"{application.event.title}\""
    p.drawCentredString(width/2, height - 220, contrib)

    # Event details
    event_date = application.event.date.strftime("%d %B %Y")
    details = f"Event Date: {event_date}   |   Location: {application.event.location}"
    p.setFont("Helvetica-Oblique", 11)
    p.drawCentredString(width/2, height - 245, details)

    # NGO name
    ngo_text = f"Organized by: {application.event.ngo.name}"
    p.setFont("Helvetica-Bold", 12)
    p.drawCentredString(width/2, height - 270, ngo_text)

    # Appreciation line
    p.setFont("Helvetica", 11)
    p.setFillColor(colors.black)
    p.drawCentredString(width/2, height - 295, "We sincerely appreciate your contribution and dedication.")

    # Issue Date
    issue_text = f"Issued on: {now().strftime('%d %B %Y')}"
    p.setFont("Helvetica", 10)
    p.drawCentredString(width/2, height - 315, issue_text)

    # ========== FOOTER ==========
    # NGO logo (bottom center, slightly lowered for balance)
    footer_y = 60  # perfect balance between too high (80) and border (35)

    if hasattr(application.event.ngo, "logo") and application.event.ngo.logo:
        try:
            logo_path = application.event.ngo.logo.path
            p.drawImage(logo_path, width/2 - 25, footer_y, width=50, height=40, preserveAspectRatio=True, mask="auto")
        except:
            pass

    p.setFont("Helvetica-Oblique", 10)
    p.setFillColor(colors.darkblue)
    verify_text = f"Digitally Verified by {application.event.ngo.name}"
    p.drawCentredString(width/2, footer_y - 18, verify_text)

    # Finish
    p.showPage()
    p.save()
    return response
def explore_events(request):
    return render(request, 'events/explore_events.html')

def category_events(request, category_name):
    # Fetch events where the NGO's category matches
    events_list = Event.objects.filter(ngo__category=category_name)

    return render(request, 'events/category_events.html', {
        'events': events_list, 
        'category': category_name
    })
    
@login_required
def undo_cancel(request, application_id):
    application = get_object_or_404(
        VolunteerApplication,
        id=application_id,
        volunteer=request.user
    )

    if application.status != "Cancelled":
        messages.error(request, "Nothing to undo.")
        return redirect("my_applications")

    if application.cancelled_at and now() - application.cancelled_at > UNDO_TIME_LIMIT:
        messages.warning(request, "Undo period has expired.")
        return redirect("my_applications")

    # Restore application
    application.status = "Pending"
    application.cancelled_at = None
    application.save()

    event = application.event
    event.volunteers_needed -= 1
    event.save()

    messages.success(request, "Cancellation undone successfully! Your spot is restored.")
    return redirect("volunteer_dashboard")

