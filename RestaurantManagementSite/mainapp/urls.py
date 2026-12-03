from django.urls import path
from . import views
from . import AccountViews
from .MenuRemove import remove_menu_view

urlpatterns = [
    # Existing restaurant pages
    path("", views.home, name="home"),
    path("recipes/", views.recipe_detail, name="recipe"),
    path("inventory/", views.inventory_list, name="inventory_list"),
    path("menu/", views.menu_list, name="menu_list"),
    path("menu/remove/<str:menu_id>/", remove_menu_view, name="menu_remove"),
    path("StoreInfo/", views.StoreInfo, name="StoreInfo"),

    # Authentication
    path("login/", AccountViews.login_view, name="login"),
    path("logout/", AccountViews.logout_view, name="logout"),
    path("register/", AccountViews.register_view, name="register"),

    # Account dashboards
    path("account/", AccountViews.account_redirect, name="account"),
    path("account/customer/", AccountViews.customer_dashboard, name="customer_dashboard"),
    path("account/admin/", AccountViews.admin_dashboard, name="admin_dashboard"),

    # Customer inquiries
    path("inquiry/", views.customer_inquiry, name="customer_inquiry"),
    path("inquiries/manage/", views.staff_inquiries, name="staff_inquiries"),
]