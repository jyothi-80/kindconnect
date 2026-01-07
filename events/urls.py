from django.urls import path
from . import views
from .views import category_events
from events.views import undo_cancel


urlpatterns = [
    path('add/', views.add_event, name='add_event'),
    path('edit/<int:event_id>/', views.edit_event, name='edit_event'),
    path('delete/<int:event_id>/', views.delete_event, name='delete_event'),
    path("volunteer/dashboard/", views.volunteer_dashboard, name="volunteer_dashboard"),
    path('apply/<int:event_id>/', views.apply_event, name='apply_event'),
    path('cancel/<int:application_id>/', views.cancel_application, name='cancel_application'),
    path('ngo/applications/<int:event_id>/', views.ngo_applications, name='ngo_applications'),
    path("volunteer/applications/", views.my_applications, name="my_applications"),
    path("applications/<int:application_id>/certificate/", views.download_certificate, name="download_certificate"),
    path('explore/', views.explore_events, name='explore_events'),path('explore/', views.explore_events, name='explore_events'),
    path('category/<str:category_name>/', category_events, name='category_events'),
    path("events/undo/<int:application_id>/", undo_cancel, name="undo_cancel"),
]
