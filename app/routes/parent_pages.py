from flask import Blueprint, render_template, session, redirect, url_for, flash
import requests

parent_pages_bp = Blueprint('parent', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

def get_my_children():
    """Get all students linked to the logged-in parent."""
    user_id = session.get('user_id')
    if not user_id:
        return []
    resp = requests.get(f'{API_BASE}/students', headers=headers())
    if resp.status_code == 200:
        students = resp.json()
        # Filter students where parent_id matches user_id
        return [s for s in students if s.get('parent_id') == user_id]
    return []

@parent_pages_bp.route('/parent/dashboard')
def dashboard():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') != 'parent':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    children = get_my_children()
    return render_template('parent/dashboard.html', children=children)

@parent_pages_bp.route('/parent/child/<int:student_id>')
def child_view(student_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') != 'parent':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Verify this child belongs to the parent
    children = get_my_children()
    if not any(c['id'] == student_id for c in children):
        flash('Unauthorized access to child record.', 'danger')
        return redirect(url_for('parent.dashboard'))

    # Fetch grades
    grades_resp = requests.get(f'{API_BASE}/grades?student_id={student_id}', headers=headers())
    grades = grades_resp.json() if grades_resp.status_code == 200 else []

    # Fetch attendance
    attendance_resp = requests.get(f'{API_BASE}/attendance/student/{student_id}', headers=headers())
    attendance = attendance_resp.json() if attendance_resp.status_code == 200 else {}

    # Fetch notices targeted to parents (or all)
    notices_resp = requests.get(f'{API_BASE}/notices?target=parents', headers=headers())
    notices = notices_resp.json() if notices_resp.status_code == 200 else []

    # Get student info
    student = next((c for c in children if c['id'] == student_id), None)

    return render_template('parent/child.html',
                           student=student,
                           grades=grades,
                           attendance=attendance,
                           notices=notices)
