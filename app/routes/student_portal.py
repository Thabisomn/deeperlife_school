from flask import Blueprint, render_template, session, redirect, url_for, flash
import requests

student_portal_bp = Blueprint('student', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

def get_student_record():
    user_id = session.get('user_id')
    if not user_id:
        return None
    # Get all students and find the one linked to this user
    resp = requests.get(f'{API_BASE}/students', headers=headers())
    if resp.status_code == 200:
        students = resp.json()
        for s in students:
            if s.get('user_id') == user_id:
                return s
    return None

@student_portal_bp.route('/student/dashboard')
def dashboard():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') != 'student':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    student = get_student_record()
    if not student:
        flash('Student record not found.', 'danger')
        return redirect(url_for('main.index'))

    # Fetch grades
    grades_resp = requests.get(f'{API_BASE}/grades?student_id={student["id"]}', headers=headers())
    grades = grades_resp.json() if grades_resp.status_code == 200 else []

    # Fetch attendance
    attendance_resp = requests.get(f'{API_BASE}/attendance/student/{student["id"]}', headers=headers())
    attendance = attendance_resp.json() if attendance_resp.status_code == 200 else {}

    # Fetch notices
    notices_resp = requests.get(f'{API_BASE}/notices?target=students', headers=headers())
    notices = notices_resp.json() if notices_resp.status_code == 200 else []

    return render_template('student/dashboard.html',
                           student=student,
                           grades=grades,
                           attendance=attendance,
                           notices=notices)

@student_portal_bp.route('/student/grades')
def grades():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') != 'student':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    student = get_student_record()
    if not student:
        flash('Student record not found.', 'danger')
        return redirect(url_for('main.index'))

    resp = requests.get(f'{API_BASE}/grades?student_id={student["id"]}', headers=headers())
    grades = resp.json() if resp.status_code == 200 else []
    return render_template('student/grades.html', grades=grades)

@student_portal_bp.route('/student/attendance')
def attendance():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') != 'student':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    student = get_student_record()
    if not student:
        flash('Student record not found.', 'danger')
        return redirect(url_for('main.index'))

    resp = requests.get(f'{API_BASE}/attendance/student/{student["id"]}', headers=headers())
    attendance = resp.json() if resp.status_code == 200 else {}
    return render_template('student/attendance.html', attendance=attendance)

@student_portal_bp.route('/student/notices')
def notices():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') != 'student':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    resp = requests.get(f'{API_BASE}/notices?target=students', headers=headers())
    notices = resp.json() if resp.status_code == 200 else []
    return render_template('student/notices.html', notices=notices)
