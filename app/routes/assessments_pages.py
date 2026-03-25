from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests

assessments_pages_bp = Blueprint('assessments', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@assessments_pages_bp.route('/assessments')
def list_assessments():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Fetch all assessments (optionally filter by subject/term via query string)
    term = request.args.get('term')
    subject_id = request.args.get('subject_id', type=int)
    url = f'{API_BASE}/assessments'
    params = {}
    if term:
        params['term'] = term
    if subject_id:
        params['subject_id'] = subject_id
    resp = requests.get(url, params=params, headers=headers())
    assessments = resp.json() if resp.status_code == 200 else []
    # Also fetch subjects for filter dropdown
    subj_resp = requests.get(f'{API_BASE}/subjects', headers=headers())
    subjects = subj_resp.json() if subj_resp.status_code == 200 else []
    return render_template('assessments/list.html', assessments=assessments, subjects=subjects, term=term, subject_id=subject_id)

@assessments_pages_bp.route('/assessments/create', methods=['GET', 'POST'])
def create_assessment():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Fetch subjects for dropdown
    subj_resp = requests.get(f'{API_BASE}/subjects', headers=headers())
    subjects = subj_resp.json() if subj_resp.status_code == 200 else []

    if request.method == 'POST':
        data = {
            'name': request.form['name'],
            'subject_id': request.form['subject_id'],
            'date': request.form['date'],
            'max_score': request.form['max_score'],
            'term': request.form['term'],
            'academic_year': request.form.get('academic_year', '2025-2026')
        }
        resp = requests.post(f'{API_BASE}/assessments', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Assessment created.', 'success')
            return redirect(url_for('assessments.list_assessments'))
        else:
            flash('Error creating assessment.', 'danger')
    return render_template('assessments/form.html', title='Create Assessment', assessment={}, subjects=subjects)

@assessments_pages_bp.route('/assessments/<int:assessment_id>/edit', methods=['GET', 'POST'])
def edit_assessment(assessment_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'name': request.form['name'],
            'subject_id': request.form['subject_id'],
            'date': request.form['date'],
            'max_score': request.form['max_score'],
            'term': request.form['term'],
            'academic_year': request.form.get('academic_year', '2025-2026')
        }
        resp = requests.put(f'{API_BASE}/assessments/{assessment_id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Assessment updated.', 'success')
            return redirect(url_for('assessments.list_assessments'))
        else:
            flash('Error updating assessment.', 'danger')
    # GET: fetch existing data
    resp = requests.get(f'{API_BASE}/assessments/{assessment_id}', headers=headers())
    if resp.status_code != 200:
        flash('Assessment not found.', 'danger')
        return redirect(url_for('assessments.list_assessments'))
    assessment = resp.json()
    subj_resp = requests.get(f'{API_BASE}/subjects', headers=headers())
    subjects = subj_resp.json() if subj_resp.status_code == 200 else []
    return render_template('assessments/form.html', title='Edit Assessment', assessment=assessment, subjects=subjects)

@assessments_pages_bp.route('/assessments/<int:assessment_id>/delete', methods=['POST'])
def delete_assessment(assessment_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.delete(f'{API_BASE}/assessments/{assessment_id}', headers=headers())
    if resp.status_code == 200:
        flash('Assessment deleted.', 'success')
    else:
        flash('Error deleting assessment.', 'danger')
    return redirect(url_for('assessments.list_assessments'))
