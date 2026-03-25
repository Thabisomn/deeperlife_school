from flask import Blueprint, render_template, session, redirect, url_for, request, flash
import requests

student_pages_bp = Blueprint('students', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

def fetch_classes():
    """Helper to get list of classes for dropdown."""
    resp = requests.get(f'{API_BASE}/classes', headers=headers())
    return resp.json() if resp.status_code == 200 else []

@student_pages_bp.route('/students')
def list():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    class_id = request.args.get('class_id', type=int)  # get class_id from query
    url = f'{API_BASE}/students'
    if class_id:
        url += f'?class_id={class_id}'
    resp = requests.get(url, headers=headers())
    if resp.status_code == 200:
        students = resp.json()
        return render_template('students/list.html', students=students, filter_class_id=class_id)
    flash('Failed to load students', 'danger')
    return redirect(url_for('main.index'))

@student_pages_bp.route('/students/classes')
def class_list():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/classes', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load classes', 'danger')
        return redirect(url_for('main.index'))
    classes = resp.json()
    return render_template('students/class_list.html', classes=classes)

@student_pages_bp.route('/students/create', methods=['GET', 'POST'])
def create():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'first_name': request.form['first_name'],
            'last_name': request.form['last_name'],
            'enrollment_date': request.form['enrollment_date'],
            'date_of_birth': request.form.get('date_of_birth') or None,
            'address': request.form.get('address') or None,
            'guardian_name': request.form.get('guardian_name') or None,
            'guardian_phone': request.form.get('guardian_phone') or None,
            'class_id': request.form.get('class_id') or None,
            'is_orphan': request.form.get('is_orphan') == 'on',
            'disability': request.form.get('disability') or None,
            'medical_conditions': request.form.get('medical_conditions') or None,
            'socioeconomic_status': request.form.get('socioeconomic_status') or None,
            'special_education_needs': request.form.get('special_education_needs') == 'on',
            'notes': request.form.get('notes') or None,
        }
        resp = requests.post(f'{API_BASE}/students', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Student created successfully', 'success')
            return redirect(url_for('students.list'))
        else:
            flash('Error creating student', 'danger')
    # GET request: show form
    classes = fetch_classes()
    return render_template('students/form.html', title='Add Student', action='/students/create', student={}, classes=classes)

@student_pages_bp.route('/students/<int:id>')
def view(id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/students/{id}', headers=headers())
    if resp.status_code == 200:
        student = resp.json()
        return render_template('students/view.html', student=student)
    flash('Student not found', 'danger')
    return redirect(url_for('students.list'))

@student_pages_bp.route('/students/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'first_name': request.form['first_name'],
            'last_name': request.form['last_name'],
            'enrollment_date': request.form['enrollment_date'],
            'date_of_birth': request.form.get('date_of_birth') or None,
            'address': request.form.get('address') or None,
            'guardian_name': request.form.get('guardian_name') or None,
            'guardian_phone': request.form.get('guardian_phone') or None,
            'class_id': request.form.get('class_id') or None,
            'is_orphan': request.form.get('is_orphan') == 'on',
            'disability': request.form.get('disability') or None,
            'medical_conditions': request.form.get('medical_conditions') or None,
            'socioeconomic_status': request.form.get('socioeconomic_status') or None,
            'special_education_needs': request.form.get('special_education_needs') == 'on',
            'notes': request.form.get('notes') or None,

        }
        resp = requests.put(f'{API_BASE}/students/{id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Student updated successfully', 'success')
            return redirect(url_for('students.view', id=id))
        else:
            flash('Error updating student', 'danger')
    # GET: fetch existing data
    resp = requests.get(f'{API_BASE}/students/{id}', headers=headers())
    if resp.status_code == 200:
        student = resp.json()
        classes = fetch_classes()
        return render_template('students/form.html', title='Edit Student', action=f'/students/{id}/edit', student=student, classes=classes)
    flash('Student not found', 'danger')
    return redirect(url_for('students.list'))
