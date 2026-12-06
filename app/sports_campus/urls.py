from django.urls import include, path

urlpatterns = [
    path("", include("accounts.urls")),
    path("booking/", include("booking.urls")),
    path("matchmaking/", include("matchmaking.urls")),
    path("orders/", include("fnb_ordering.urls")),
    path("administration/", include("administration.urls")),
    path("notifications/", include("notification.urls")),
]
