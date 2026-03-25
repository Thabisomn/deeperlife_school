from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests

comment_pages_bp = Blueprint('comments', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@comment_pages_bp.route('/students/<int:student_id>/comment', methods=['GET', 'POST'])
def edit_comment(student_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    term = request.args.get('term', 'Term 1')
    year = request.args.get('year', '2025-2026')
    if request.method == 'POST':
        comment = request.form.get('comment')
        data = {
            'student_id': student_id,
            'term': term,
            'academic_year': year,
            'comment': comment
        }
        resp = requests.post(f'{API_BASE}/comments', json=data, headers=headers())
        if resp.status_code in [200, 201]:
            flash('Comment saved', 'success')
            return redirect(url_for('students.view', id=student_id))
        else:
            flash('Error saving comment', 'danger')
    # GET: fetch existing comment
    resp = requests.get(f'{API_BASE}/comments/{student_id}', headers=headers())
    comments = resp.json() if resp.status_code == 200 else []
    current_comment = next((c for c in comments if c['term'] == term and c['academic_year'] == year), None)
    return render_template('students/comment.html', student_id=student_id, term=term, year=year, comment=current_comment)
