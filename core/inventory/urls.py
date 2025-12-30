from django.urls import path
from .views import low_stock_alerts

urlpatterns = [
    path(
        'companies/<int:company_id>/alerts/low-stock/',
        low_stock_alerts
    ),
]
