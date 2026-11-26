from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from .models import DiningTable, InventoryItem, MenuItem, Order, OrderItem, Reservation


class InventoryItemSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = InventoryItem
        fields = ['id', 'name', 'quantity', 'unit', 'low_stock_threshold', 'is_low_stock']


class MenuItemSerializer(serializers.ModelSerializer):
    inventory_name = serializers.CharField(source='inventory_item.name', read_only=True)

    class Meta:
        model = MenuItem
        fields = [
            'id',
            'name',
            'category',
            'price',
            'is_available',
            'inventory_item',
            'inventory_name',
            'units_used_per_order',
        ]


class DiningTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiningTable
        fields = ['id', 'table_number', 'seats', 'is_available']


class ReservationSerializer(serializers.ModelSerializer):
    table_number = serializers.IntegerField(source='table.table_number', read_only=True)

    class Meta:
        model = Reservation
        fields = [
            'id',
            'table',
            'table_number',
            'customer_name',
            'customer_phone',
            'guests',
            'reserved_for',
            'created_at',
        ]
        read_only_fields = ['created_at']


class OrderItemInputSerializer(serializers.Serializer):
    menu_item = serializers.PrimaryKeyRelatedField(queryset=MenuItem.objects.all())
    quantity = serializers.IntegerField(min_value=1, default=1)


class OrderItemSerializer(serializers.ModelSerializer):
    menu_item_name = serializers.CharField(source='menu_item.name', read_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'menu_item', 'menu_item_name', 'quantity', 'subtotal']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    order_items = OrderItemInputSerializer(many=True, write_only=True, required=False)
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id',
            'table',
            'customer_name',
            'status',
            'created_at',
            'items',
            'order_items',
            'total_amount',
        ]
        read_only_fields = ['created_at']

    def create(self, validated_data):
        order_items_data = validated_data.pop('order_items', [])
        with transaction.atomic():
            order = Order.objects.create(**validated_data)
            for item_data in order_items_data:
                OrderItem.objects.create(
                    order=order,
                    menu_item=item_data['menu_item'],
                    quantity=item_data.get('quantity', 1),
                )
        return order