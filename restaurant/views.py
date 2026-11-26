from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import render
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from .models import DiningTable, InventoryItem, MenuItem, Order, Reservation
from .serializers import (
    DiningTableSerializer,
    InventoryItemSerializer,
    MenuItemSerializer,
    OrderSerializer,
    ReservationSerializer,
)


class InventoryItemViewSet(viewsets.ModelViewSet):
    queryset = InventoryItem.objects.all().order_by('name')
    serializer_class = InventoryItemSerializer


class MenuItemViewSet(viewsets.ModelViewSet):
    queryset = MenuItem.objects.select_related('inventory_item').all().order_by('category', 'name')
    serializer_class = MenuItemSerializer


class DiningTableViewSet(viewsets.ModelViewSet):
    queryset = DiningTable.objects.all().order_by('table_number')
    serializer_class = DiningTableSerializer


class ReservationViewSet(viewsets.ModelViewSet):
    queryset = Reservation.objects.select_related('table').all().order_by('-reserved_for')
    serializer_class = ReservationSerializer

    def perform_create(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.messages)


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.prefetch_related('items__menu_item').select_related('table').all().order_by('-created_at')
    serializer_class = OrderSerializer

    def perform_create(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.messages)


@api_view(['GET'])
def available_tables(request):
    guests = request.query_params.get('guests')
    qs = DiningTable.objects.filter(is_available=True).order_by('table_number')
    if guests:
        try:
            qs = qs.filter(seats__gte=int(guests))
        except ValueError:
            return Response({'error': 'guests must be a valid integer'}, status=status.HTTP_400_BAD_REQUEST)
    serializer = DiningTableSerializer(qs, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def restaurant_report(request):
    today = timezone.localdate()
    todays_orders = Order.objects.filter(created_at__date=today).exclude(status='CANCELLED').prefetch_related('items__menu_item')
    daily_sales = sum((order.total_amount for order in todays_orders), Decimal('0.00'))
    low_stock_items = InventoryItem.objects.all()
    alerts = [
        InventoryItemSerializer(item).data
        for item in low_stock_items
        if item.is_low_stock
    ]
    return Response({
        'date': str(today),
        'total_orders_today': todays_orders.count(),
        'daily_sales': str(daily_sales),
        'low_stock_alerts': alerts,
    })


def dashboard(request):
    return render(request, 'dashboard.html')