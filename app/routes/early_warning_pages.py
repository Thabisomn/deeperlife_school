from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests

early_warning_bp = Blueprint('early_warning', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@early_warning_bp.route('/early-warning')
def dashboard():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Fetch all students with risk data
    resp = requests.get(f'{API_BASE}/ai/all-risk', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load risk data', 'danger')
        return redirect(url_for('main.index'))
    students = resp.json()

    # Optionally filter high risk on the frontend
    high_risk = [s for s in students if s['risk_level'] == 'High']
    medium_risk = [s for s in students if s['risk_level'] == 'Medium']
    low_risk = [s for s in students if s['risk_level'] == 'Low']

    return render_template('early_warning/dashboard.html',
                           high_risk=high_risk,
                           medium_risk=medium_risk,
                           low_risk=low_risk)
