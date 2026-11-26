from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    DiningTableViewSet,
    InventoryItemViewSet,
    MenuItemViewSet,
    OrderViewSet,
    ReservationViewSet,
    available_tables,
    restaurant_report,
)

router = DefaultRouter()
router.register(r'inventory', InventoryItemViewSet, basename='inventory')
router.register(r'menu', MenuItemViewSet, basename='menu')
router.register(r'tables', DiningTableViewSet, basename='tables')
router.register(r'reservations', ReservationViewSet, basename='reservations')
router.register(r'orders', OrderViewSet, basename='orders')

urlpatterns = [
    path('', include(router.urls)),
    path('tables/available/', available_tables, name='available-tables'),
    path('report/', restaurant_report, name='restaurant-report'),
]