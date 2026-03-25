from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests
from datetime import datetime

settings_pages_bp = Blueprint('settings', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@settings_pages_bp.route('/settings/school', methods=['GET', 'POST'])
def school_settings():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        # Collect form data
        data = {}
        lat = request.form.get('latitude')
        lng = request.form.get('longitude')
        radius = request.form.get('radius')
        term_start = request.form.get('term_start_date')
        term_weeks = request.form.get('term_weeks')

        if lat:
            try:
                data['latitude'] = float(lat)
            except ValueError:
                flash('Invalid latitude.', 'danger')
                return redirect(url_for('settings.school_settings'))
        if lng:
            try:
                data['longitude'] = float(lng)
            except ValueError:
                flash('Invalid longitude.', 'danger')
                return redirect(url_for('settings.school_settings'))
        if radius:
            try:
                data['radius_meters'] = float(radius)
            except ValueError:
                flash('Invalid radius.', 'danger')
                return redirect(url_for('settings.school_settings'))
        if term_start:
            data['term_start_date'] = term_start
        if term_weeks:
            try:
                data['term_weeks'] = int(term_weeks)
            except ValueError:
                flash('Invalid weeks.', 'danger')
                return redirect(url_for('settings.school_settings'))

        resp = requests.put(f'{API_BASE}/settings/school', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Settings updated.', 'success')
        else:
            flash('Update failed.', 'danger')
        return redirect(url_for('settings.school_settings'))

        data['enforce_location'] = request.form.get('enforce_location') == 'on'

    # GET request: fetch current settings
    resp = requests.get(f'{API_BASE}/settings/school', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load settings.', 'danger')
        settings = {'latitude': 0, 'longitude': 0, 'radius_meters': 100, 'term_start_date': None, 'term_weeks': 13}
    else:
        settings = resp.json()
    return render_template('settings/school.html', settings=settings)
