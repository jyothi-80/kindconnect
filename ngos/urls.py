from django.urls import path
from . import views

urlpatterns = [
    path('', views.ngo_list, name='ngo_list'),
    path('<int:ngo_id>/', views.ngo_detail, name='ngo_detail'),  # For individual NGO
]
