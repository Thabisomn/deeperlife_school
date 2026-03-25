from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests

grade_pages_bp = Blueprint('grades', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@grade_pages_bp.route('/grades/class/<int:class_id>', methods=['GET', 'POST'])
def class_grades(class_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))

    # Fetch class info
    class_resp = requests.get(f'{API_BASE}/classes/{class_id}', headers=headers())
    if class_resp.status_code != 200:
        flash('Class not found', 'danger')
        return redirect(url_for('main.index'))
    class_obj = class_resp.json()

    # Fetch students in this class
    students_resp = requests.get(f'{API_BASE}/students?class_id={class_id}', headers=headers())
    students = students_resp.json() if students_resp.status_code == 200 else []

    # Fetch subjects for this class
    subjects_resp = requests.get(f'{API_BASE}/subjects?class_id={class_id}', headers=headers())
    subjects = subjects_resp.json() if subjects_resp.status_code == 200 else []

    # Collect all assessments for those subjects
    assessments = []
    for subj in subjects:
        ass_resp = requests.get(f'{API_BASE}/assessments?subject_id={subj["id"]}', headers=headers())
        if ass_resp.status_code == 200:
            for ass in ass_resp.json():
                ass['subject_name'] = subj['name']
                assessments.append(ass)

    if request.method == 'POST':
        assessment_id = request.form.get('assessment_id')
        if not assessment_id:
            flash('Please select an assessment', 'danger')
            return redirect(url_for('grades.class_grades', class_id=class_id))

        success_count = 0
        for student in students:
            score = request.form.get(f'score_{student["id"]}')
            if score and score.strip():
                data = {
                    'student_id': student['id'],
                    'assessment_id': int(assessment_id),
                    'score': float(score),
                    'remarks': request.form.get(f'remarks_{student["id"]}', '')
                }
                grade_resp = requests.post(f'{API_BASE}/grades', json=data, headers=headers())
                if grade_resp.status_code == 201:
                    success_count += 1
                else:
                    flash(f'Error for {student["full_name"]}: {grade_resp.text}', 'danger')
        if success_count > 0:
            flash(f'Grades saved for {success_count} students', 'success')
        return redirect(url_for('grades.class_grades', class_id=class_id))

    return render_template('grades/class_grades.html',
                           class_obj=class_obj,
                           students=students,
                           assessments=assessments)
