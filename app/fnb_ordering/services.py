"""BUSINESS LAYER: the IOrdering interface of the component diagram."""
from datetime import datetime, timedelta

from django.db import transaction

from accounts.models import Role
from accounts.services import AuthenticationService
from sports_campus.errors import BusinessError

from .models import MenuItem, Order, OrderItem

MIN_PREPARATION = timedelta(minutes=10)


class OrderService:
    @staticmethod
    def get_menu() -> list[MenuItem]:
        return MenuItem.get_available_items()

    @staticmethod
    @transaction.atomic
    def place_order(user, quantities: dict[int, int], pickup_time: datetime) -> Order:
        """Sequence diagram 'Place a pre-order'."""
        player = AuthenticationService.get_player(user)
        wanted = {item_id: qty for item_id, qty in quantities.items() if qty > 0}
        if not wanted:
            raise BusinessError("Choose at least one item")
        if pickup_time < datetime.now() + MIN_PREPARATION:
            raise BusinessError("Pickup time must be at least 10 minutes from now")
        order = Order.objects.create(player=player, pickup_time=pickup_time)          # status = PLACED
        for item_id, qty in wanted.items():
            item = MenuItem.objects.select_for_update().filter(pk=item_id, is_available=True).first()
            if item is None:
                raise BusinessError("An item of your cart is no longer available")
            if item.stock < qty:
                raise BusinessError(f"Only {item.stock} left of {item.name}")
            item.stock -= qty
            item.save(update_fields=["stock"])
            order.add_item(OrderItem(menu_item=item, quantity=qty, unit_price_tnd=item.price_tnd))
        order.notify()                                                                   # PLACED event
        return order

    @staticmethod
    def my_orders(user) -> list[Order]:
        player = AuthenticationService.get_player(user)
        return list(player.orders.prefetch_related("items__menu_item").order_by("-created_at"))

    @staticmethod
    def staff_queue(user) -> list[Order]:
        OrderService._require_staff(user)
        return list(Order.objects.exclude(status="PICKED_UP").select_related("player")
                    .prefetch_related("items__menu_item").order_by("pickup_time"))

    @staticmethod
    def advance(user, order_id: int) -> Order:
        OrderService._require_staff(user)
        order = Order.objects.filter(pk=order_id).first()
        if order is None:
            raise BusinessError("Order not found")
        order.advance_status()
        return order

    @staticmethod
    def orders_between(start, end) -> list[Order]:
        """Used by administration for revenue analytics."""
        return list(Order.objects.filter(created_at__date__range=(start, end)).prefetch_related("items"))

    @staticmethod
    def _require_staff(user) -> None:
        if user.role != Role.FB_STAFF:
            raise BusinessError("Only F&B staff can manage orders")
