from flask import Blueprint, render_template, session, redirect, url_for, request, flash
import requests
from datetime import datetime

notice_pages_bp = Blueprint('notices', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

# Helper to fetch categories for dropdown
def fetch_categories():
    resp = requests.get(f'{API_BASE}/notice/categories', headers=headers())
    return resp.json() if resp.status_code == 200 else []

# List all notices
@notice_pages_bp.route('/notices')
def list():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/notices', headers=headers())
    if resp.status_code == 200:
        notices = resp.json()
        return render_template('notices/list.html', notices=notices)
    flash('Failed to load notices', 'danger')
    return redirect(url_for('main.index'))

# Create a new notice
@notice_pages_bp.route('/notices/create', methods=['GET', 'POST'])
def create():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Only teachers and above can post (handled by API, but we also check role UI-wise)
    if request.method == 'POST':
        data = {
            'title': request.form['title'],
            'content': request.form['content'],
            'category_id': request.form.get('category_id') or None,
            'target_audience': request.form.get('target_audience', 'all'),
            'expiry_date': request.form.get('expiry_date') or None,
            'is_active': True
        }
        resp = requests.post(f'{API_BASE}/notices', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Notice posted successfully', 'success')
            return redirect(url_for('notices.list'))
        else:
            flash('Error posting notice', 'danger')
    # GET: show form
    categories = fetch_categories()
    return render_template('notices/form.html', title='Post Notice', action='/notices/create', notice={}, categories=categories)

# View a single notice
@notice_pages_bp.route('/notices/<int:id>')
def view(id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/notices/{id}', headers=headers())
    if resp.status_code == 200:
        notice = resp.json()
        return render_template('notices/view.html', notice=notice)
    flash('Notice not found', 'danger')
    return redirect(url_for('notices.list'))

# Edit a notice
@notice_pages_bp.route('/notices/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'title': request.form['title'],
            'content': request.form['content'],
            'category_id': request.form.get('category_id') or None,
            'target_audience': request.form.get('target_audience', 'all'),
            'expiry_date': request.form.get('expiry_date') or None,
            'is_active': True
        }
        resp = requests.put(f'{API_BASE}/notices/{id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Notice updated successfully', 'success')
            return redirect(url_for('notices.view', id=id))
        else:
            flash('Error updating notice', 'danger')
    # GET: fetch existing notice
    resp = requests.get(f'{API_BASE}/notices/{id}', headers=headers())
    if resp.status_code == 200:
        notice = resp.json()
        categories = fetch_categories()
        return render_template('notices/form.html', title='Edit Notice', action=f'/notices/{id}/edit', notice=notice, categories=categories)
    flash('Notice not found', 'danger')
    return redirect(url_for('notices.list'))

# Delete a notice (via POST for safety, though we can also use a button that calls DELETE)
@notice_pages_bp.route('/notices/<int:id>/delete', methods=['POST'])
def delete(id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.delete(f'{API_BASE}/notices/{id}', headers=headers())
    if resp.status_code == 200:
        flash('Notice deleted', 'success')
    else:
        flash('Failed to delete notice', 'danger')
    return redirect(url_for('notices.list'))
