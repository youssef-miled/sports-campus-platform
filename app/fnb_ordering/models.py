"""PERSISTENCE + DOMAIN: MenuItem, Order (the Subject of the Observer pattern), OrderItem."""
import uuid

from django.db import models

from sports_campus.enums import FoodCategory, OrderStatus
from sports_campus.errors import BusinessError

from .observers import OrderObserver


class MenuItem(models.Model):
    name = models.CharField(max_length=80)
    price_tnd = models.FloatField()
    stock = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    category = models.CharField(max_length=10, choices=FoodCategory.choices)

    @staticmethod
    def get_available_items():
        return list(MenuItem.objects.filter(is_available=True, stock__gt=0).order_by("category", "name"))

    def __str__(self):
        return self.name


NEXT_STATUS = {
    OrderStatus.PLACED: OrderStatus.IN_PREPARATION,
    OrderStatus.IN_PREPARATION: OrderStatus.READY,
    OrderStatus.READY: OrderStatus.PICKED_UP,
}


class Order(models.Model):
    observers: list[OrderObserver] = []                 # Order 1 --- 0..* OrderObserver

    order_number = models.CharField(max_length=10, unique=True, blank=True)
    status = models.CharField(max_length=15, choices=OrderStatus.choices, default=OrderStatus.PLACED)
    pickup_time = models.DateTimeField()
    player = models.ForeignKey("accounts.Player", on_delete=models.CASCADE, related_name="orders")
    created_at = models.DateTimeField(auto_now_add=True)

    # ----- Observer pattern: the Subject -----
    @classmethod
    def attach(cls, observer: OrderObserver) -> None:
        if not any(type(o) is type(observer) for o in cls.observers):
            cls.observers.append(observer)

    @classmethod
    def detach(cls, observer: OrderObserver) -> None:
        cls.observers = [o for o in cls.observers if o is not observer]

    def notify(self) -> None:
        for observer in list(Order.observers):
            observer.update(self)

    # ----- domain behaviour -----
    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = "ORD-" + uuid.uuid4().hex[:6].upper()
        super().save(*args, **kwargs)

    def add_item(self, item: "OrderItem") -> None:
        item.order = self
        item.save()

    def compute_total(self) -> float:
        return round(sum(i.subtotal() for i in self.items.all()), 3)

    @property
    def total_tnd(self) -> float:                        # derived attribute /totalTnd
        return self.compute_total()

    def get_status(self) -> str:
        return self.status

    def advance_status(self) -> str:
        if self.status not in NEXT_STATUS:
            raise BusinessError("This order is already picked up")
        self.status = NEXT_STATUS[self.status]
        self.save(update_fields=["status"])
        self.notify()                                    # tell every observer
        return self.status

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")      # composition
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField()
    unit_price_tnd = models.FloatField()       # price at order time: later menu changes do not alter old orders

    def subtotal(self) -> float:
        return round(self.unit_price_tnd * self.quantity, 3)
