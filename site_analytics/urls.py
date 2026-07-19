from django.urls import path
from . import views

app_name = 'site_analytics'

urlpatterns = [
    path('weekly/', views.weekly_visits, name='weekly_visits'),
]
