from django.contrib import admin
from .models import DiningTable, InventoryItem, MenuItem, Order, OrderItem, Reservation


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'quantity', 'unit', 'low_stock_threshold', 'is_low_stock')
    search_fields = ('name',)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_available', 'inventory_item', 'units_used_per_order')
    list_filter = ('category', 'is_available')
    search_fields = ('name',)


@admin.register(DiningTable)
class DiningTableAdmin(admin.ModelAdmin):
    list_display = ('table_number', 'seats', 'is_available')
    list_filter = ('is_available',)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'customer_phone', 'table', 'guests', 'reserved_for')
    list_filter = ('reserved_for',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'table', 'customer_name', 'status', 'total_amount', 'created_at')
    list_filter = ('status', 'created_at')
    inlines = [OrderItemInline]