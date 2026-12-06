from django.urls import path

from . import views

app_name = "fnb"
urlpatterns = [
    path("menu/", views.menu, name="menu"),
    path("mine/", views.my_orders, name="my_orders"),
    path("staff/", views.staff_orders, name="staff_orders"),
    path("<int:order_id>/advance/", views.advance, name="advance"),
]
