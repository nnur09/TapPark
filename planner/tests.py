from django.apps import apps
from django.test import SimpleTestCase


class PlannerConfigTests(SimpleTestCase):
    def test_planner_is_installed(self):
        self.assertTrue(apps.is_installed("planner"))
