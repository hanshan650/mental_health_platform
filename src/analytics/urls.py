from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('heatmap/', views.heatmap_view, name='heatmap'),
    path('heatmap/data/', views.get_heatmap_data, name='heatmap_data'),
    path('weekly/', views.weekly_report_view, name='weekly_report'),
    path('weekly/<int:report_id>/', views.get_report_detail, name='report_detail'),
]