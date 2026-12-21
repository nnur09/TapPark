from datetime import timedelta

from django.apps import apps
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Booking, ParkingSpot


class ParkingTests(TestCase):
    def setUp(self):
        self.spot = ParkingSpot.objects.create(number="A-01")
        self.user = User.objects.create_user("driver")
        self.client.force_login(self.user)
        self.url = reverse("book", args=[self.spot.pk])
        self.start = timezone.localtime().replace(second=0, microsecond=0) + timedelta(days=1)
        self.end = self.start + timedelta(hours=1)

    def period(self, start, end):
        return {"start": start.strftime("%Y-%m-%dT%H:%M"), "end": end.strftime("%Y-%m-%dT%H:%M")}

    def test_parking_is_installed(self):
        self.assertTrue(apps.is_installed("parking"))

    def test_registration_login_logout(self):
        self.client.logout()
        password = "Demo-test-4872!"
        response = self.client.post(reverse("register"), {
            "username": "testdriver", "password1": password, "password2": password,
        }, follow=True)
        self.assertContains(response, "Выйти")
        self.client.post(reverse("logout"))
        self.assertRedirects(self.client.get(self.url), reverse("login") + "?next=" + self.url)
        response = self.client.post(reverse("login"), {
            "username": "testdriver", "password": password,
        }, follow=True)
        self.assertContains(response, "Мои брони")

    def test_complete_booking_and_cancel(self):
        data = self.period(self.start, self.end)
        page = self.client.get(reverse("plan"), data)
        self.assertContains(page, self.url + "?start=" + data["start"])
        self.assertContains(self.client.get(self.url, data), "Подтвердить бронь")
        response = self.client.post(self.url, data, follow=True)
        self.assertContains(response, "A-01")
        self.assertContains(self.client.get(reverse("plan"), data), "Забронировано · 1")
        cancel = reverse("cancel", args=[Booking.objects.get().pk])
        self.assertEqual(self.client.get(cancel).status_code, 405)
        self.client.post(cancel)
        self.assertFalse(Booking.objects.exists())

    def test_another_user_cannot_see_or_cancel(self):
        self.client.post(self.url, self.period(self.start, self.end))
        self.client.force_login(User.objects.create_user("other"))
        self.assertNotContains(self.client.get(reverse("mine")), "A-01")
        cancel = reverse("cancel", args=[Booking.objects.get().pk])
        self.assertEqual(self.client.post(cancel).status_code, 404)
        self.assertEqual(Booking.objects.count(), 1)

    def test_conflict_and_adjacent_booking(self):
        self.client.post(self.url, self.period(self.start, self.end))
        self.client.force_login(User.objects.create_user("other"))
        hour = timedelta(hours=1)
        for start, end in [(self.start, self.end), (self.start-hour, self.end+hour),
                           (self.start+hour/2, self.end+hour)]:
            response = self.client.post(self.url, self.period(start, end))
            self.assertContains(response, "уже есть бронь")
        self.client.post(self.url, self.period(self.end, self.end + hour))
        self.assertEqual(Booking.objects.count(), 2)

    def test_past_reversed_and_busy(self):
        self.client.post(self.url, self.period(self.end, self.start))
        self.client.post(self.url, self.period(self.start - timedelta(days=2), self.end))
        self.spot.is_occupied = True
        self.spot.save()
        self.client.post(self.url, self.period(self.start, self.end))
        self.assertFalse(Booking.objects.exists())

    def test_current_and_future_status(self):
        self.client.post(self.url, self.period(self.start, self.end))
        self.assertContains(self.client.get("/"), "Свободно сейчас · 1 из 1")
        Booking.objects.update(start_time=timezone.now()-timedelta(minutes=1))
        self.assertContains(self.client.get("/"), "Свободно сейчас · 0 из 1")
