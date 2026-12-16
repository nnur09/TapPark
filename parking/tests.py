from django.apps import apps
from django.test import SimpleTestCase


class ParkingConfigTests(SimpleTestCase):
    def test_parking_is_installed(self):
        self.assertTrue(apps.is_installed("parking"))
