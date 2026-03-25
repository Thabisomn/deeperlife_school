from flask import Blueprint, render_template, session, redirect, url_for, flash
import requests
from datetime import datetime, timedelta
from app.models import SchoolSettings

teacher_pages_bp = Blueprint('teacher', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

def get_current_week_number(term_start):
    today = datetime.now().date()
    days_diff = (today - term_start).days
    if days_diff < 0:
        return None
    return (days_diff // 7) + 1

@teacher_pages_bp.route('/teacher/calendar')
def calendar():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') != 'teacher':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Get teacher's staff ID
    staff_resp = requests.get(f'{API_BASE}/staff/me', headers=headers())
    if staff_resp.status_code != 200:
        flash('Staff record not found.', 'danger')
        return redirect(url_for('main.index'))
    staff = staff_resp.json()
    teacher_id = staff['id']

    # Fetch all classes where teacher is involved
    classes_resp = requests.get(f'{API_BASE}/classes/teacher/{teacher_id}/with-subjects', headers=headers())
    classes = classes_resp.json() if classes_resp.status_code == 200 else []

    # Fetch assessments for those classes
    events = []
    for cls in classes:
        # Get subjects for this class (to later get assessments)
        subjects_resp = requests.get(f'{API_BASE}/subjects?class_id={cls["id"]}', headers=headers())
        if subjects_resp.status_code == 200:
            for subj in subjects_resp.json():
                assessments_resp = requests.get(f'{API_BASE}/assessments?subject_id={subj["id"]}', headers=headers())
                if assessments_resp.status_code == 200:
                    for ass in assessments_resp.json():
                        events.append({
                            'title': f'{cls["name"]} – {ass["name"]}',
                            'start': ass['date'],
                            'url': f'/grades/class/{cls["id"]}?assessment_id={ass["id"]}'  # link to grade entry
                        })

    # Get duty roster for current term
    settings = SchoolSettings.query.first()
    if settings and settings.term_start_date:
        term_start = settings.term_start_date
        # Fetch all rosters
        rosters_resp = requests.get(f'{API_BASE}/duty_roster', headers=headers())
        if rosters_resp.status_code == 200:
            for roster in rosters_resp.json():
                week_num = roster['week_number']
                # Calculate start date of that week
                week_start = term_start + timedelta(days=(week_num-1)*7)
                week_end = week_start + timedelta(days=6)
                # Add a multi‑day event for the duty week
                events.append({
                    'title': f'Duty Week {week_num}',
                    'start': week_start.isoformat(),
                    'end': (week_end + timedelta(days=1)).isoformat(),  # FullCalendar end is exclusive
                    'color': '#ffc107',
                    'textColor': '#000',
                    'url': '/duty_roster'
                })

    return render_template('teacher/calendar.html', events=events)
