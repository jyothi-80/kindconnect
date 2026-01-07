from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from ngos.models import NGOProfile
from events.models import Event
from users.models import CustomUser
from django.shortcuts import get_object_or_404, redirect
from events.models import VolunteerApplication
from .forms import CustomUserCreationForm, CustomAuthenticationForm
from django.http import HttpResponse
from django.contrib import messages
from datetime import datetime
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils.timezone import now


def home(request):
    return render(request, 'home.html')

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()

            # If the user is NGO, create NGOProfile and notify for approval
            if user.user_type == 'ngo':
                NGOProfile.objects.create(
                    user=user,
                    name=form.cleaned_data.get("name") or user.username,
                    contact_email=user.email,
                    vision=form.cleaned_data.get("vision") or "",
                    mission=form.cleaned_data.get("mission") or "",
                    category=form.cleaned_data.get("category") or "General",
                    logo=form.cleaned_data.get("logo"),
                    approved=False
                )
                messages.success(
                    request,
                    "Account created successfully. Please wait for Admin's approval!"
                )

            else:  # Volunteer message
                messages.success(request, "Account created successfully!")

            return redirect('login')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = CustomUserCreationForm()

    return render(request, 'users/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()

            # ---- NGO VALIDATION CHECK ----
            if user.user_type == 'ngo' and hasattr(user, 'ngoprofile'):
                status = user.ngoprofile.status  # pending | approved | rejected

                if status == "rejected":
                    messages.error(request, "Your NGO account has been rejected. Please contact admin.")
                    return redirect("login")

                if status != "approved":  # pending OR unexpected value
                    messages.warning(request, "Your NGO account is pending approval.")
                    return redirect("login")

            # SUCCESSFUL LOGIN
            login(request, user)

            # Redirect based on user role
            if user.user_type == 'admin':
                return redirect('admin_dashboard')
            elif user.user_type == 'ngo':
                return redirect('ngo_dashboard')
            else:
                return redirect('volunteer_dashboard')

        else:
            messages.error(request, "Invalid username or password")

    else:
        form = CustomAuthenticationForm()

    return render(request, 'users/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('home')

from django.db.models import Q, Count
from django.db.models.functions import TruncMonth

@login_required
def admin_dashboard(request):
    if request.user.user_type != "admin":
        messages.error(request, "Unauthorized access")
        return redirect("login")

    # ---------- SUMMARY COUNTS ----------
    total_ngos = NGOProfile.objects.count()
    approved_ngos = NGOProfile.objects.filter(status="approved").count()
    pending_ngos = NGOProfile.objects.filter(status="pending").count()
    rejected_ngos = NGOProfile.objects.filter(status="rejected").count()

    total_events = Event.objects.count()
    total_volunteers = CustomUser.objects.filter(user_type="volunteer").count()

    # ---------- FILTERS FOR TABLE ----------
    status_filter = request.GET.get("status", "all")
    search_query = request.GET.get("search", "")

    ngos_list = NGOProfile.objects.all().order_by("-id")

    if status_filter != "all":
        ngos_list = ngos_list.filter(status=status_filter)

    if search_query:
        ngos_list = ngos_list.filter(
            Q(name__icontains=search_query) |
            Q(contact_email__icontains=search_query)
        )

    # ---------- CHART DATA: MONTHLY REGISTRATIONS ----------
    monthly_data = (
        NGOProfile.objects
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(count=Count("id"))
        .order_by("month")
    )
    months = [item["month"].strftime("%b %Y") for item in monthly_data if item["month"]]
    month_counts = [item["count"] for item in monthly_data]

    # ---------- CHART DATA: CATEGORY DISTRIBUTION ----------
    category_data = (
        NGOProfile.objects
        .values("category")
        .annotate(count=Count("id"))
        .order_by("category")
    )
    category_labels = [item["category"] for item in category_data]
    category_counts = [item["count"] for item in category_data]

    # ---------- VOLUNTEERS VS EVENTS ----------
    volunteers_count = total_volunteers
    events_count = total_events

    context = {
        "total_ngos": total_ngos,
        "approved_ngos": approved_ngos,
        "pending_ngos": pending_ngos,
        "rejected_ngos": rejected_ngos,
        "total_events": total_events,
        "total_volunteers": total_volunteers,

        "ngos_list": ngos_list,
        "status_filter": status_filter,
        "search": search_query,

        # Chart data
        "months": months,
        "month_counts": month_counts,
        "category_labels": category_labels,
        "category_counts": category_counts,
        "volunteers_count": volunteers_count,
        "events_count": events_count,
    }

    return render(request, "users/admin_dashboard.html", context)

@login_required
def ngo_dashboard(request):
    try:
        ngo_profile = NGOProfile.objects.get(user=request.user)
    except NGOProfile.DoesNotExist:
        return HttpResponse("NGO profile not created yet. Please contact admin.")

    if request.method == "POST":
        # Update NGO profile
        ngo_profile.category = request.POST.get("category")
        ngo_profile.vision = request.POST.get("vision")
        ngo_profile.mission = request.POST.get("mission")

        if request.FILES.get("logo"):
            ngo_profile.logo = request.FILES["logo"]

        ngo_profile.save()
        messages.success(request, "NGO profile updated successfully!")
        return redirect("ngo_dashboard")

    if not ngo_profile.approved:
        return HttpResponse("Your NGO account is not approved yet. Please wait for admin approval.")

    my_events = Event.objects.filter(ngo=ngo_profile)
    
    context = {
        "ngo": ngo_profile,
        "ngo_name": getattr(ngo_profile, "name", request.user.username),
        "my_events": my_events,
    }
    return render(request, "users/ngo_dashboard.html", context)

@login_required
def volunteer_dashboard(request):
    today = now().date()
    query = request.GET.get('q', '')

    ngos = NGOProfile.objects.filter(approved=True)

    # Annotate date-only field
    events_queryset = Event.objects.annotate(
        event_date_only=Cast('date', DateField())
    ).filter(
        ngo__approved=True
    ).order_by('event_date_only')

    # Apply search
    if query:
        events_queryset = events_queryset.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(location__icontains=query)
        )

    # Pagination
    paginator = Paginator(events_queryset, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Get applied event IDs
    applied_event_ids = list(
        VolunteerApplication.objects.filter(volunteer=request.user)
        .values_list('event_id', flat=True)
    )

    # Ensure template receives the event_date_only field
    for event in page_obj:
        event.event_date_only = event.event_date_only or event.date.date()

    context = {
        "page_obj": page_obj,
        "events": page_obj,  # For backward compatibility
        "ngos": ngos,
        "query": query,
        "applied_event_ids": applied_event_ids,
        "today": today,
    }

    return render(request, "users/volunteer_dashboard.html", context)
@login_required
def approve_ngo(request, ngo_id):

    if request.user.user_type != "admin":
        messages.error(request, "Unauthorized action.")
        return redirect("login")

    ngo = get_object_or_404(NGOProfile, id=ngo_id)

    if ngo.status == "approved":
        messages.info(request, f"{ngo.name} is already approved.")
        return redirect("admin_dashboard")

    ngo.status = "approved"
    ngo.approved = True        # optional (kept in sync)
    ngo.save()

    messages.success(request, f"{ngo.name} approved successfully ✔")
    return redirect("admin_dashboard")

@login_required
def reject_ngo(request, ngo_id):

    if request.user.user_type != "admin":
        messages.error(request, "Unauthorized action.")
        return redirect("login")

    ngo = get_object_or_404(NGOProfile, id=ngo_id)

    ngo.status = "rejected"
    ngo.approved = False
    ngo.save()

    messages.error(request, f"{ngo.name} rejected ❌")
    return redirect("admin_dashboard")

@login_required
def restore_ngo(request, ngo_id):

    if request.user.user_type != "admin":
        messages.error(request, "Unauthorized action.")
        return redirect("login")

    ngo = get_object_or_404(NGOProfile, id=ngo_id)

    ngo.status = "pending"
    ngo.approved = False
    ngo.save()

    messages.info(request, f"{ngo.name} restored to pending ⏳")
    return redirect("admin_dashboard")
@login_required
def cancel_application(request, application_id):
    application = VolunteerApplication.objects.filter(
        id=application_id,
        volunteer=request.user
    ).first()

    if not application:
        messages.error(request, "Invalid request — this application does not belong to you.")
        return redirect("volunteer_dashboard")

    event = application.event

    # ❌ Prevent cancellation after event day
    if event.date <= now().date():
        messages.warning(request, "You can no longer cancel because the event has already passed.")
        return redirect("volunteer_dashboard")

    # ❌ Prevent cancelling approved ones if you want (optional)
    if application.status != "Pending":
        messages.warning(request, "You cannot cancel this application once approved or rejected.")
        return redirect("volunteer_dashboard")

    # 🗑️ Proceed with cancellation
    application.delete()
    event.volunteers_needed += 1
    event.save()

    messages.success(request, "Your application has been successfully cancelled.")
    return redirect("volunteer_dashboard")

def home(request):
    # Get unique categories from NGOProfile
    categories = NGOProfile.objects.values_list('category', flat=True).distinct()
    return render(request, 'home.html', {'categories': categories})

def about(request):
    return render(request, 'about.html', {'current_year': datetime.now().year})