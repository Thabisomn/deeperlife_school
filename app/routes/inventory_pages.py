from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests

inventory_pages_bp = Blueprint('inventory', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

# -------------------- CATEGORIES --------------------
@inventory_pages_bp.route('/inventory/categories')
def list_categories():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/inventory/categories', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load categories', 'danger')
        return redirect(url_for('main.index'))
    categories = resp.json()
    return render_template('inventory/categories/list.html', categories=categories)

@inventory_pages_bp.route('/inventory/categories/create', methods=['GET', 'POST'])
def create_category():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'name': request.form['name'],
            'description': request.form.get('description', '')
        }
        resp = requests.post(f'{API_BASE}/inventory/categories', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Category created', 'success')
            return redirect(url_for('inventory.list_categories'))
        else:
            flash('Error creating category', 'danger')
    return render_template('inventory/categories/form.html', title='Add Category', category={})

@inventory_pages_bp.route('/inventory/categories/<int:cat_id>/edit', methods=['GET', 'POST'])
def edit_category(cat_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'name': request.form['name'],
            'description': request.form.get('description', '')
        }
        resp = requests.put(f'{API_BASE}/inventory/categories/{cat_id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Category updated', 'success')
            return redirect(url_for('inventory.list_categories'))
        else:
            flash('Error updating category', 'danger')
    resp = requests.get(f'{API_BASE}/inventory/categories/{cat_id}', headers=headers())
    if resp.status_code != 200:
        flash('Category not found', 'danger')
        return redirect(url_for('inventory.list_categories'))
    category = resp.json()
    return render_template('inventory/categories/form.html', title='Edit Category', category=category)

@inventory_pages_bp.route('/inventory/categories/<int:cat_id>/delete', methods=['POST'])
def delete_category(cat_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.delete(f'{API_BASE}/inventory/categories/{cat_id}', headers=headers())
    if resp.status_code == 200:
        flash('Category deleted', 'success')
    else:
        flash('Error deleting category', 'danger')
    return redirect(url_for('inventory.list_categories'))

# -------------------- ITEMS --------------------
@inventory_pages_bp.route('/inventory/items')
def list_items():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/inventory/items', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load items', 'danger')
        return redirect(url_for('main.index'))
    items = resp.json()
    return render_template('inventory/items/list.html', items=items)

@inventory_pages_bp.route('/inventory/items/create', methods=['GET', 'POST'])
def create_item():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Fetch categories for dropdown
    cat_resp = requests.get(f'{API_BASE}/inventory/categories', headers=headers())
    categories = cat_resp.json() if cat_resp.status_code == 200 else []
    if request.method == 'POST':
        data = {
            'name': request.form['name'],
            'description': request.form.get('description', ''),
            'category_id': request.form.get('category_id') or None,
            'unit': request.form.get('unit', ''),
            'current_quantity': request.form['current_quantity'],
            'reorder_level': request.form.get('reorder_level', 0),
            'cost_price': request.form.get('cost_price') or None,
            'selling_price': request.form.get('selling_price') or None
        }
        resp = requests.post(f'{API_BASE}/inventory/items', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Item created', 'success')
            return redirect(url_for('inventory.list_items'))
        else:
            flash('Error creating item', 'danger')
    return render_template('inventory/items/form.html', title='Add Item', item={}, categories=categories)

@inventory_pages_bp.route('/inventory/items/<int:item_id>/edit', methods=['GET', 'POST'])
def edit_item(item_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Fetch categories for dropdown
    cat_resp = requests.get(f'{API_BASE}/inventory/categories', headers=headers())
    categories = cat_resp.json() if cat_resp.status_code == 200 else []
    if request.method == 'POST':
        data = {
            'name': request.form['name'],
            'description': request.form.get('description', ''),
            'category_id': request.form.get('category_id') or None,
            'unit': request.form.get('unit', ''),
            'current_quantity': request.form['current_quantity'],
            'reorder_level': request.form.get('reorder_level', 0),
            'cost_price': request.form.get('cost_price') or None,
            'selling_price': request.form.get('selling_price') or None
        }
        resp = requests.put(f'{API_BASE}/inventory/items/{item_id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Item updated', 'success')
            return redirect(url_for('inventory.list_items'))
        else:
            flash('Error updating item', 'danger')
    resp = requests.get(f'{API_BASE}/inventory/items/{item_id}', headers=headers())
    if resp.status_code != 200:
        flash('Item not found', 'danger')
        return redirect(url_for('inventory.list_items'))
    item = resp.json()
    return render_template('inventory/items/form.html', title='Edit Item', item=item, categories=categories)

@inventory_pages_bp.route('/inventory/items/<int:item_id>/delete', methods=['POST'])
def delete_item(item_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.delete(f'{API_BASE}/inventory/items/{item_id}', headers=headers())
    if resp.status_code == 200:
        flash('Item deleted', 'success')
    else:
        flash('Error deleting item', 'danger')
    return redirect(url_for('inventory.list_items'))

@inventory_pages_bp.route('/inventory/items/<int:item_id>')
def view_item(item_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/inventory/items/{item_id}', headers=headers())
    if resp.status_code != 200:
        flash('Item not found', 'danger')
        return redirect(url_for('inventory.list_items'))
    item = resp.json()
    return render_template('inventory/items/view.html', item=item)

# -------------------- STOCK MOVEMENTS --------------------
@inventory_pages_bp.route('/inventory/movements')
def list_movements():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/inventory/movements', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load movements', 'danger')
        return redirect(url_for('main.index'))
    movements = resp.json()
    return render_template('inventory/movements/list.html', movements=movements)

@inventory_pages_bp.route('/inventory/movements/create', methods=['GET', 'POST'])
def create_movement():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Fetch items for dropdown
    items_resp = requests.get(f'{API_BASE}/inventory/items', headers=headers())
    items = items_resp.json() if items_resp.status_code == 200 else []
    if request.method == 'POST':
        data = {
            'item_id': request.form['item_id'],
            'quantity': request.form['quantity'],
            'movement_type': request.form['movement_type'],
            'reference': request.form.get('reference', ''),
            'notes': request.form.get('notes', '')
        }
        resp = requests.post(f'{API_BASE}/inventory/movements', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Movement recorded', 'success')
            return redirect(url_for('inventory.list_movements'))
        else:
            flash('Error recording movement', 'danger')
    return render_template('inventory/movements/form.html', title='Record Movement', items=items)

# -------------------- SUMMARY --------------------
@inventory_pages_bp.route('/inventory/summary')
def summary():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/inventory/summary', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load summary', 'danger')
        return redirect(url_for('main.index'))
    summary = resp.json()
    return render_template('inventory/summary.html', summary=summary)
