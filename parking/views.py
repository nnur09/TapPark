from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import PeriodForm
from .models import Booking, ParkingSpot


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    target = request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(target, {request.get_host()}, require_https=request.is_secure()):
        target = ""
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect(target or "home")
    return render(request, "parking/register.html", {"form": form})


def conflicts(start, end):
    # Соседние интервалы, например 10–11 и 11–12, допустимы.
    return Booking.objects.filter(start_time__lt=end, end_time__gt=start)


def home(request):
    now = timezone.now()
    current = Booking.objects.filter(start_time__lte=now, end_time__gt=now)
    free = ParkingSpot.objects.filter(is_occupied=False).exclude(
        pk__in=current.values("parking_spot_id")
    )
    return render(request, "parking/home.html", {
        "free": free.count(), "total": ParkingSpot.objects.count(),
    })


def plan(request):
    start = (timezone.localtime() + timedelta(minutes=15)).replace(second=0, microsecond=0)
    end = start + timedelta(hours=1)
    form = PeriodForm(request.GET or None, initial={"start": start, "end": end})
    if form.is_bound:
        if not form.is_valid():
            return render(request, "parking/plan.html", {"form": form})
        start, end = form.cleaned_data["start"], form.cleaned_data["end"]

    reserved = set(conflicts(start, end).values_list("parking_spot_id", flat=True))
    spots = list(ParkingSpot.objects.order_by("number"))
    counts = {"free": 0, "busy": 0, "reserved": 0}
    for spot in spots:
        if spot.is_occupied:
            spot.status = "busy"
        elif spot.pk in reserved:
            spot.status = "reserved"
        else:
            spot.status = "free"
        counts[spot.status] += 1
    return render(request, "parking/plan.html", {
        "form": form, "spots": spots, "counts": counts,
        "start": start, "end": end,
    })


@login_required
def book(request, pk):
    spot = get_object_or_404(ParkingSpot, pk=pk)
    if request.method == "POST":
        form = PeriodForm(request.POST)
        if form.is_valid():
            start, end = form.cleaned_data["start"], form.cleaned_data["end"]
            # SQLite начинает транзакцию IMMEDIATE до повторной проверки.
            with transaction.atomic():
                spot.refresh_from_db()
                if spot.is_occupied:
                    form.add_error(None, "Место занято машиной. Выберите другое.")
                elif conflicts(start, end).filter(parking_spot=spot).exists():
                    form.add_error(None, "На это время уже есть бронь. Измените время.")
                else:
                    Booking.objects.create(user=request.user, parking_spot=spot,
                                           start_time=start, end_time=end)
                    messages.success(request, "Бронь подтверждена.")
                    return redirect("mine")
    else:
        form = PeriodForm(request.GET or None)
    return render(request, "parking/book.html", {"form": form, "spot": spot})


@login_required
def mine(request):
    bookings = request.user.booking_set.select_related("parking_spot").order_by("-start_time")
    return render(request, "parking/mine.html", {"bookings": bookings, "now": timezone.now()})


@login_required
@require_POST
def cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk, user=request.user)
    if booking.end_time > timezone.now():
        booking.delete()
        messages.success(request, "Бронь отменена.")
    return redirect("mine")
