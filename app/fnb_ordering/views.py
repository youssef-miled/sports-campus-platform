from datetime import datetime

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import Role
from sports_campus.errors import BusinessError

from .services import OrderService


@role_required(Role.PLAYER)
def menu(request):
    items = OrderService.get_menu()
    if request.method == "POST":
        try:
            quantities = {item.pk: int(request.POST.get(f"qty_{item.pk}") or 0) for item in items}
            pickup = datetime.fromisoformat(request.POST.get("pickup_time", ""))
            order = OrderService.place_order(request.user, quantities, pickup)
        except ValueError:
            messages.error(request, "Enter valid quantities and a valid pickup time")
        except BusinessError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, f"Order {order.order_number} placed. Total {order.total_tnd:.3f} TND. "
                                      f"Status: {order.get_status()}.")
            return redirect("fnb:my_orders")
    return render(request, "fnb_ordering/menu.html", {"items": items})


@role_required(Role.PLAYER)
def my_orders(request):
    return render(request, "fnb_ordering/my_orders.html", {"orders": OrderService.my_orders(request.user)})


@role_required(Role.FB_STAFF)
def staff_orders(request):
    return render(request, "fnb_ordering/staff_orders.html", {"orders": OrderService.staff_queue(request.user)})


@role_required(Role.FB_STAFF)
@require_POST
def advance(request, order_id):
    try:
        order = OrderService.advance(request.user, order_id)
        messages.success(request, f"{order.order_number} is now {order.get_status()}.")
    except BusinessError as error:
        messages.error(request, str(error))
    return redirect("fnb:staff_orders")
