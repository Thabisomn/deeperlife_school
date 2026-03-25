from flask import Blueprint, render_template, session, redirect, url_for, flash, request, make_response
import requests
from datetime import datetime
from weasyprint import HTML

lesson_plan_pages_bp = Blueprint('lesson_plans', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

def fetch_teachers():
    resp = requests.get(f'{API_BASE}/staff', headers=headers())
    return resp.json() if resp.status_code == 200 else []

def fetch_subjects():
    resp = requests.get(f'{API_BASE}/subjects', headers=headers())
    return resp.json() if resp.status_code == 200 else []

def fetch_classes():
    resp = requests.get(f'{API_BASE}/classes', headers=headers())
    return resp.json() if resp.status_code == 200 else []

# List all lesson plans for the logged-in teacher (or admin sees all)
@lesson_plan_pages_bp.route('/lesson_plans')
def list_plans():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    # For now, we'll show all plans; later filter by teacher if needed
    # We need an API endpoint to fetch lesson plans. Since we don't have one yet,
    # we'll skip and show a message. We'll create the API later if needed.
    flash('Lesson plans list coming soon.', 'info')
    return redirect(url_for('main.index'))

@lesson_plan_pages_bp.route('/lesson_plan/create', methods=['GET', 'POST'])
def create_plan():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    teachers = fetch_teachers()
    subjects = fetch_subjects()
    classes = fetch_classes()
    if request.method == 'POST':
        data = {
            'teacher_id': request.form['teacher_id'],
            'subject_id': request.form['subject_id'],
            'class_id': request.form['class_id'],
            'topic': request.form['topic'],
            'sub_topic': request.form.get('sub_topic', ''),
            'date': request.form['date'],
            'duration': request.form.get('duration', ''),
            'objectives': request.form.get('objectives', ''),
            'materials': request.form.get('materials', ''),
            'teaching_steps': request.form.get('teaching_steps', ''),
            'assessment': request.form.get('assessment', ''),
            'reflection': request.form.get('reflection', '')
        }
        resp = requests.post(f'{API_BASE}/lesson_plans', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Lesson plan created.', 'success')
            return redirect(url_for('lesson_plans.list_plans'))
        else:
            flash('Error creating lesson plan.', 'danger')
    return render_template('lesson_plans/form.html',
                           teachers=teachers,
                           subjects=subjects,
                           classes=classes)


# Edit plan
@lesson_plan_pages_bp.route('/lesson_plan/<int:plan_id>/edit', methods=['GET', 'POST'])
def edit_plan(plan_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'teacher_id': request.form['teacher_id'],
            'subject_id': request.form['subject_id'],
            'class_id': request.form['class_id'],
            'topic': request.form['topic'],
            'sub_topic': request.form.get('sub_topic', ''),
            'date': request.form['date'],
            'duration': request.form.get('duration', ''),
            'objectives': request.form.get('objectives', ''),
            'materials': request.form.get('materials', ''),
            'teaching_steps': request.form.get('teaching_steps', ''),
            'assessment': request.form.get('assessment', ''),
            'reflection': request.form.get('reflection', '')
        }
        resp = requests.put(f'{API_BASE}/lesson_plans/{plan_id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Lesson plan updated.', 'success')
            return redirect(url_for('lesson_plans.list_plans'))
        else:
            flash('Error updating lesson plan.', 'danger')
    # GET
    resp = requests.get(f'{API_BASE}/lesson_plans/{plan_id}', headers=headers())
    if resp.status_code != 200:
        flash('Lesson plan not found.', 'danger')
        return redirect(url_for('lesson_plans.list_plans'))
    plan = resp.json()
    teachers = fetch_teachers()
    subjects = fetch_subjects()
    classes = fetch_classes()
    return render_template('lesson_plans/form.html', title='Edit Lesson Plan',
                           plan=plan, teachers=teachers, subjects=subjects, classes=classes)

# Delete plan
@lesson_plan_pages_bp.route('/lesson_plan/<int:plan_id>/delete', methods=['POST'])
def delete_plan(plan_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.delete(f'{API_BASE}/lesson_plans/{plan_id}', headers=headers())
    if resp.status_code == 200:
        flash('Lesson plan deleted.', 'success')
    else:
        flash('Error deleting lesson plan.', 'danger')
    return redirect(url_for('lesson_plans.list_plans'))

# PDF export
@lesson_plan_pages_bp.route('/lesson_plan/<int:plan_id>/pdf')
def plan_pdf(plan_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/lesson_plans/{plan_id}', headers=headers())
    if resp.status_code != 200:
        flash('Lesson plan not found.', 'danger')
        return redirect(url_for('lesson_plans.list_plans'))
    plan = resp.json()
    # Render a simple PDF template
    html = render_template('lesson_plans/pdf.html', plan=plan)
    pdf = HTML(string=html).write_pdf()
    response = make_response(pdf)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=lesson_plan_{plan_id}.pdf'
    return response
