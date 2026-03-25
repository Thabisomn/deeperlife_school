from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests

grades_pages_bp = Blueprint('grades_view', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@grades_pages_bp.route('/grades')
def list_grades():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    student_id = request.args.get('student_id', type=int)
    assessment_id = request.args.get('assessment_id', type=int)
    url = f'{API_BASE}/grades'
    params = {}
    if student_id:
        params['student_id'] = student_id
    if assessment_id:
        params['assessment_id'] = assessment_id
    resp = requests.get(url, params=params, headers=headers())
    grades = resp.json() if resp.status_code == 200 else []
    # Fetch students and assessments for filter dropdowns
    students_resp = requests.get(f'{API_BASE}/students', headers=headers())
    students = students_resp.json() if students_resp.status_code == 200 else []
    assessments_resp = requests.get(f'{API_BASE}/assessments', headers=headers())
    assessments = assessments_resp.json() if assessments_resp.status_code == 200 else []
    return render_template('grades/list.html', grades=grades, students=students, assessments=assessments,
                           selected_student=student_id, selected_assessment=assessment_id)
