"""PRESENTATION LAYER: the 'BookingPage' boundary; it only calls BookingService."""
from datetime import date

from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import Role
from sports_campus.errors import BusinessError

from .services import BookingService


def _parse_date(text):
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError):
        return date.today()


@role_required(Role.PLAYER)
def slots(request):
    courts = BookingService.list_courts()
    try:
        court_id = int(request.GET.get("court") or (courts[0].pk if courts else 0))
    except ValueError:
        court_id = 0
    day = _parse_date(request.GET.get("date"))
    rows = BookingService.available_slots(court_id, day) if court_id else []
    return render(request, "booking/slots.html",
                  {"courts": courts, "court_id": court_id, "day": day, "rows": rows})


@role_required(Role.PLAYER)
@require_POST
def book(request, slot_id):
    try:
        booking = BookingService.book(request.user, slot_id)
    except BusinessError as error:
        messages.error(request, f"{error}. The available slots are refreshed below.")
        back = reverse("booking:slots") + f"?court={request.POST.get('court', '')}&date={request.POST.get('date', '')}"
        return redirect(back)
    messages.success(request, f"Booking confirmed. Reference {booking.reference}, "
                              f"price {booking.total_price_tnd:.3f} TND.")
    return redirect("booking:my_bookings")


@role_required(Role.PLAYER)
def my_bookings(request):
    return render(request, "booking/my_bookings.html", {"bookings": BookingService.my_bookings(request.user)})


@role_required(Role.PLAYER)
@require_POST
def cancel(request, reference):
    try:
        BookingService.cancel(request.user, reference)
        messages.success(request, "Booking cancelled. The slot is free again.")
    except BusinessError as error:
        messages.error(request, str(error))
    return redirect("booking:my_bookings")
