from decimal import Decimal, InvalidOperation
from pathlib import Path
import json

from django.contrib import messages
from django.db import connection, transaction, DatabaseError
from django.shortcuts import render, redirect
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import permission_required

from .models import Item, Store, MenuCategory, Recipe
from .MenuInterface import MenuInterface
from .decorators import staff_required
from .InquiryHandler import InquiryHandler
from .InquiryForms import InquiryForm


# Home page
def home(request):
    return render(request, "home.html")


# Recipe details page
def _recipes_from_json():
    """Fallback used only if the RecipeDetails table is missing."""
    json_path = Path(__file__).resolve().parent / "Recipes.json"

    with open(json_path, encoding="utf-8") as json_file:
        data = json.load(json_file)

    recipes = []
    for item in data["recipe"]:
        if not item.get("id"):
            continue
        item["nutrition"] = item.get("nutrition facts", "")
        recipes.append(item)
    return recipes


def _recipes_from_db():
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT r.recipeID, r.recipeName, d.category, d.servings, d.price,
                   d.source, d.ingredients, d.instructions, d.nutrition
            FROM Recipe r
            JOIN RecipeDetails d ON d.recipeID = r.recipeID
            ORDER BY r.recipeID
            """
        )
        rows = cursor.fetchall()

    recipes = []
    for (recipe_id, name, category, servings, price,
         source, ingredients, instructions, nutrition) in rows:
        try:
            ingredient_list = json.loads(ingredients or "[]")
        except ValueError:
            ingredient_list = []
        recipes.append({
            "id": recipe_id,
            "name": name,
            "category": category,
            "servings": servings,
            "price": price,
            "source": source,
            "ingredients": ingredient_list,
            "instructions": instructions or "",
            "nutrition": nutrition or "",
        })
    return recipes


@staff_required
def recipe_detail(request):

    # Handle Edit Recipe submissions
    if request.method == "POST" and request.POST.get("action") == "edit":
        recipe_id = request.POST.get("recipeID", "").strip()
        name = request.POST.get("recipeName", "").strip()
        instructions = request.POST.get("instructions", "").strip()
        nutrition = request.POST.get("nutrition", "").strip()

        try:
            servings = int(request.POST.get("servings", "").strip())
            price = Decimal(request.POST.get("price", "").strip())

            if not recipe_id or len(recipe_id) > 8:
                raise ValueError("Select a valid recipe.")
            if not name or len(name) > 64:
                raise ValueError("Recipe name is required (64 characters max).")
            if servings < 1:
                raise ValueError("Servings must be at least 1.")
            if price < 0 or price >= 10000:
                raise ValueError("Enter a valid price.")

            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE Recipe SET recipeName = %s WHERE recipeID = %s",
                        [name, recipe_id]
                    )
                    if cursor.rowcount != 1:
                        raise ValueError("Recipe not found.")

                    cursor.execute(
                        """
                        UPDATE RecipeDetails
                        SET servings = %s, price = %s,
                            instructions = %s, nutrition = %s
                        WHERE recipeID = %s
                        """,
                        [servings, price, instructions, nutrition, recipe_id]
                    )
                    if cursor.rowcount != 1:
                        raise ValueError("Recipe details not found.")

            messages.success(request, "Recipe updated.")
        except (ValueError, InvalidOperation) as error:
            messages.error(request, str(error) or "Enter valid recipe values.")
        except DatabaseError:
            messages.error(request, "Could not update the recipe.")

        return redirect("recipe")

    try:
        recipes = _recipes_from_db()
    except DatabaseError:
        recipes = _recipes_from_json()

    return render(request, "recipe.html", {"recipes": recipes})


# Inventory Management page
@staff_required
def inventory_list(request):

    if request.method == "POST":

        # Handle Delete Inventory submissions
        if request.POST.get("action") == "delete":
            item_id = request.POST.get("itemID", "").strip()
            store_id = request.POST.get("storeID", "").strip()

            try:
                with transaction.atomic():
                    with connection.cursor() as cursor:

                        cursor.execute(
                            """
                            SELECT COUNT(*)
                            FROM Inventory WITH (TABLOCKX, HOLDLOCK)
                            WHERE itemID = %s AND storeID = %s
                            """,
                            [item_id, store_id]
                        )

                        record_count = cursor.fetchone()[0]

                        if record_count != 1:
                            messages.error(
                                request,
                                "Delete canceled: expected exactly one matching inventory record."
                            )
                            return redirect("inventory_list")

                        cursor.execute(
                            """
                            DELETE FROM Inventory
                            WHERE itemID = %s AND storeID = %s
                            """,
                            [item_id, store_id]
                        )

                messages.success(
                    request,
                    "Inventory record deleted successfully."
                )

            except Exception:
                messages.error(
                    request,
                    "Unable to delete inventory. Please try again."
                )

            return redirect("inventory_list")

        item_id = request.POST.get("itemID", "").strip()
        store_id = request.POST.get("storeID", "").strip()
        quantity_text = request.POST.get("quantity", "").strip()

        # Validate selected item
        if not Item.objects.filter(itemID=item_id).exists():
            messages.error(
                request,
                "Please select a valid item."
            )
            return redirect("inventory_list")

        # Validate selected store
        if not Store.objects.filter(storeID=store_id).exists():
            messages.error(
                request,
                "Please select a valid store."
            )
            return redirect("inventory_list")

        # Validate quantity
        try:
            quantity = Decimal(quantity_text)

        except InvalidOperation:
            messages.error(
                request,
                "Please enter a valid quantity."
            )
            return redirect("inventory_list")

        if (
            not quantity.is_finite()
            or quantity < 0
            or quantity > Decimal("999999.99")
            or quantity.as_tuple().exponent < -2
        ):
            messages.error(
                request,
                "Quantity must be between 0 and 999999.99 "
                "with at most two decimal places."
            )
            return redirect("inventory_list")

        # Handle Update Inventory submissions
        if request.POST.get("action") == "update":
            try:
                with transaction.atomic():
                    with connection.cursor() as cursor:

                        cursor.execute(
                            """
                            SELECT COUNT(*)
                            FROM Inventory WITH (TABLOCKX, HOLDLOCK)
                            WHERE itemID = %s AND storeID = %s
                            """,
                            [item_id, store_id]
                        )

                        record_count = cursor.fetchone()[0]

                        if record_count != 1:
                            messages.error(
                                request,
                                "Inventory update canceled: expected exactly one matching record."
                            )
                            return redirect("inventory_list")

                        cursor.execute(
                            """
                            UPDATE Inventory
                            SET quantity = %s
                            WHERE itemID = %s AND storeID = %s
                            """,
                            [quantity, item_id, store_id]
                        )

                        updated_count = cursor.rowcount

                if updated_count == 1:
                    messages.success(
                        request,
                        "Inventory quantity updated successfully."
                    )

                elif updated_count == 0:
                    messages.error(
                        request,
                        "Inventory record not found."
                    )

                else:
                    messages.error(
                        request,
                        "Multiple inventory records were updated. "
                        "Please contact an administrator."
                    )

            except Exception:
                messages.error(
                    request,
                    "Unable to update inventory. Please try again."
                )

            return redirect("inventory_list")

        # Check for duplicates and insert inventory
        try:
            with transaction.atomic():
                with connection.cursor() as cursor:

                    # Prevent concurrent duplicate records
                    cursor.execute(
                        """
                        SELECT COUNT(*)
                        FROM Inventory WITH (TABLOCKX, HOLDLOCK)
                        WHERE itemID = %s AND storeID = %s
                        """,
                        [item_id, store_id]
                    )

                    existing_count = cursor.fetchone()[0]

                    if existing_count > 0:
                        messages.error(
                            request,
                            "This item already has an inventory "
                            "record at the selected store."
                        )
                        return redirect("inventory_list")

                    cursor.execute(
                        """
                        INSERT INTO Inventory
                            (itemID, storeID, quantity)
                        VALUES (%s, %s, %s)
                        """,
                        [item_id, store_id, quantity]
                    )

            messages.success(
                request,
                "Inventory added successfully."
            )

        except Exception:
            messages.error(
                request,
                "Unable to save inventory. Please try again."
            )

        return redirect("inventory_list")

    # Retrieve available items and stores
    items = Item.objects.all().order_by("itemName")
    stores = Store.objects.all().order_by("storeID")

    # Retrieve current inventory records
    with connection.cursor() as cursor:

        cursor.execute(
            """
            SELECT
                i.itemID,
                it.itemName,
                i.storeID,
                s.address,
                i.quantity
            FROM Inventory AS i
            INNER JOIN Item AS it
                ON i.itemID = it.itemID
            INNER JOIN Store AS s
                ON i.storeID = s.storeID
            ORDER BY s.storeID, it.itemName
            """
        )

        columns = [col[0] for col in cursor.description]

        inventory_records = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    context = {
        "items": items,
        "stores": stores,
        "inventory_records": inventory_records,
    }

    return render(request, "inventory.html", context)


# Menu Management page
def menu_list(request):
    menu = MenuInterface()

    if request.method == "POST":

        action = request.POST.get("action", "")
        menu_id = request.POST.get("menuID", "").strip()
        recipe_id = request.POST.get("recipeID", "").strip()
        category_id = request.POST.get("categoryID", "").strip()
        menu_name = request.POST.get("menuName", "").strip()
        price_text = request.POST.get("menuPrice", "").strip()
        serving_size = request.POST.get("servingSize", "").strip()
        allergy_info = request.POST.get("allergyInfo", "").strip()

        required_perm = {
            "add": "mainapp.add_menu",
            "update": "mainapp.change_menu",
            "remove": "mainapp.remove_menu",
            "view": "mainapp.view_menu"
        }.get(action)

        if not required_perm or not request.user.has_perm(required_perm):
            raise PermissionDenied

        menu_id = request.POST.get("menuID", "").strip()

        try:
            if action not in ("add", "update"):
                raise ValueError("Invalid menu action.")

            if not menu_id or len(menu_id) > 8:
                raise ValueError("Enter a valid menu ID.")

            if not recipe_id or len(recipe_id) > 8:
                raise ValueError("Select a valid recipe.")

            if not menu_name or len(menu_name) > 64:
                raise ValueError(
                    "Menu name must contain 1 to 64 characters."
                )

            if len(serving_size) > 64 or len(allergy_info) > 64:
                raise ValueError(
                    "Serving size and allergy information "
                    "cannot exceed 64 characters."
                )

            if not category_id.isdigit():
                raise ValueError("Select a valid category.")

            category_id = int(category_id)

            menu_price = None

            if price_text:
                menu_price = Decimal(price_text)

                if (
                    not menu_price.is_finite()
                    or menu_price < 0
                    or menu_price > Decimal("99999999.99")
                    or menu_price.as_tuple().exponent < -2
                ):
                    raise ValueError(
                        "Enter a valid non-negative price "
                        "with at most two decimal places."
                    )

            menu_data = {
                "menuID": menu_id,
                "recipeID": recipe_id,
                "categoryID": category_id,
                "menuName": menu_name,
                "menuPrice": menu_price,
                "servingSize": serving_size or None,
                "allergyInfo": allergy_info or None,
            }

            if action == "add":
                menu.add(**menu_data)

                messages.success(
                    request,
                    "Menu item added successfully."
                )

            elif action == "update":
                menu.change(**menu_data)

                messages.success(
                    request,
                    "Menu item updated successfully."
                )

        except InvalidOperation:
            messages.error(request, "Enter a valid price.")

        except ValueError as error:
            messages.error(request, str(error))

        except DatabaseError:
            messages.error(
                request,
                "Unable to save the menu item. Please try again."
            )

        return redirect("menu_list")

    context = {
        "menu_records": menu.display(),
        "categories": MenuCategory.objects.all().order_by("category"),
        "recipes": Recipe.objects.exclude(
            recipeName__isnull=True
        ).exclude(recipeName="").order_by("recipeName"),
    }

    return render(request, "menu.html", context)


# Store Information page
def StoreInfo(request):
    stores = Store.objects.all()

    return render(
        request,
        "StoreInfo.html",
        {"stores": stores}
    )


# Customer Inquiry page
def customer_inquiry(request):

    form = InquiryForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():

        data = form.cleaned_data
        handler = InquiryHandler()

        try:
            handler.addInquiry(
                storeID=data["store"].storeID,
                firstName=data["firstName"],
                lastName=data["lastName"],
                phoneNumber=data["phoneNumber"],
                email=data["email"],
                description=data["description"],
                inquiryDate=data["inquiryDate"],
                inquiryTime=data["inquiryTime"]
            )

            messages.success(
                request,
                "Your inquiry was submitted successfully."
            )

            return redirect("customer_inquiry")

        except DatabaseError:
            messages.error(
                request,
                "Unable to submit your inquiry. Please try again."
            )

    return render(request, "inquiry.html", {"form": form})


# Staff Inquiry Management page
@staff_required
def staff_inquiries(request):

    handler = InquiryHandler()

    if request.method == "POST":

        inquiryID = request.POST.get("inquiryID", "").strip()
        action = request.POST.get("action")

        if not inquiryID or len(inquiryID) > 8:
            messages.error(request, "Invalid inquiry ID.")
            return redirect("staff_inquiries")

        try:

            # Accept inquiry and create an event
            if action == "accept":

                if handler.acceptInquiry(inquiryID):
                    messages.success(
                        request,
                        "Inquiry accepted."
                    )

                else:
                    messages.error(
                        request,
                        "Inquiry not found."
                    )

            # Reject and remove inquiry
            elif action == "reject":

                if handler.rejectInquiry(inquiryID):
                    messages.success(
                        request,
                        "Inquiry rejected."
                    )

                else:
                    messages.error(
                        request,
                        "Inquiry not found."
                    )

            else:
                messages.error(request, "Invalid action.")

        except (DatabaseError, RuntimeError):
            messages.error(
                request,
                "Unable to process inquiry."
            )

        return redirect("staff_inquiries")

    return render(
        request,
        "staff_inquiries.html",
        {"inquiries": handler.manageInquiry()}
    )
