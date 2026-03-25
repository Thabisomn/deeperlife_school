from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests
from datetime import date

attendance_pages_bp = Blueprint('attendance', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

def get_staff_id():
    resp = requests.get(f'{API_BASE}/staff/me', headers=headers())
    if resp.status_code == 200:
        return resp.json().get('id')
    return None

@attendance_pages_bp.route('/attendance/teacher/classes')
def teacher_classes():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['teacher', 'admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    staff_id = get_staff_id()
    if not staff_id:
        flash('Staff record not found.', 'danger')
        return redirect(url_for('main.index'))

    # Fetch classes where teacher is either class teacher or assistant
    resp = requests.get(f'{API_BASE}/classes/teacher/{staff_id}', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load classes.', 'danger')
        return redirect(url_for('main.index'))
    classes = resp.json()

    return render_template('attendance/teacher/classes.html', classes=classes)

@attendance_pages_bp.route('/attendance/teacher/mark/<int:class_id>', methods=['GET', 'POST'])
def mark_attendance(class_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['teacher', 'admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    selected_date = request.args.get('date') or date.today().isoformat()
    # If POST, process the attendance form
    if request.method == 'POST':
        records = []
        for key, value in request.form.items():
            if key.startswith('status_'):
                student_id = key.split('_')[1]
                status = value
                # Get remarks if any
                remarks = request.form.get(f'remarks_{student_id}', '')
                records.append({
                    'student_id': student_id,
                    'status': status,
                    'remarks': remarks
                })
        # Submit to API
        data = {
            'class_id': class_id,
            'date': selected_date,
            'records': records
        }
        resp = requests.post(f'{API_BASE}/attendance/bulk', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Attendance saved.', 'success')
            return redirect(url_for('attendance.view_attendance', class_id=class_id, date=selected_date))
        else:
            flash('Error saving attendance.', 'danger')

    # GET: fetch students in this class and existing attendance for the date
    # First get students
    students_resp = requests.get(f'{API_BASE}/students?class_id={class_id}', headers=headers())
    if students_resp.status_code != 200:
        flash('Failed to load students.', 'danger')
        return redirect(url_for('attendance.teacher_classes'))
    students = students_resp.json()

    # Get existing attendance records for this date and class
    attendance_resp = requests.get(f'{API_BASE}/attendance/class/{class_id}?date={selected_date}', headers=headers())
    if attendance_resp.status_code == 200:
        attendance_data = attendance_resp.json()
        # Map student_id to status/remarks
        attendance_map = {a['student_id']: a for a in attendance_data['attendance']}
    else:
        attendance_map = {}

    return render_template('attendance/teacher/mark.html',
                           students=students,
                           class_id=class_id,
                           selected_date=selected_date,
                           attendance_map=attendance_map)

@attendance_pages_bp.route('/attendance/teacher/view')
def view_attendance():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    class_id = request.args.get('class_id')
    date_str = request.args.get('date')
    if not class_id or not date_str:
        flash('Missing class or date.', 'danger')
        return redirect(url_for('attendance.teacher_classes'))
    resp = requests.get(f'{API_BASE}/attendance/class/{class_id}?date={date_str}', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load attendance.', 'danger')
        return redirect(url_for('attendance.teacher_classes'))
    data = resp.json()
    return render_template('attendance/teacher/view.html', data=data)
