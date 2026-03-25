from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests
from werkzeug.security import generate_password_hash

profile_pages_bp = Blueprint('profile', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@profile_pages_bp.route('/profile/change-password', methods=['GET', 'POST'])
def change_password():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))

    if request.method == 'POST':
        current = request.form.get('current_password')
        new = request.form.get('new_password')
        confirm = request.form.get('confirm_password')

        if not current or not new or not confirm:
            flash('All fields are required.', 'danger')
            return redirect(url_for('profile.change_password'))

        if new != confirm:
            flash('New passwords do not match.', 'danger')
            return redirect(url_for('profile.change_password'))

        # Verify current password via login API
        login_resp = requests.post(f'{API_BASE}/auth/login', json={
            'email': session.get('user_email'),
            'password': current
        })
        if login_resp.status_code != 200:
            flash('Current password is incorrect.', 'danger')
            return redirect(url_for('profile.change_password'))

        # Update password via API
        user_id = session.get('user_id')
        update_resp = requests.put(f'{API_BASE}/users/{user_id}', json={'password': new}, headers=headers())

        if update_resp.status_code == 200:
            flash('Password changed successfully.', 'success')
            return redirect(url_for('main.index'))
        else:
            # Try to get error message from response
            try:
                err = update_resp.json().get('error', 'Unknown error')
            except:
                err = f'HTTP {update_resp.status_code}'
            flash(f'Error changing password: {err}', 'danger')
            return redirect(url_for('profile.change_password'))

    return render_template('profile/change_password.html')
