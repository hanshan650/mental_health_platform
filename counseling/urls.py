# counseling/urls.py

from django.urls import path
from . import views

app_name = 'counseling'

urlpatterns = [
    # 辅导员端
    path('counselor/', views.counselor_dashboard, name='counselor_dashboard'),
    path('counselor/start/<int:student_id>/', views.counselor_start_room, name='counselor_start_room'),
    path('counselor/room/<str:room_code>/', views.counselor_room, name='counselor_room'),
    path('counselor/accept/<str:room_code>/', views.counselor_accept_room, name='counselor_accept_room'),
    path('counselor/end/<str:room_code>/', views.counselor_end_room, name='counselor_end_room'),
    path('counselor/management/', views.counselor_management, name='counselor_management'),
    path('counselor/add/<int:user_id>/', views.add_counselor, name='add_counselor'),
    path('counselor/remove/<int:user_id>/', views.remove_counselor, name='remove_counselor'),
    
    # 学生端
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('student/request/<int:counselor_id>/', views.student_request_room, name='student_request_room'),
    path('student/room/<str:room_code>/', views.student_room, name='student_room'),
    
    # 报告
    path('report/<str:room_code>/', views.view_report, name='view_report'),
    path('report/<str:room_code>/save/', views.save_report, name='save_report'),
    
    # API
    path('api/analyze-emotion/<str:room_code>/', views.analyze_emotion, name='analyze_emotion'),
    path('api/emotion-trend/<str:room_code>/', views.get_emotion_trend, name='get_emotion_trend'),
    path('api/emotion-status/<str:room_code>/', views.get_emotion_status, name='get_emotion_status'),
    path('api/end-room/<str:room_code>/', views.api_end_room, name='api_end_room'),
]