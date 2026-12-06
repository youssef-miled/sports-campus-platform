from datetime import datetime, timedelta

from django.test import TestCase
from django.urls import reverse

from notification.models import Notification
from notification.services import NotificationService
from sports_campus.errors import BusinessError
from sports_campus.factories import make_player, make_staff

from .models import MenuItem, Order
from .observers import OrderObserver
from .services import OrderService


def soon(minutes=30):
    return datetime.now() + timedelta(minutes=minutes)


class OrderTests(TestCase):
    def setUp(self):
        self.player = make_player("a@mail.com")
        self.staff = make_staff()
        self.water = MenuItem.objects.create(name="Water", price_tnd=1.0, stock=10, category="DRINK")
        self.pasta = MenuItem.objects.create(name="Pasta", price_tnd=11.0, stock=2, category="MEAL")

    def test_place_order_total_and_stock(self):
        order = OrderService.place_order(self.player, {self.water.pk: 3, self.pasta.pk: 1}, soon())
        self.assertEqual(order.status, "PLACED")
        self.assertEqual(order.compute_total(), 14.0)
        self.water.refresh_from_db()
        self.assertEqual(self.water.stock, 7)

    def test_price_is_frozen_at_order_time(self):
        order = OrderService.place_order(self.player, {self.water.pk: 2}, soon())
        self.water.price_tnd = 5.0
        self.water.save()
        self.assertEqual(Order.objects.get(pk=order.pk).compute_total(), 2.0)

    def test_not_enough_stock_rolls_back(self):
        with self.assertRaises(BusinessError):
            OrderService.place_order(self.player, {self.water.pk: 1, self.pasta.pk: 5}, soon())
        self.assertEqual(Order.objects.count(), 0)
        self.water.refresh_from_db()
        self.assertEqual(self.water.stock, 10)

    def test_empty_cart_and_early_pickup_refused(self):
        with self.assertRaises(BusinessError):
            OrderService.place_order(self.player, {self.water.pk: 0}, soon())
        with self.assertRaises(BusinessError):
            OrderService.place_order(self.player, {self.water.pk: 1}, soon(2))

    def test_state_tracking_and_staff_only(self):
        order = OrderService.place_order(self.player, {self.water.pk: 1}, soon())
        with self.assertRaises(BusinessError):
            OrderService.advance(self.player, order.pk)
        states = [OrderService.advance(self.staff, order.pk).status for _ in range(3)]
        self.assertEqual(states, ["IN_PREPARATION", "READY", "PICKED_UP"])
        with self.assertRaises(BusinessError):
            OrderService.advance(self.staff, order.pk)

    def test_observer_notifies_the_player_at_each_step(self):
        order = OrderService.place_order(self.player, {self.water.pk: 1}, soon())
        OrderService.advance(self.staff, order.pk)
        OrderService.advance(self.staff, order.pk)
        texts = [n.message for n in Notification.objects.filter(user=self.player).order_by("id")]
        self.assertEqual(len(texts), 3)
        self.assertIn("received", texts[0])
        self.assertIn("prepared", texts[1])
        self.assertIn("ready", texts[2])
        self.assertEqual(NotificationService.unread_count(self.player), 3)

    def test_custom_observer_can_be_attached(self):
        class Spy(OrderObserver):
            seen = []

            def update(self, order):
                Spy.seen.append(order.status)

        spy = Spy()
        Order.attach(spy)
        try:
            OrderService.place_order(self.player, {self.water.pk: 1}, soon())
        finally:
            Order.detach(spy)
        self.assertEqual(Spy.seen, ["PLACED"])

    def test_pages(self):
        self.client.force_login(self.player)
        self.assertContains(self.client.get(reverse("fnb:menu")), "Water")
        self.client.post(reverse("fnb:menu"), {f"qty_{self.water.pk}": "2",
                                               "pickup_time": soon().strftime("%Y-%m-%dT%H:%M")})
        self.assertContains(self.client.get(reverse("fnb:my_orders")), "ORD-")
        self.assertContains(self.client.get(reverse("notification:list")), "received")
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse("fnb:staff_orders")), "Next step")
