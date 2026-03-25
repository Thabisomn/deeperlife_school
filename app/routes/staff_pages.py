from flask import Blueprint, render_template, session, redirect, url_for, request, flash
import requests

staff_pages_bp = Blueprint('staff', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

# Helper to fetch all users (for linking dropdown)
def fetch_users():
    resp = requests.get(f'{API_BASE}/users', headers=headers())
    return resp.json() if resp.status_code == 200 else []

# Staff list page
@staff_pages_bp.route('/staff')
def list():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/staff', headers=headers())
    if resp.status_code == 200:
        staff_list = resp.json()
        return render_template('staff/list.html', staff=staff_list)
    flash('Failed to load staff', 'danger')
    return redirect(url_for('main.index'))

# Create staff page
@staff_pages_bp.route('/staff/create', methods=['GET', 'POST'])
def create():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Only admin/principal/proprietor allowed (check role on server side, but we also restrict UI)
    if request.method == 'POST':
        data = {
            'first_name': request.form['first_name'],
            'last_name': request.form['last_name'],
            'phone': request.form.get('phone') or None,
            'address': request.form.get('address') or None,
            'date_hired': request.form['date_hired'],
            'salary': request.form.get('salary') or None,
            'user_id': request.form.get('user_id') or None
        }
        resp = requests.post(f'{API_BASE}/staff', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Staff created successfully', 'success')
            return redirect(url_for('staff.list'))
        else:
            flash('Error creating staff', 'danger')
    # GET: show form
    users = fetch_users()  # for dropdown to link to user account
    return render_template('staff/form.html', title='Add Staff', action='/staff/create', staff={}, users=users)

# View staff details
@staff_pages_bp.route('/staff/<int:id>')
def view(id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/staff/{id}', headers=headers())
    if resp.status_code == 200:
        staff = resp.json()
        return render_template('staff/view.html', staff=staff)
    flash('Staff not found', 'danger')
    return redirect(url_for('staff.list'))

# Edit staff
@staff_pages_bp.route('/staff/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'first_name': request.form['first_name'],
            'last_name': request.form['last_name'],
            'phone': request.form.get('phone') or None,
            'address': request.form.get('address') or None,
            'date_hired': request.form['date_hired'],
            'salary': request.form.get('salary') or None,
            'user_id': request.form.get('user_id') or None
        }
        resp = requests.put(f'{API_BASE}/staff/{id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Staff updated successfully', 'success')
            return redirect(url_for('staff.view', id=id))
        else:
            flash('Error updating staff', 'danger')
    # GET: fetch existing staff data
    resp = requests.get(f'{API_BASE}/staff/{id}', headers=headers())
    if resp.status_code == 200:
        staff = resp.json()
        users = fetch_users()
        return render_template('staff/form.html', title='Edit Staff', action=f'/staff/{id}/edit', staff=staff, users=users)
    flash('Staff not found', 'danger')
    return redirect(url_for('staff.list'))
