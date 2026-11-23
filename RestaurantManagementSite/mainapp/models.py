
from django.db import models


class MenuCategory(models.Model):
    id = models.IntegerField(primary_key=True)
    category = models.CharField(unique=True, max_length=20)

    class Meta:
        managed = False
        db_table = 'MenuCategory'

    def __str__(self):
        return self.category


class Item(models.Model):
    itemID = models.CharField( 
        db_column='itemID',
        primary_key=True, # overrides id
        max_length=8
    )
    itemName = models.CharField(
        db_column='itemName',
        max_length=64
    )
    allergyInfo = models.CharField(
        db_column='allergyInfo',
        max_length=64,
        blank=True,
        null=True
    )

    class Meta:
        managed = False
        db_table = 'Item'

    def __str__(self):
        return (f"ID:{self.itemID}, Name:{self.itemName}")


class Menu(models.Model):
    menuID = models.CharField(
        db_column='menuID',
        primary_key=True,
        max_length=8
    )
    category = models.ForeignKey(
        MenuCategory,
        models.DO_NOTHING,
        db_column='category'
    )
    servingSize = models.CharField(
        db_column='servingSize',
        max_length=64,
        blank=True,
        null=True
    )

    class Meta:
        managed = False
        db_table = 'Menu'

    def __str__(self):
        return self.menuID


class Recipe(models.Model):
    recipeID = models.CharField(
        db_column='recipeID',
        primary_key=True,
        max_length=8
    )
    recipeName = models.CharField(
        db_column='recipeName',
        max_length=64,
        blank=True,
        null=True
    )

    class Meta:
        managed = False
        db_table = 'Recipe'

    def __str__(self):
        return (f"ID:{self.recipeID}: Name: {self.recipeName}")


class Store(models.Model):
    storeID = models.CharField(
        db_column='storeID',
        primary_key=True,
        max_length=8
    )
    address = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )
    hours = models.CharField(
        max_length=64,
        blank=True,
        null=True
    )
    phone = models.IntegerField(
        blank=True,
        null=True
    )
    storeEmail = models.CharField(
        db_column='storeEmail',
        max_length=50,
        blank=True,
        null=True
    )

    class Meta:
        managed = False
        db_table = 'Store'

    def __str__(self):
        return self.address or self.storeID
