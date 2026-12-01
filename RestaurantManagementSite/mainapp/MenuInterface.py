from django.db import connection, transaction
from .models import Menu, MenuCategory, Recipe
from .MenuRemove import remove_menu


class MenuInterface:

    def display(self):
        """Return all menu entries as a list of dictionaries."""

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    m.menuID,
                    md.recipeID,
                    md.menuName,
                    mc.category,
                    md.menuPrice,
                    m.servingSize,
                    md.allergyInfo
                FROM Menu AS m
                INNER JOIN MenuCategory AS mc
                    ON m.category = mc.id
                LEFT JOIN MenuDescription AS md
                    ON m.menuID = md.menuID
                ORDER BY m.menuID
            """)

            columns = [col[0] for col in cursor.description]

            return [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

    def remove(self, menuID):
        """Remove a menu entry without deleting its recipe."""

        return remove_menu(menuID)

    def add(self, menuID, recipeID, categoryID,
            menuName, menuPrice=None,
            servingSize=None, allergyInfo=None):
        """Add a new menu entry and its description."""

        if Menu.objects.filter(menuID=menuID).exists():
            raise ValueError("Menu ID already exists.")

        if not MenuCategory.objects.filter(id=categoryID).exists():
            raise ValueError("Invalid menu category.")

        if not Recipe.objects.filter(recipeID=recipeID).exists():
            raise ValueError("Recipe does not exist.")

        with transaction.atomic():

            Menu.objects.create(
                menuID=menuID,
                category_id=categoryID,
                servingSize=servingSize
            )

            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO MenuDescription (
                        menuID,
                        recipeID,
                        menuName,
                        menuPrice,
                        allergyInfo
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """, [
                    menuID,
                    recipeID,
                    menuName,
                    menuPrice,
                    allergyInfo
                ])

        return True

    def change(self, menuID, recipeID, categoryID,
               menuName, menuPrice=None,
               servingSize=None, allergyInfo=None):
        """Update an existing menu entry."""

        if not MenuCategory.objects.filter(id=categoryID).exists():
            raise ValueError("Invalid menu category.")

        if not Recipe.objects.filter(recipeID=recipeID).exists():
            raise ValueError("Recipe does not exist.")

        with transaction.atomic():

            updated = Menu.objects.filter(menuID=menuID).update(
                category_id=categoryID,
                servingSize=servingSize
            )

            if updated == 0:
                raise ValueError("Menu ID does not exist.")

            with connection.cursor() as cursor:

                cursor.execute("""
                    SELECT COUNT(*)
                    FROM MenuDescription WITH (UPDLOCK, HOLDLOCK)
                    WHERE menuID = %s
                """, [menuID])

                count = cursor.fetchone()[0]

                if count > 1:
                    raise ValueError(
                        "Multiple descriptions found for this menu."
                    )

                if count == 1:
                    cursor.execute("""
                        UPDATE MenuDescription
                        SET recipeID = %s,
                            menuName = %s,
                            menuPrice = %s,
                            allergyInfo = %s
                        WHERE menuID = %s
                    """, [
                        recipeID,
                        menuName,
                        menuPrice,
                        allergyInfo,
                        menuID
                    ])

                else:
                    cursor.execute("""
                        INSERT INTO MenuDescription (
                            menuID,
                            recipeID,
                            menuName,
                            menuPrice,
                            allergyInfo
                        )
                        VALUES (%s, %s, %s, %s, %s)
                    """, [
                        menuID,
                        recipeID,
                        menuName,
                        menuPrice,
                        allergyInfo
                    ])

        return True