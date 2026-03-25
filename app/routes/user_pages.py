from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests

user_pages_bp = Blueprint('users', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

# List users
@user_pages_bp.route('/users')
def list_users():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Only admin/principal/proprietor allowed (we'll rely on API, but also check role)
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    resp = requests.get(f'{API_BASE}/users', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load users', 'danger')
        return redirect(url_for('main.index'))
    users = resp.json()
    return render_template('users/list.html', users=users)

# Create user
@user_pages_bp.route('/users/create', methods=['GET', 'POST'])
def create_user():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        data = {
            'email': request.form['email'],
            'password': request.form['password'],
            'role': request.form['role'],
            'active': request.form.get('active') == 'on',  # checkbox
            'confirmed': True   # admin‑created accounts are auto‑confirmed
        }
        resp = requests.post(f'{API_BASE}/users', json=data, headers=headers())
        if resp.status_code == 201:
            flash('User created successfully', 'success')
            return redirect(url_for('users.list_users'))
        else:
            flash('Error creating user: ' + resp.json().get('error', 'Unknown'), 'danger')
    return render_template('users/form.html', title='Create User', user={})

# Edit user
@user_pages_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
def edit_user(user_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        data = {}
        if request.form.get('email'):
            data['email'] = request.form['email']
        if request.form.get('role'):
            data['role'] = request.form['role']
        data['active'] = request.form.get('active') == 'on'
        if request.form.get('password'):
            data['password'] = request.form['password']
        resp = requests.put(f'{API_BASE}/users/{user_id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('User updated successfully', 'success')
            return redirect(url_for('users.list_users'))
        else:
            flash('Error updating user: ' + resp.json().get('error', 'Unknown'), 'danger')
    # GET: fetch user data
    resp = requests.get(f'{API_BASE}/users/{user_id}', headers=headers())
    if resp.status_code != 200:
        flash('User not found', 'danger')
        return redirect(url_for('users.list_users'))
    user = resp.json()
    return render_template('users/form.html', title='Edit User', user=user)

# Deactivate user (via POST for simplicity)
@user_pages_bp.route('/users/<int:user_id>/deactivate', methods=['POST'])
def deactivate_user(user_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    resp = requests.delete(f'{API_BASE}/users/{user_id}', headers=headers())
    if resp.status_code == 200:
        flash('User deactivated', 'success')
    else:
        flash('Failed to deactivate user', 'danger')
    return redirect(url_for('users.list_users'))
