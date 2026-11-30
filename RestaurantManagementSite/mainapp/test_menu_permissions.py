
from decimal import Decimal
from unittest import TestCase
from unittest.mock import MagicMock, patch

from django.core.exceptions import PermissionDenied
from django.test import RequestFactory

from .views import menu_list


class MenuPermissionTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        self.guest = MagicMock()
        self.guest.is_authenticated = False
        self.guest.is_staff = False

        self.non_staff = MagicMock()
        self.non_staff.is_authenticated = True
        self.non_staff.is_staff = False

        self.staff = MagicMock()
        self.staff.is_authenticated = True
        self.staff.is_staff = True

        self.menu_data = {
            "menuID": "MTEST01",
            "recipeID": "R101",
            "categoryID": "3",
            "menuName": "Test Menu Item",
            "menuPrice": "10.99",
            "servingSize": "2",
            "allergyInfo": "Test Only",
        }

    def make_request(self, action, user):
        request = self.factory.post(
            "/menu/",
            {**self.menu_data, "action": action}
        )
        request.user = user
        return request

    @patch("mainapp.views.MenuInterface")
    def test_guest_cannot_add(self, mock_menu):
        request = self.make_request("add", self.guest)

        with self.assertRaises(PermissionDenied):
            menu_list(request)

        mock_menu.return_value.add.assert_not_called()

    @patch("mainapp.views.MenuInterface")
    def test_guest_cannot_update(self, mock_menu):
        request = self.make_request("update", self.guest)

        with self.assertRaises(PermissionDenied):
            menu_list(request)

        mock_menu.return_value.change.assert_not_called()

    @patch("mainapp.views.MenuInterface")
    def test_non_staff_cannot_add(self, mock_menu):
        request = self.make_request("add", self.non_staff)

        with self.assertRaises(PermissionDenied):
            menu_list(request)

        mock_menu.return_value.add.assert_not_called()

    @patch("mainapp.views.MenuInterface")
    def test_non_staff_cannot_update(self, mock_menu):
        request = self.make_request("update", self.non_staff)

        with self.assertRaises(PermissionDenied):
            menu_list(request)

        mock_menu.return_value.change.assert_not_called()

    @patch("mainapp.views.messages.success")
    @patch("mainapp.views.MenuInterface")
    def test_staff_can_add(self, mock_menu, mock_success):
        request = self.make_request("add", self.staff)

        response = menu_list(request)

        self.assertEqual(response.status_code, 302)

        mock_menu.return_value.add.assert_called_once_with(
            menuID="MTEST01",
            recipeID="R101",
            categoryID=3,
            menuName="Test Menu Item",
            menuPrice=Decimal("10.99"),
            servingSize="2",
            allergyInfo="Test Only",
        )

        mock_success.assert_called_once()

    @patch("mainapp.views.messages.success")
    @patch("mainapp.views.MenuInterface")
    def test_staff_can_update(self, mock_menu, mock_success):
        request = self.make_request("update", self.staff)

        response = menu_list(request)

        self.assertEqual(response.status_code, 302)

        mock_menu.return_value.change.assert_called_once_with(
            menuID="MTEST01",
            recipeID="R101",
            categoryID=3,
            menuName="Test Menu Item",
            menuPrice=Decimal("10.99"),
            servingSize="2",
            allergyInfo="Test Only",
        )

        mock_success.assert_called_once()
