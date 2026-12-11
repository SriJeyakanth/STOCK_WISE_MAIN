from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import func
from app import db
from app.models import Category, Supplier, Product, StockMovement, Sale, SaleItem, PurchaseOrder, PurchaseOrderItem
from datetime import datetime, timedelta
from flask import jsonify
main = Blueprint("main", __name__)

@main.route("/")
def dashboard():
    products = Product.query.order_by(Product.name).all()
    low_stock = [p for p in products if p.quantity <= p.reorder_level]
    stock_value = sum((Decimal(p.quantity) * Decimal(p.unit_price) for p in products), Decimal("0"))
    recent = StockMovement.query.order_by(StockMovement.created_at.desc()).limit(8).all()
    return render_template("dashboard.html", products=products, low_stock=low_stock,
                           stock_value=stock_value, recent=recent)

@main.route("/products")
def products():
    page = request.args.get('page', 1, type=int)
    per_page = 10  # Change this to 20 if you want more per page
    
    pagination = Product.query.order_by(Product.name).paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template("products.html", 
                           products=pagination.items, 
                           pagination=pagination,
                           categories=Category.query.order_by(Category.name).all(),
                           suppliers=Supplier.query.order_by(Supplier.name).all())

@main.route("/products/add", methods=["POST"])
def add_product():
    sku = request.form.get("sku", "").strip().upper()
    name = request.form.get("name", "").strip()
    try:
        price = Decimal(request.form.get("unit_price", "0"))
        qty = int(request.form.get("quantity", "0"))
        reorder = int(request.form.get("reorder_level", "5"))
        category_id = int(request.form.get("category_id") or 0) or None
        supplier_id = int(request.form.get("supplier_id") or 0) or None
        if not sku or not name or price < 0 or qty < 0 or reorder < 0:
            raise ValueError
        if Product.query.filter_by(sku=sku).first():
            flash("That SKU already exists.", "danger")
            return redirect(url_for("main.products"))
        p = Product(sku=sku, name=name, unit_price=price, quantity=qty,
                     reorder_level=reorder, category_id=category_id, supplier_id=supplier_id)
        db.session.add(p)
        db.session.flush()
        if qty:
            db.session.add(StockMovement(product_id=p.id, movement_type="OPENING",
                                         quantity_change=qty, note="Opening stock"))
        db.session.commit()
        flash("Product added successfully.", "success")
    except (ValueError, InvalidOperation):
        db.session.rollback()
        flash("Enter valid product details. Quantity and price cannot be negative.", "danger")
    return redirect(url_for("main.products"))

@main.route("/categories/add", methods=["POST"])
def add_category():
    name = request.form.get("name", "").strip()
    if name:
        if Category.query.filter(func.lower(Category.name) == name.lower()).first():
            flash("Category already exists.", "warning")
        else:
            db.session.add(Category(name=name))
            db.session.commit()
            flash("Category added.", "success")
    return redirect(url_for("main.products"))

@main.route("/suppliers/add", methods=["POST"])
def add_supplier():
    name = request.form.get("name", "").strip()
    if name:
        db.session.add(Supplier(name=name, email=request.form.get("email","").strip(),
                                phone=request.form.get("phone","").strip()))
        db.session.commit()
        flash("Supplier added.", "success")
    return redirect(url_for("main.products"))

@main.route("/sales", methods=["GET", "POST"])
def sales():
    if request.method == "POST":
        try:
            product_id = int(request.form["product_id"])
            qty = int(request.form["quantity"])
            if qty <= 0:
                raise ValueError
            # Lock row on databases that support SELECT FOR UPDATE (e.g. PostgreSQL).
            product = Product.query.filter_by(id=product_id).with_for_update().first()
            if not product:
                raise ValueError
            if product.quantity < qty:
                flash("Insufficient stock. Sale was not recorded.", "danger")
                return redirect(url_for("main.sales"))
            sale = Sale(total_amount=Decimal(product.unit_price) * qty)
            db.session.add(sale)
            product.quantity -= qty
            db.session.flush()
            db.session.add(SaleItem(sale_id=sale.id, product_id=product.id,
                                    quantity=qty, unit_price=product.unit_price))
            db.session.add(StockMovement(product_id=product.id, movement_type="SALE",
                                          quantity_change=-qty, note=f"Sale #{sale.id}"))
            db.session.commit()
            flash(f"Sale #{sale.id} recorded.", "success")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Please select a product and enter a valid positive quantity.", "danger")
        return redirect(url_for("main.sales"))
    return render_template("sales.html", products=Product.query.order_by(Product.name).all(),
                           sales=Sale.query.order_by(Sale.created_at.desc()).limit(20).all())

@main.route("/purchase-orders", methods=["GET", "POST"])
def purchase_orders():
    if request.method == "POST":
        try:
            supplier_id = int(request.form["supplier_id"])
            product_id = int(request.form["product_id"])
            qty = int(request.form["quantity"])
            if qty <= 0 or not Supplier.query.get(supplier_id) or not Product.query.get(product_id):
                raise ValueError
            order = PurchaseOrder(supplier_id=supplier_id)
            db.session.add(order)
            db.session.flush()
            db.session.add(PurchaseOrderItem(order_id=order.id, product_id=product_id,
                                             quantity_ordered=qty))
            db.session.commit()
            flash("Purchase order created. Stock has NOT been increased yet.", "success")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Enter valid purchase order details.", "danger")
        return redirect(url_for("main.purchase_orders"))
    orders = PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc()).all()
    return render_template("purchase_orders.html", orders=orders,
                           suppliers=Supplier.query.all(), products=Product.query.all())

@main.route("/purchase-orders/<int:order_id>/receive", methods=["POST"])
def receive_order(order_id):
    try:
        qty = int(request.form["quantity"])
        item = PurchaseOrderItem.query.filter_by(order_id=order_id).first()
        if not item or qty <= 0 or item.quantity_received + qty > item.quantity_ordered:
            raise ValueError
        product = Product.query.filter_by(id=item.product_id).with_for_update().first()
        product.quantity += qty
        item.quantity_received += qty
        item.order.status = "RECEIVED" if item.quantity_received == item.quantity_ordered else "PARTIALLY_RECEIVED"
        db.session.add(StockMovement(product_id=product.id, movement_type="RECEIPT",
                                     quantity_change=qty, note=f"PO #{order_id} receipt"))
        db.session.commit()
        flash("Goods receipt recorded and stock updated.", "success")
    except (ValueError, KeyError, AttributeError):
        db.session.rollback()
        flash("Invalid receipt quantity. Check the remaining ordered quantity.", "danger")
    return redirect(url_for("main.purchase_orders"))

@main.route("/reports")
def reports():
    products = Product.query.order_by(Product.name).all()
    return render_template("reports.html", products=products)

@main.route("/api/analytics")
def api_analytics():
    """Aggregated metrics for the dashboard charts. All values come from the DB."""
    products = Product.query.all()
    now = datetime.utcnow()
    start = (now - timedelta(days=13)).replace(hour=0, minute=0, second=0, microsecond=0)

    # Stock value + counts
    stock_value = sum((Decimal(p.quantity) * Decimal(p.unit_price) for p in products), Decimal("0"))
    low_stock = [p for p in products if p.quantity <= p.reorder_level]

    # Category breakdown (stock value per category)
    cat_map = {}
    for p in products:
        key = p.category.name if p.category else "Uncategorised"
        cat_map[key] = cat_map.get(key, Decimal("0")) + Decimal(p.quantity) * Decimal(p.unit_price)
    category_labels = list(cat_map.keys())
    category_values = [float(v) for v in cat_map.values()]

    # 14-day movement trend: units in vs units out
    movements = StockMovement.query.filter(StockMovement.created_at >= start).all()
    day_keys = [(start + timedelta(days=i)).strftime("%d %b") for i in range(14)]
    inbound = {k: 0 for k in day_keys}
    outbound = {k: 0 for k in day_keys}
    for m in movements:
        key = m.created_at.strftime("%d %b")
        if key in inbound:
            if m.quantity_change >= 0:
                inbound[key] += m.quantity_change
            else:
                outbound[key] += abs(m.quantity_change)

    # Sales total for the last 14 days
    sales_total = Decimal("0")
    for s in Sale.query.filter(Sale.created_at >= start).all():
        sales_total += Decimal(s.total_amount)

    # Top products by stock value
    top = sorted(products, key=lambda p: Decimal(p.quantity) * Decimal(p.unit_price), reverse=True)[:5]
    top_labels = [p.name for p in top]
    top_values = [float(Decimal(p.quantity) * Decimal(p.unit_price)) for p in top]

    # Movement mix (for donut)
    type_counts = {}
    for m in StockMovement.query.all():
        type_counts[m.movement_type] = type_counts.get(m.movement_type, 0) + 1

    return jsonify({
        "kpis": {
            "products": len(products),
            "low_stock": len(low_stock),
            "stock_value": float(stock_value),
            "sales_total": float(sales_total),
            "movements": StockMovement.query.count(),
            "open_orders": PurchaseOrder.query.filter(PurchaseOrder.status.in_(["OPEN", "PARTIALLY_RECEIVED"])).count(),
        },
        "trend": {"labels": day_keys, "inbound": list(inbound.values()), "outbound": list(outbound.values())},
        "category": {"labels": category_labels, "values": category_values},
        "top": {"labels": top_labels, "values": top_values},
        "mix": {"labels": list(type_counts.keys()), "values": list(type_counts.values())},
    })  

