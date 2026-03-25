from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Item, ItemCategory, StockMovement, Staff
from datetime import datetime
from sqlalchemy import func, or_

inventory_bp = Blueprint('inventory_bp', __name__)

# ---------- Helper Functions ----------
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

def get_current_staff_id():
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    staff = Staff.query.filter_by(user_id=user_id).first()
    return staff.id if staff else None

# ---------- Item Categories ----------
@inventory_bp.route('/inventory/categories', methods=['POST'])
@jwt_required()
def create_category():
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    if not data or 'name' not in data:
        return jsonify({"error": "Category name required"}), 400

    existing = ItemCategory.query.filter_by(name=data['name']).first()
    if existing:
        return jsonify({"error": "Category already exists"}), 409

    category = ItemCategory(
        name=data['name'],
        description=data.get('description')
    )
    db.session.add(category)
    db.session.commit()
    return jsonify({
        "message": "Category created",
        "category": {"id": category.id, "name": category.name}
    }), 201

@inventory_bp.route('/inventory/categories', methods=['GET'])
@jwt_required()
def get_categories():
    categories = ItemCategory.query.all()
    result = [{
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "item_count": c.items.count()
    } for c in categories]
    return jsonify(result), 200

@inventory_bp.route('/inventory/categories/<int:category_id>', methods=['PUT', 'DELETE'])
@jwt_required()
def modify_category(category_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    category = ItemCategory.query.get(category_id)
    if not category:
        return jsonify({"error": "Category not found"}), 404

    if request.method == 'DELETE':
        if category.items.count() > 0:
            return jsonify({"error": "Cannot delete category with items"}), 409
        db.session.delete(category)
        db.session.commit()
        return jsonify({"message": "Category deleted"}), 200

    # PUT: update
    data = request.get_json()
    if 'name' in data:
        category.name = data['name']
    if 'description' in data:
        category.description = data['description']
    db.session.commit()
    return jsonify({"message": "Category updated"}), 200

# ---------- Items ----------
@inventory_bp.route('/inventory/items', methods=['POST'])
@jwt_required()
def create_item():
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    required = ['name']
    for f in required:
        if f not in data:
            return jsonify({"error": f"Missing {f}"}), 400

    # Validate category if provided
    if data.get('category_id'):
        cat = ItemCategory.query.get(data['category_id'])
        if not cat:
            return jsonify({"error": "Category not found"}), 404

    item = Item(
        name=data['name'],
        description=data.get('description'),
        category_id=data.get('category_id'),
        unit=data.get('unit'),
        current_quantity=data.get('current_quantity', 0),
        reorder_level=data.get('reorder_level', 0),
        cost_price=data.get('cost_price'),
        selling_price=data.get('selling_price')
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({
        "message": "Item created",
        "item": {
            "id": item.id,
            "name": item.name,
            "category_id": item.category_id,
            "current_quantity": str(item.current_quantity),
            "reorder_level": str(item.reorder_level)
        }
    }), 201

@inventory_bp.route('/inventory/items', methods=['GET'])
@jwt_required()
def get_items():
    category_id = request.args.get('category_id', type=int)
    low_stock = request.args.get('low_stock', type=bool)
    search = request.args.get('search')

    query = Item.query
    if category_id:
        query = query.filter_by(category_id=category_id)
    if low_stock:
        query = query.filter(Item.current_quantity <= Item.reorder_level)
    if search:
        query = query.filter(Item.name.ilike(f'%{search}%'))

    items = query.all()
    result = []
    for i in items:
        cat_name = i.category.name if i.category else None
        result.append({
            "id": i.id,
            "name": i.name,
            "description": i.description,
            "category_id": i.category_id,
            "category_name": cat_name,
            "unit": i.unit,
            "current_quantity": str(i.current_quantity),
            "reorder_level": str(i.reorder_level),
            "cost_price": str(i.cost_price) if i.cost_price else None,
            "selling_price": str(i.selling_price) if i.selling_price else None,
            "created_at": i.created_at.isoformat() if i.created_at else None
        })
    return jsonify(result), 200

@inventory_bp.route('/inventory/items/<int:item_id>', methods=['GET'])
@jwt_required()
def get_item(item_id):
    item = Item.query.get(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404
    cat_name = item.category.name if item.category else None
    return jsonify({
        "id": item.id,
        "name": item.name,
        "description": item.description,
        "category_id": item.category_id,
        "category_name": cat_name,
        "unit": item.unit,
        "current_quantity": str(item.current_quantity),
        "reorder_level": str(item.reorder_level),
        "cost_price": str(item.cost_price) if item.cost_price else None,
        "selling_price": str(item.selling_price) if item.selling_price else None,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None
    }), 200

@inventory_bp.route('/inventory/items/<int:item_id>', methods=['PUT'])
@jwt_required()
def update_item(item_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized"}), 403

    item = Item.query.get(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404

    data = request.get_json()
    updatable = ['name', 'description', 'category_id', 'unit', 'reorder_level', 'cost_price', 'selling_price']
    for f in updatable:
        if f in data:
            setattr(item, f, data[f])

    db.session.commit()
    return jsonify({"message": "Item updated"}), 200

@inventory_bp.route('/inventory/items/<int:item_id>', methods=['DELETE'])
@jwt_required()
def delete_item(item_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    item = Item.query.get(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404

    if item.movements.count() > 0:
        return jsonify({"error": "Cannot delete item with movement history"}), 409

    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Item deleted"}), 200

# ---------- Stock Movements ----------
@inventory_bp.route('/inventory/movements', methods=['POST'])
@jwt_required()
def create_movement():
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    required = ['item_id', 'quantity', 'movement_type']
    for f in required:
        if f not in data:
            return jsonify({"error": f"Missing {f}"}), 400

    item = Item.query.get(data['item_id'])
    if not item:
        return jsonify({"error": "Item not found"}), 404

    quantity = data['quantity']
    movement_type = data['movement_type']

    # Determine sign: positive adds stock, negative removes
    if movement_type in ['purchase', 'return']:
        # positive addition
        new_qty = item.current_quantity + quantity
    elif movement_type in ['sale', 'issuance', 'adjustment']:
        # negative removal
        new_qty = item.current_quantity - quantity
    else:
        return jsonify({"error": "Invalid movement type"}), 400

    if new_qty < 0:
        return jsonify({"error": "Insufficient stock"}), 400

    # Record movement
    movement = StockMovement(
        item_id=item.id,
        quantity=quantity,
        movement_type=movement_type,
        reference=data.get('reference'),
        notes=data.get('notes'),
        created_by=get_current_staff_id()
    )
    db.session.add(movement)

    # Update item quantity
    item.current_quantity = new_qty
    db.session.commit()

    return jsonify({
        "message": "Stock movement recorded",
        "movement": {
            "id": movement.id,
            "item_id": movement.item_id,
            "quantity": str(movement.quantity),
            "type": movement.movement_type,
            "new_quantity": str(item.current_quantity)
        }
    }), 201

@inventory_bp.route('/inventory/movements', methods=['GET'])
@jwt_required()
def get_movements():
    item_id = request.args.get('item_id', type=int)
    movement_type = request.args.get('type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = StockMovement.query
    if item_id:
        query = query.filter_by(item_id=item_id)
    if movement_type:
        query = query.filter_by(movement_type=movement_type)
    if start_date:
        try:
            sd = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(StockMovement.date >= sd)
        except ValueError:
            return jsonify({"error": "Invalid start_date"}), 400
    if end_date:
        try:
            ed = datetime.strptime(end_date, '%Y-%m-%d')
            query = query.filter(StockMovement.date <= ed)
        except ValueError:
            return jsonify({"error": "Invalid end_date"}), 400

    movements = query.order_by(StockMovement.date.desc()).all()
    result = []
    for m in movements:
        result.append({
            "id": m.id,
            "item_id": m.item_id,
            "item_name": m.item.name if m.item else None,
            "quantity": str(m.quantity),
            "movement_type": m.movement_type,
            "date": m.date.isoformat(),
            "reference": m.reference,
            "notes": m.notes,
            "created_by": m.created_by
        })
    return jsonify(result), 200

# ---------- Inventory Summary ----------
@inventory_bp.route('/inventory/summary', methods=['GET'])
@jwt_required()
def inventory_summary():
    total_items = Item.query.count()
    total_value = db.session.query(func.sum(Item.current_quantity * Item.cost_price)).scalar() or 0
    low_stock_count = Item.query.filter(Item.current_quantity <= Item.reorder_level).count()

    # Items with low stock
    low_stock_items = Item.query.filter(Item.current_quantity <= Item.reorder_level).all()
    low_list = [{
        "id": i.id,
        "name": i.name,
        "current_quantity": str(i.current_quantity),
        "reorder_level": str(i.reorder_level)
    } for i in low_stock_items]

    return jsonify({
        "total_items": total_items,
        "total_inventory_value": str(total_value),
        "low_stock_count": low_stock_count,
        "low_stock_items": low_list
    }), 200
