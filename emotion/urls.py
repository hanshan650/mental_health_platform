# emotion/urls.py

from django.urls import path
from . import views

app_name = 'emotion'

urlpatterns = [
    
    # 情绪相机
    path('camera/', views.emotion_camera, name='camera'),
    path('api/upload-analyze/', views.upload_analyze, name='upload_analyze'),
    path('api/save-to-diary/', views.save_to_diary, name='save_to_diary'),
]