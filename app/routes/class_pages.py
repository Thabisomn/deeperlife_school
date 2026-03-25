from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests
from flask import request

class_pages_bp = Blueprint('classes', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@class_pages_bp.route('/classes')
def list_classes():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Fetch classes
    resp_classes = requests.get(f'{API_BASE}/classes', headers=headers())
    if resp_classes.status_code != 200:
        flash('Failed to load classes', 'danger')
        return redirect(url_for('main.index'))
    classes = resp_classes.json()
    # Fetch all teachers (staff) for dropdown
    resp_teachers = requests.get(f'{API_BASE}/staff', headers=headers())
    teachers = resp_teachers.json() if resp_teachers.status_code == 200 else []
    return render_template('classes/list.html', classes=classes, teachers=teachers)

@class_pages_bp.route('/classes/create', methods=['GET', 'POST'])
def create_class():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        data = {
            'name': request.form['name'],
            'academic_year': request.form['academic_year'],
            'class_teacher_id': request.form.get('class_teacher_id') or None
        }
        resp = requests.post(f'{API_BASE}/classes', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Class created successfully', 'success')
            return redirect(url_for('classes.list_classes'))
        else:
            flash('Error creating class: ' + resp.json().get('error', 'Unknown'), 'danger')
    # GET request: fetch staff for teacher dropdown
    teachers_resp = requests.get(f'{API_BASE}/staff', headers=headers())
    teachers = teachers_resp.json() if teachers_resp.status_code == 200 else []
    return render_template('classes/form.html', title='Add Class', teachers=teachers, class_obj={})

@class_pages_bp.route('/classes/<int:class_id>/edit', methods=['GET', 'POST'])
def edit_class(class_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    
    # Fetch the class data from API
    resp = requests.get(f'{API_BASE}/classes/{class_id}', headers=headers())
    if resp.status_code != 200:
        flash('Class not found', 'danger')
        return redirect(url_for('classes.list_classes'))
    class_obj = resp.json()

    # Fetch all staff for teacher dropdown
    staff_resp = requests.get(f'{API_BASE}/staff', headers=headers())
    staff = staff_resp.json() if staff_resp.status_code == 200 else []

    if request.method == 'POST':
        data = {
            'name': request.form['name'],
            'academic_year': request.form['academic_year'],
            'class_teacher_id': request.form.get('class_teacher_id') or None,
            'assistant_teacher_id': request.form.get('assistant_teacher_id') or None
        }
        put_resp = requests.put(f'{API_BASE}/classes/{class_id}', json=data, headers=headers())
        if put_resp.status_code == 200:
            flash('Class updated successfully', 'success')
            return redirect(url_for('classes.list_classes'))
        else:
            flash('Error updating class', 'danger')
    
    return render_template('classes/form.html', title='Edit Class', class_obj=class_obj, staff=staff)
