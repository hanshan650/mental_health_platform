from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('family/', views.family_account_view, name='family_account'),
    path('change_password/', views.change_password_view, name='change_password'),
    path('self_space/', views.self_space_view, name='self_space'),
]
