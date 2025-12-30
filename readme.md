# Low Stock Alerts API

Backend service to generate low-stock alerts based on
inventory levels, sales activity, and supplier data.

# Tech Stack
- Python
- Flask
- SQLAlchemy
- PostgreSQL

# Features
- Company-wise low stock alerts
- Warehouse-level inventory tracking
- Product-type based thresholds
- Recent sales activity filtering
- Supplier information for reordering

# Endpoint

# GET /api/companies/{company_id}/alerts/low-stock

# Sample Response
```json
{
  "alerts": [
    {
      "product_id": 123,
      "product_name": "Widget A",
      "sku": "WID-001",
      "warehouse_id": 456,
      "warehouse_name": "Main Warehouse",
      "current_stock": 5,
      "threshold": 20,
      "days_until_stockout": 12,
      "supplier": {
        "id": 789,
        "name": "Supplier Corp",
        "contact_email": "orders@supplier.com"
      }
    }
  ],
  "total_alerts": 1
}






// How to Run


// bash
// pip install -r requirements.txt
// python run.py





// python manage.py runserver
// paste this to the url 
// http://127.0.0.1:8000/api/companies/1/alerts/low-stock/


// username - ankit
// userid - ankit@gmail.com
// pass- ankit









// all the changes i am pasting her at one place - for the better readme file




'''

First Solving


@app.route('/api/products', methods=['POST'])
def create_product():
    data = request.json
    
    # Create new product
    product = Product(
        name=data['name'],
        sku=data['sku'],
        price=data['price'],
        warehouse_id=data['warehouse_id']
    )
    
    db.session.add(product)
    db.session.commit()
    
    # Update inventory count
    inventory = Inventory(
        product_id=product.id,
        warehouse_id=data['warehouse_id'],
        quantity=data['initial_quantity']
    )
    
    db.session.add(inventory)
    db.session.commit()
    
    return {"message": "Product created", "product_id": product.id}
Here are the main issues and risks in this handler:
1) No validation of input (request.json)
•	If the body isn’t JSON, request.json may be None.
•	Missing keys like "initial_quantity" or "sku" will raise KeyError.
•	Types aren’t validated (e.g., price or quantity could be strings or negatives).
2) Two separate commits → inconsistent / partial state risk
•	You commit the Product, then separately commit the Inventory.
•	If the second commit fails, you’ll have a product with no inventory row and no rollback.
•	These operations should be atomic (single transaction).
3) No error handling or rollback
•	DB errors (duplicate SKU, FK violation, etc.) will crash the request and leave the session dirty.
4) Business-logic & integrity concerns
•	Trusts client-supplied warehouse_id without verifying it exists.
•	Doesn’t check for duplicate SKU or uniqueness constraints.
•	Allows negative or unrealistic quantities/prices.
5) API / response quality issues
•	Always returns 200 instead of 201 Created.
•	Does not return the created resource or a Location header.
6) Minor SQLAlchemy concerns
•	You don’t need to commit before using product.id; a flush is enough.
•	Creating related rows is cleaner inside one transaction.




Here is the modified version  of code

________________________________________
A safer version (single transaction + validation)
@app.route('/api/products', methods=['POST'])
def create_product():
    data = request.get_json(silent=True) or {}

    # Basic validation
    required = ["name", "sku", "price", "warehouse_id", "initial_quantity"]
    missing = [k for k in required if k not in data]
    if missing:
        return {"error": f"Missing fields: {', '.join(missing)}"}, 400

    try:
        price = float(data["price"])
        qty = int(data["initial_quantity"])
        if price < 0 or qty < 0:
            return {"error": "price and initial_quantity must be non-negative"}, 400
    except (TypeError, ValueError):
        return {"error": "price must be a number and initial_quantity an integer"}, 400

    try:
        # Optional: ensure warehouse exists, ensure SKU not duplicate, etc.

        product = Product(
            name=data["name"],
            sku=data["sku"],
            price=price,
            warehouse_id=data["warehouse_id"],
        )

        inventory = Inventory(
            product=product,          # uses relationship if defined
            warehouse_id=data["warehouse_id"],
            quantity=qty,
        )

        db.session.add_all([product, inventory])
        db.session.commit()

        return {
            "message": "Product created",
            "product_id": product.id
        }, 201

    except Exception as exc:
        db.session.rollback()
        # Log exc in real code
        return {"error": "Failed to create product"}, 500








Second Solving

Given Requirements:
•	Companies can have multiple warehouses
•	Products can be stored in multiple warehouses with different quantities
•	Track when inventory levels change
•	Suppliers provide products to companies
•	Some products might be "bundles" containing other products
Your Tasks:
1.	Design Schema: Create tables with columns, data types, and relationships
2.	Identify Gaps: List questions you'd ask the product team about missing requirements
3.	Explain Decisions: Justify your design choices (indexes, constraints, etc.)
Format: Use any notation (SQL DDL, ERD, text description, etc.)





I’ll assume a PostgreSQL-style database and normalize where appropriate while keeping reporting practical.


1) Companies & Warehouses
CREATE TABLE companies (
    id              BIGSERIAL PRIMARY KEY,
    name            TEXT NOT NULL,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE warehouses (
    id              BIGSERIAL PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    name            TEXT NOT NULL,
    location        TEXT,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE (company_id, name)   -- avoid duplicate warehouse names per company
);
________________________________________
2) Products & Product Types (supports bundles)
CREATE TABLE products (
    id              BIGSERIAL PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    sku             TEXT NOT NULL,
    name            TEXT NOT NULL,
    product_type    TEXT NOT NULL CHECK (product_type IN ('standard','bundle')),
    created_at      TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE (company_id, sku)
);
Bundle Composition (many-to-many product → component mapping)
CREATE TABLE product_components (
    bundle_product_id   BIGINT NOT NULL REFERENCES products(id),
    component_product_id BIGINT NOT NULL REFERENCES products(id),
    quantity            NUMERIC(10,2) NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (bundle_product_id, component_product_id),
    CHECK (bundle_product_id <> component_product_id)
);
Bundles don’t store inventory directly — they derive availability from component stock (design choice explained below).
________________________________________
3) Inventory by Warehouse (current state)
CREATE TABLE inventory (
    product_id      BIGINT NOT NULL REFERENCES products(id),
    warehouse_id    BIGINT NOT NULL REFERENCES warehouses(id),
    quantity        NUMERIC(12,2) NOT NULL DEFAULT 0,
    PRIMARY KEY (product_id, warehouse_id)
);
________________________________________
4) Inventory Change History (audit trail)
CREATE TABLE inventory_transactions (
    id              BIGSERIAL PRIMARY KEY,
    product_id      BIGINT NOT NULL REFERENCES products(id),
    warehouse_id    BIGINT NOT NULL REFERENCES warehouses(id),
    change_qty      NUMERIC(12,2) NOT NULL,
    reason_code     TEXT NOT NULL,  -- e.g., 'purchase', 'sale', 'adjustment', 'transfer'
    reference_type  TEXT,           -- optional linkage (order, receipt, etc.)
    reference_id    BIGINT,
    occurred_at     TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_inv_txn_product_time
    ON inventory_transactions(product_id, occurred_at DESC);
Design Decisions & Rationale
Atomicity & auditability
•	inventory stores the latest quantity for fast reads
•	inventory_transactions stores immutable history
•	business logic updates both inside a transaction
Bundles modeled as composition
•	avoids duplicating stock values for bundles
•	allows derived availability = min(component_qty / component_required)
Uniqueness constraints
•	(company_id, sku) prevents collisions across companies
•	(product_id, warehouse_id) ensures one inventory row per location
Indexes
•	time-ordered index on transaction history → fast reporting
•	foreign keys ensure referential integrity
Scalability considerations
•	numeric quantities allow fractional units (weight, liquids)
•	history table can be partitioned by month if it grows large
________________________________________
❓ Gaps / Questions for the Product Team
These are requirements that are ambiguous or missing:
Products & Bundles
•	Can bundles contain bundles? (nested composition?)
•	Can bundle definitions change after creation? What happens to history?
•	Do bundles have their own SKU and price, or are they virtual?
Inventory Behavior
•	Are negative quantities allowed? (oversell / backorders)
•	Do we track stock reservations / allocated stock separately from on-hand?
•	Do we need to support warehouse-to-warehouse transfers as a first-class concept?
Suppliers
•	Are suppliers global or per-company?
•	Can a product have multiple preferred suppliers and pricing tiers?
•	Do we need to track purchase costs, lead times, or contracts?
History Tracking
•	Should we store who performed the change (user id / system)?
•	Do we need soft-delete support for products & warehouses?
•	Should inventory events reference source documents (orders, receipts)?
Multi-company boundaries
•	Can products be shared between companies, or fully isolated?
•	Should warehouses ever serve multiple companies?
Operational constraints
•	Expected transaction volume? Need partitioning from day one?
•	Reporting requirements (aging stock, audit, turnover)?










Third issue – 

Implement an endpoint that returns low-stock alerts for a company.
Business Rules (discovered through previous questions):
•	Low stock threshold varies by product type
•	Only alert for products with recent sales activity
•	Must handle multiple warehouses per company
•	Include supplier information for reordering
Endpoint Specification:
GET /api/companies/{company_id}/alerts/low-stock

Expected Response Format:
{
  "alerts": [
    {
      "product_id": 123,
      "product_name": "Widget A",
      "sku": "WID-001",
      "warehouse_id": 456,
      "warehouse_name": "Main Warehouse",
      "current_stock": 5,
      "threshold": 20,
      "days_until_stockout": 12,
      "supplier": {
        "id": 789,
        "name": "Supplier Corp",
        "contact_email": "orders@supplier.com"
      }
    }
  ],
  "total_alerts": 1
}

Your Tasks:
1.	Write Implementation: Use any language/framework (Python/Flask, Node.js/Express, etc.)
2.	Handle Edge Cases: Consider what could go wrong
3.	Explain Approach: Add comments explaining your logic
Hints: You'll need to make assumptions about the database schema and business logic. Document these assumptions.














Fixes – 

Implementation — GET /api/companies/{company_id}/alerts/low-stock
Assumptions (based on earlier schema):
•	inventory stores on-hand quantity per product+warehouse
•	inventory_transactions includes sales events
•	products.product_type determines the threshold via a lookup table or rule
•	supplier_products links products to suppliers (choose primary/preferred one)
•	Recent activity means “sales in last N days” (configurable)
from flask import Blueprint, jsonify, request
from sqlalchemy import func, and_, desc
from datetime import datetime, timedelta

alerts_bp = Blueprint("alerts", __name__)

# Example thresholds by product type
LOW_STOCK_THRESHOLDS = {
    "standard": 20,
    "bundle": 10,          # could also be derived differently
    "consumable": 50
}

RECENT_SALES_DAYS = 30   # business-rule: “recent activity window”


@alerts_bp.route("/api/companies/<int:company_id>/alerts/low-stock", methods=["GET"])
def low_stock_alerts(company_id):
    """
    Returns low-stock alerts per warehouse for a company.

    Business Rules:
    - threshold varies by product_type
    - only include products with recent sales activity
    - support multiple warehouses per company
    - include supplier details for re-ordering
    """

    now = datetime.utcnow()
    recent_cutoff = now - timedelta(days=RECENT_SALES_DAYS)

    # --- Step 1: Identify products with recent sales activity ---
    recent_sales = (
        db.session.query(
            InventoryTransaction.product_id,
            InventoryTransaction.warehouse_id,
            func.sum(
                func.case(
                    (InventoryTransaction.change_qty < 0,
                     InventoryTransaction.change_qty),
                    else_=0
                )
            ).label("recent_sold_qty")
        )
        .filter(
            InventoryTransaction.occurred_at >= recent_cutoff,
            InventoryTransaction.company_id == company_id,
            InventoryTransaction.reason_code == "sale"
        )
        .group_by(
            InventoryTransaction.product_id,
            InventoryTransaction.warehouse_id
        )
        .subquery()
    )

    # --- Step 2: Join inventory + product + warehouse + supplier ---
    query = (
        db.session.query(
            Product.id.label("product_id"),
            Product.name.label("product_name"),
            Product.sku,
            Product.product_type,
            Warehouse.id.label("warehouse_id"),
            Warehouse.name.label("warehouse_name"),
            Inventory.quantity.label("current_stock"),
            Supplier.id.label("supplier_id"),
            Supplier.name.label("supplier_name"),
            Supplier.contact_email
        )
        .join(Inventory, Inventory.product_id == Product.id)
        .join(Warehouse, Warehouse.id == Inventory.warehouse_id)
        .outerjoin(SupplierProduct, SupplierProduct.product_id == Product.id)
        .outerjoin(Supplier, Supplier.id == SupplierProduct.supplier_id)
        .join(recent_sales,
              and_(
                  recent_sales.c.product_id == Product.id,
                  recent_sales.c.warehouse_id == Warehouse.id
              ))
        .filter(Product.company_id == company_id)
    )

    alerts = []

    for row in query.all():
        # --- Step 3: Determine threshold dynamically by product type ---
        threshold = LOW_STOCK_THRESHOLDS.get(row.product_type, 20)

        if row.current_stock >= threshold:
            continue  # not low stock → skip

        # --- Step 4: Estimate days until stockout ---
        # Use recent average sales rate (simple heuristic)
        avg_daily_sales = abs(recent_sales.c.recent_sold_qty or 0) / RECENT_SALES_DAYS
        days_until_stockout = None
        if avg_daily_sales > 0:
            days_until_stockout = round(row.current_stock / avg_daily_sales, 1)

        alerts.append({
            "product_id": row.product_id,
            "product_name": row.product_name,
            "sku": row.sku,
            "warehouse_id": row.warehouse_id,
            "warehouse_name": row.warehouse_name,
            "current_stock": float(row.current_stock),
            "threshold": threshold,
            "days_until_stockout": days_until_stockout,
            "supplier": {
                "id": row.supplier_id,
                "name": row.supplier_name,
                "contact_email": row.contact_email
            } if row.supplier_id else None
        })

    return jsonify({
        "alerts": alerts,
        "total_alerts": len(alerts)
    })


________________________________________
 Approach & Logic Explanation
•	Filter first by recent sales using the history table → avoids noisy alerts
•	Evaluate stock per warehouse, not globally
•	Thresholds come from product type (could be moved to DB later)
•	Supplier join is optional in case none is configured
•	Derived field days_until_stockout = stock ÷ recent daily sales rate
•	Designed to run inside one DB query + in-memory filtering




'''