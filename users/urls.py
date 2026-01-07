from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboards
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('ngo/dashboard/', views.ngo_dashboard, name='ngo_dashboard'),
    path('volunteer/dashboard/', views.volunteer_dashboard, name='volunteer_dashboard'),

    # Admin NGO Management
    path('admin/approve-ngo/<int:ngo_id>/', views.approve_ngo, name='approve_ngo'),
    path('admin/reject-ngo/<int:ngo_id>/', views.reject_ngo, name='reject_ngo'),
    path('admin/restore-ngo/<int:ngo_id>/', views.restore_ngo, name='restore_ngo'),  # <-- Added here

    # Volunteer Actions
    path('volunteer/cancel/<int:app_id>/', views.cancel_application, name='cancel_application'),

    # Misc
    path('about/', views.about, name='about'),
]
