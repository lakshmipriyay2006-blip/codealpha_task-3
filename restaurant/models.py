from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models, transaction


class InventoryItem(models.Model):
    name = models.CharField(max_length=120, unique=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    unit = models.CharField(max_length=30, default='units')
    low_stock_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('5.00'))

    def __str__(self):
        return f"{self.name} ({self.quantity} {self.unit})"

    @property
    def is_low_stock(self):
        return self.quantity <= self.low_stock_threshold


class MenuItem(models.Model):
    CATEGORY_CHOICES = [
        ('STARTER', 'Starter'),
        ('MAIN', 'Main Course'),
        ('DESSERT', 'Dessert'),
        ('BEVERAGE', 'Beverage'),
    ]

    name = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='MAIN')
    price = models.DecimalField(max_digits=8, decimal_places=2)
    is_available = models.BooleanField(default=True)
    inventory_item = models.ForeignKey(
        InventoryItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='menu_items',
    )
    units_used_per_order = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('1.00'))

    def __str__(self):
        return f"{self.name} ({self.price})"


class DiningTable(models.Model):
    table_number = models.PositiveIntegerField(unique=True)
    seats = models.PositiveIntegerField()
    is_available = models.BooleanField(default=True)

    def __str__(self):
        state = "Available" if self.is_available else "Reserved"
        return f"Table {self.table_number} ({self.seats} seats - {state})"


class Reservation(models.Model):
    table = models.ForeignKey(DiningTable, on_delete=models.CASCADE, related_name='reservations')
    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=20)
    guests = models.PositiveIntegerField()
    reserved_for = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.guests > self.table.seats:
            raise ValidationError(f"Table {self.table.table_number} only holds {self.table.seats} guests.")
        if not self.table.is_available and not self.pk:
            raise ValidationError(f"Table {self.table.table_number} is currently unavailable.")

    def save(self, *args, **kwargs):
        self.full_clean()
        with transaction.atomic():
            is_new = self.pk is None
            super().save(*args, **kwargs)
            if is_new:
                self.table.is_available = False
                self.table.save(update_fields=['is_available'])

    def __str__(self):
        return f"{self.customer_name} - Table {self.table.table_number}"


class Order(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PREPARING', 'Preparing'),
        ('SERVED', 'Served'),
        ('PAID', 'Paid'),
        ('CANCELLED', 'Cancelled'),
    ]

    table = models.ForeignKey(
        DiningTable,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
    )
    customer_name = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} ({self.status})"

    @property
    def total_amount(self):
        return sum((item.subtotal for item in self.items.all()), Decimal('0.00'))


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)

    @property
    def subtotal(self):
        return self.menu_item.price * self.quantity

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.pk is None:
                inv = self.menu_item.inventory_item
                needed = self.menu_item.units_used_per_order * self.quantity
                if inv is not None:
                    if inv.quantity < needed:
                        raise ValidationError(
                            f"Insufficient stock for {inv.name} ({inv.quantity} {inv.unit} left, {needed} needed)."
                        )
                    inv.quantity -= needed
                    inv.save(update_fields=['quantity'])
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"