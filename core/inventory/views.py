# from django.shortcuts import render

# # Create your views here.




from django.http import JsonResponse
from datetime import timedelta
from django.utils.timezone import now
from .models import *


def low_stock_alerts(request, company_id):
    recent_days = 30
    cutoff = now() - timedelta(days=recent_days)

    alerts = []

    inventories = Inventory.objects.filter(
        warehouse__company_id=company_id
    ).select_related('product', 'warehouse')

    for inv in inventories:
        threshold = 20
        if inv.quantity >= threshold:
            continue

        recent_sales = InventoryTransaction.objects.filter(
            product=inv.product,
            warehouse=inv.warehouse,
            reason='sale',
            created_at__gte=cutoff
        )

        if not recent_sales.exists():
            continue

        alerts.append({
            "product_id": inv.product.id,
            "product_name": inv.product.name,
            "sku": inv.product.sku,
            "warehouse_id": inv.warehouse.id,
            "warehouse_name": inv.warehouse.name,
            "current_stock": inv.quantity,
            "threshold": threshold,
            "days_until_stockout": None,
            "supplier": None
        })

    return JsonResponse({
        "alerts": alerts,
        "total_alerts": len(alerts)
    })
