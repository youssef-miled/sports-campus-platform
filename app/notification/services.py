"""BUSINESS LAYER: the INotification component. It is the ConcreteObserver of the Observer pattern."""
from fnb_ordering.observers import OrderObserver

from .models import Notification

MESSAGES = {
    "PLACED": "Order {n} received. Pickup planned at {t:%H:%M}.",
    "IN_PREPARATION": "Order {n} is being prepared.",
    "READY": "Order {n} is ready, come and pick it up!",
    "PICKED_UP": "Order {n} was picked up. Enjoy!",
}


class NotificationService(OrderObserver):
    def update(self, order) -> None:
        text = MESSAGES[order.status].format(n=order.order_number, t=order.pickup_time)
        Notification.objects.create(user_id=order.player_id, message=text)

    @staticmethod
    def list_for(user) -> list[Notification]:
        return list(Notification.objects.filter(user=user))

    @staticmethod
    def unread_count(user) -> int:
        return Notification.objects.filter(user=user, is_read=False).count()

    @staticmethod
    def mark_all_read(user) -> None:
        Notification.objects.filter(user=user, is_read=False).update(is_read=True)
