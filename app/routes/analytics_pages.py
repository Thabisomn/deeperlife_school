from flask import Blueprint, render_template, session, redirect, url_for, flash
import requests

analytics_pages_bp = Blueprint('analytics', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@analytics_pages_bp.route('/analytics')
def dashboard():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    return render_template('analytics/dashboard.html')
