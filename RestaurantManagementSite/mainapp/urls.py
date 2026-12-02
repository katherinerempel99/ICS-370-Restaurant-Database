from django.urls import path
from . import views
from .MenuRemove import remove_menu_view

urlpatterns = [
    path("", views.home, name="home"),
    path("recipes/", views.recipe_detail, name="recipe"),
    path("inventory/", views.inventory_list, name="inventory_list"),
    path("menu/", views.menu_list, name="menu_list"),
    path(
        "menu/remove/<str:menu_id>/",
        remove_menu_view,
        name="menu_remove"
    ),
    path("StoreInfo/", views.StoreInfo, name="StoreInfo"),
]
