
from unittest import TestCase

from django.contrib.auth.models import User, AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory

from .views import inventory_list, recipe_detail
from .AccountViews import admin_dashboard, logout_view


class AuthenticationTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        self.customer = User(
            username="test_customer",
            is_staff=False
        )

    def test_guest_cannot_access_inventory(self):
        request = self.factory.get("/inventory/")
        request.user = AnonymousUser()

        response = inventory_list(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/login/")

    def test_guest_cannot_modify_inventory(self):
        request = self.factory.post("/inventory/")
        request.user = AnonymousUser()

        response = inventory_list(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/login/")

    def test_customer_cannot_access_inventory(self):
        request = self.factory.get("/inventory/")
        request.user = self.customer

        with self.assertRaises(PermissionDenied):
            inventory_list(request)

    def test_customer_cannot_modify_inventory(self):
        request = self.factory.post("/inventory/")
        request.user = self.customer

        with self.assertRaises(PermissionDenied):
            inventory_list(request)

    def test_guest_cannot_access_recipes(self):
        request = self.factory.get("/recipes/")
        request.user = AnonymousUser()

        response = recipe_detail(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/login/")

    def test_customer_cannot_access_recipes(self):
        request = self.factory.get("/recipes/")
        request.user = self.customer

        with self.assertRaises(PermissionDenied):
            recipe_detail(request)

    def test_customer_cannot_access_admin_dashboard(self):
        request = self.factory.get("/account/admin/")
        request.user = self.customer

        with self.assertRaises(PermissionDenied):
            admin_dashboard(request)

    def test_logout_requires_post(self):
        request = self.factory.get("/logout/")
        request.user = self.customer

        response = logout_view(request)

        self.assertEqual(response.status_code, 405)
