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

    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)

            target = request.GET.get("next", "")
            if url_has_allowed_host_and_scheme(
                target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(target)
            return redirect("home")
    else:
        form = UserCreationForm()

    return render(request, "parking/register.html", {"form": form})


def conflicts(start, end):
    return Booking.objects.filter(start_time__lt=end, end_time__gt=start)


def home(request):
    now = timezone.now()
    active = Booking.objects.filter(start_time__lte=now, end_time__gt=now)
    reserved_ids = active.values_list("parking_spot_id", flat=True)
    empty_spots = ParkingSpot.objects.filter(is_occupied=False)
    free = empty_spots.exclude(id__in=reserved_ids).count()

    return render(request, "parking/home.html", {
        "free": free,
        "total": ParkingSpot.objects.count(),
    })


def plan(request):
    if request.GET:
        form = PeriodForm(request.GET)
        if not form.is_valid():
            return render(request, "parking/plan.html", {"form": form})

        start = form.cleaned_data["start"]
        end = form.cleaned_data["end"]
    else:
        now = timezone.localtime().replace(second=0, microsecond=0)
        start = now + timedelta(minutes=15)
        end = start + timedelta(hours=1)
        form = PeriodForm(initial={"start": start, "end": end})

    bookings = conflicts(start, end)
    reserved_ids = set(bookings.values_list("parking_spot_id", flat=True))
    spots = ParkingSpot.objects.order_by("number")
    counts = {"free": 0, "busy": 0, "reserved": 0}

    for spot in spots:
        if spot.is_occupied:
            spot.status = "busy"
        elif spot.id in reserved_ids:
            spot.status = "reserved"
        else:
            spot.status = "free"
        counts[spot.status] += 1

    return render(request, "parking/plan.html", {
        "form": form,
        "spots": spots,
        "counts": counts,
        "start": start,
        "end": end,
    })


@transaction.atomic
def create_booking(user, spot_id, form):
    spot = get_object_or_404(ParkingSpot, pk=spot_id)
    start = form.cleaned_data["start"]
    end = form.cleaned_data["end"]

    if spot.is_occupied:
        form.add_error(None, "Место занято машиной. Выберите другое.")
        return False

    if conflicts(start, end).filter(parking_spot=spot).exists():
        form.add_error(None, "На это время уже есть бронь. Измените время.")
        return False

    Booking.objects.create(
        user=user,
        parking_spot=spot,
        start_time=start,
        end_time=end,
    )
    return True


@login_required
def book(request, pk):
    if request.method == "POST":
        form = PeriodForm(request.POST)
        if form.is_valid() and create_booking(request.user, pk, form):
            messages.success(request, "Бронь подтверждена.")
            return redirect("mine")
    else:
        form = PeriodForm(request.GET or None)

    spot = get_object_or_404(ParkingSpot, pk=pk)
    return render(request, "parking/book.html", {"form": form, "spot": spot})


@login_required
def mine(request):
    bookings = Booking.objects.filter(user=request.user)
    bookings = bookings.select_related("parking_spot").order_by("-start_time")

    return render(request, "parking/mine.html", {
        "bookings": bookings,
        "now": timezone.now(),
    })


@login_required
@require_POST
def cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk, user=request.user)
    if booking.end_time > timezone.now():
        booking.delete()
        messages.success(request, "Бронь отменена.")
    return redirect("mine")
