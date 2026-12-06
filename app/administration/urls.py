from django.urls import path

from . import views

app_name = "administration"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("maintenance/", views.maintenance, name="maintenance"),
    path("maintenance/<int:log_id>/status/", views.update_status, name="update_status"),
]
