from django.apps import AppConfig


class NotificationConfig(AppConfig):
    name = "notification"

    def ready(self):
        # Observer pattern: plug the NotificationService into Order at start-up.
        from fnb_ordering.models import Order
        from .services import NotificationService
        Order.attach(NotificationService())
