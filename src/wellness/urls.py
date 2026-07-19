from django.urls import path

from . import views

app_name = "wellness"

urlpatterns = [
    path("breathing/", views.breathing_room, name="breathing"),
]
