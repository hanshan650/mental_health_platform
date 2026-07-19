from django.urls import path
from . import views

app_name = 'chatbot'

urlpatterns = [
    path('', views.chat_home, name='chat_home'),
    path('new/', views.new_chat, name='new_chat'),
    path('<int:session_id>/', views.chat_room, name='chat_room'),
    path('<int:session_id>/send/', views.send_message, name='send_message'),
    path('<int:session_id>/end/', views.end_chat, name='end_chat'),
    path('mood-diary/', views.mood_diary, name='mood_diary'),
    path('mood-diary/list/', views.mood_diary_list, name='mood_diary_list'),
    path('mood-diary/<int:diary_id>/', views.mood_diary_detail, name='mood_diary_detail'),
]