from django.urls import path

from . import views

app_name = "matchmaking"
urlpatterns = [
    path("", views.lobbies, name="lobbies"),
    path("open/", views.open_lobby, name="open"),
    path("<int:lobby_id>/join/", views.join, name="join"),
    path("<int:lobby_id>/leave/", views.leave, name="leave"),
]
