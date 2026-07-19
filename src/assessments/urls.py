# assessments/urls.py

from django.urls import path
from . import views

app_name = 'assessments'

urlpatterns = [
    path('start/', views.start_assessment, name='start'), 
    path('fill/<int:session_id>/', views.fill_assessment, name='fill'),
    path('evaluate/<int:session_id>/', views.ai_evaluate, name='evaluate'),
    path('result/<int:session_id>/', views.view_assessment_detail, name='detail'),
    path('history/', views.history_assessments, name='history'),
    path('rate/<int:question_id>/', views.rate_question_view, name='rate'),
    path('export/<int:session_id>/pdf/', views.export_assessment_pdf, name='export_pdf'),
]