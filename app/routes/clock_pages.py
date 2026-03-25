from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests
from datetime import datetime
from flask import make_response
from flask import Blueprint, render_template, session, redirect, url_for, flash, request, make_response

clock_pages_bp = Blueprint('clock', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

# Staff clock dashboard
@clock_pages_bp.route('/attendance')
def dashboard():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor', 'teacher', 'accountant']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Get current clock status for the logged-in staff
    resp = requests.get(f'{API_BASE}/staff/clock-status', headers=headers())
    status = resp.json() if resp.status_code == 200 else {}

    # If admin, fetch list of currently clocked-in staff
    clocked_in = []
    if role in ['admin', 'principal', 'proprietor']:
        ci_resp = requests.get(f'{API_BASE}/staff/clocked-in', headers=headers())
        clocked_in = ci_resp.json() if ci_resp.status_code == 200 else []

    return render_template('clock/dashboard.html', status=status, clocked_in=clocked_in)

# Clock in (POST) – forwards JSON body to API
@clock_pages_bp.route('/attendance/clock-in', methods=['POST'])
def clock_in():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    data = request.get_json(silent=True)
    print("DEBUG clock_in: request.get_json() =", data)
    if not data:
        data = request.form.to_dict()
        print("DEBUG clock_in: form data =", data)
    # Ensure data is a dict even if both failed
    if data is None:
        data = {}
    try:
        lat = float(data.get('lat'))
        lng = float(data.get('lng'))
        print(f"DEBUG clock_in: lat={lat}, lng={lng}")
    except (TypeError, ValueError) as e:
        print(f"DEBUG clock_in: error converting location: {e}")
        flash('Missing or invalid location data.', 'danger')
        return redirect(url_for('clock.dashboard'))
    payload = {'lat': lat, 'lng': lng}
    resp = requests.post(f'{API_BASE}/staff/clock-in', json=payload, headers=headers())
    if resp.status_code == 201:
        flash('Clocked in successfully.', 'success')
    else:
        try:
            err = resp.json().get('error', 'Clock in failed.')
        except:
            err = f'Clock in failed (HTTP {resp.status_code})'
        flash(err, 'danger')
    return redirect(url_for('clock.dashboard'))

@clock_pages_bp.route('/attendance/clock-out', methods=['POST'])
def clock_out():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    data = request.get_json(silent=True)
    print("DEBUG clock_out: request.get_json() =", data)
    if not data:
        data = request.form.to_dict()
        print("DEBUG clock_out: form data =", data)
    if data is None:
        data = {}
    try:
        lat = float(data.get('lat'))
        lng = float(data.get('lng'))
        print(f"DEBUG clock_out: lat={lat}, lng={lng}")
    except (TypeError, ValueError) as e:
        print(f"DEBUG clock_out: error converting location: {e}")
        flash('Missing or invalid location data.', 'danger')
        return redirect(url_for('clock.dashboard'))
    payload = {'lat': lat, 'lng': lng}
    resp = requests.post(f'{API_BASE}/staff/clock-out', json=payload, headers=headers())
    if resp.status_code == 200:
        flash('Clocked out successfully.', 'success')
    else:
        try:
            err = resp.json().get('error', 'Clock out failed.')
        except:
            err = f'Clock out failed (HTTP {resp.status_code})'
        flash(err, 'danger')
    return redirect(url_for('clock.dashboard'))

# Admin force clock out for a staff member
@clock_pages_bp.route('/attendance/clock-out/<int:staff_id>', methods=['POST'])
def admin_clock_out(staff_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') not in ['admin', 'principal', 'proprietor']:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('clock.dashboard'))
    # This endpoint does not need location data (admin action)
    resp = requests.post(f'{API_BASE}/staff/{staff_id}/clock-out', headers=headers())
    if resp.status_code == 200:
        flash('Staff clocked out by admin.', 'success')
    else:
        try:
            err = resp.json().get('error', 'Force clock out failed.')
        except:
            err = f'Force clock out failed (HTTP {resp.status_code})'
        flash(err, 'danger')
    return redirect(url_for('clock.dashboard'))

# View my own clock records
@clock_pages_bp.route('/attendance/my-records')
def my_records():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # First get staff id
    staff_resp = requests.get(f'{API_BASE}/staff/me', headers=headers())
    if staff_resp.status_code != 200:
        flash('Staff record not found.', 'danger')
        return redirect(url_for('clock.dashboard'))
    staff = staff_resp.json()
    # Get records for this staff
    resp = requests.get(f'{API_BASE}/staff/{staff["id"]}/records', headers=headers())
    records = resp.json() if resp.status_code == 200 else []
    return render_template('clock/my_records.html', records=records)

@clock_pages_bp.route('/attendance/class/<int:class_id>', methods=['GET', 'POST'])
def class_attendance(class_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor', 'teacher']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Fetch class details
    class_resp = requests.get(f'{API_BASE}/classes/{class_id}', headers=headers())
    if class_resp.status_code != 200:
        flash('Class not found.', 'danger')
        return redirect(url_for('clock.dashboard'))
    class_obj = class_resp.json()

    # Fetch students in this class
    students_resp = requests.get(f'{API_BASE}/students?class_id={class_id}', headers=headers())
    students = students_resp.json() if students_resp.status_code == 200 else []

    if request.method == 'POST':
        date = request.form.get('date')
        records = []
        for student in students:
            status = request.form.get(f'status_{student["id"]}')
            if status:
                records.append({
                    'student_id': student['id'],
                    'status': status,
                    'remarks': request.form.get(f'remarks_{student["id"]}', '')
                })
        # Send bulk attendance
        data = {
            'class_id': class_id,
            'date': date,
            'records': records
        }
        resp = requests.post(f'{API_BASE}/attendance/bulk', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Attendance saved.', 'success')
        else:
            flash('Error saving attendance.', 'danger')
        return redirect(url_for('clock.class_attendance', class_id=class_id))

    # GET: show form with today's date pre-filled
    today = datetime.now().strftime('%Y-%m-%d')
    # Optionally fetch existing attendance for today to pre-populate
    existing_resp = requests.get(f'{API_BASE}/attendance/class/{class_id}?date={today}', headers=headers())
    existing = existing_resp.json() if existing_resp.status_code == 200 else {'attendance': []}
    # Create a dict for quick lookup
    existing_dict = {item['student_id']: item for item in existing.get('attendance', [])}

    return render_template('clock/class_attendance.html',
                           class_obj=class_obj,
                           students=students,
                           today=today,
                           existing=existing_dict)

@clock_pages_bp.route('/attendance/class/<int:class_id>/records', methods=['GET'])
def class_attendance_records(class_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor', 'teacher']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Get start and end dates from query string (default to current term)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    today = datetime.now().strftime('%Y-%m-%d')

    # Fetch class info
    class_resp = requests.get(f'{API_BASE}/classes/{class_id}', headers=headers())
    if class_resp.status_code != 200:
        flash('Class not found.', 'danger')
        return redirect(url_for('clock.dashboard'))
    class_obj = class_resp.json()

    # Fetch students in this class
    students_resp = requests.get(f'{API_BASE}/students?class_id={class_id}', headers=headers())
    students = students_resp.json() if students_resp.status_code == 200 else []

    # Fetch attendance records for this class within date range
    url = f'{API_BASE}/attendance/class/{class_id}'
    params = {}
    if start_date:
        params['start_date'] = start_date
    if end_date:
        params['end_date'] = end_date
    records_resp = requests.get(url, params=params, headers=headers())
    records = records_resp.json() if records_resp.status_code == 200 else []

    return render_template('clock/class_attendance_records.html',
                           class_obj=class_obj,
                           students=students,
                           records=records,
                           start_date=start_date or '',
                           end_date=end_date or '',
                           today=today)


@clock_pages_bp.route('/attendance/class/<int:class_id>/export/csv', methods=['GET'])
def export_attendance_csv(class_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor', 'teacher']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    # Fetch students
    students_resp = requests.get(f'{API_BASE}/students?class_id={class_id}', headers=headers())
    students = students_resp.json() if students_resp.status_code == 200 else []

    # Fetch attendance records
    url = f'{API_BASE}/attendance/class/{class_id}'
    params = {}
    if start_date:
        params['start_date'] = start_date
    if end_date:
        params['end_date'] = end_date
    records_resp = requests.get(url, params=params, headers=headers())
    records = records_resp.json() if records_resp.status_code == 200 else []  # records is a list

    # Build CSV
    import csv
    from io import StringIO
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['Student ID', 'Student Name', 'Date', 'Status', 'Remarks'])
    for rec in records:  # records is a list of attendance records
        writer.writerow([rec.get('student_id'), rec.get('student_name'), rec.get('date'), rec.get('status'), rec.get('remarks', '')])

    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename=attendance_class_{class_id}.csv'
    response.headers['Content-type'] = 'text/csv'
    return response

@clock_pages_bp.route('/attendance/class/<int:class_id>/export/pdf', methods=['GET'])
def export_attendance_pdf(class_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor', 'teacher']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    # Fetch data
    class_resp = requests.get(f'{API_BASE}/classes/{class_id}', headers=headers())
    class_obj = class_resp.json() if class_resp.status_code == 200 else None
    students_resp = requests.get(f'{API_BASE}/students?class_id={class_id}', headers=headers())
    students = students_resp.json() if students_resp.status_code == 200 else []
    url = f'{API_BASE}/attendance/class/{class_id}'
    params = {}
    if start_date:
        params['start_date'] = start_date
    if end_date:
        params['end_date'] = end_date
    records_resp = requests.get(url, params=params, headers=headers())
    records = records_resp.json() if records_resp.status_code == 200 else {}

    # Render HTML template for PDF
    html = render_template('clock/attendance_pdf.html',
                           class_obj=class_obj,
                           students=students,
                           records=records,
                           start_date=start_date,
                           end_date=end_date)
    try:
        from weasyprint import HTML
        pdf = HTML(string=html).write_pdf()
        response = make_response(pdf)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=attendance_class_{class_id}.pdf'
        return response
    except ImportError:
        flash('PDF generation not available.', 'danger')
        return redirect(url_for('clock.class_attendance_records', class_id=class_id))
