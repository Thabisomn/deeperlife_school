from flask import Blueprint, render_template, session, redirect, url_for, flash
import requests

student_analysis_bp = Blueprint('student_analysis', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@student_analysis_bp.route('/student-analysis')
def analyze():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Allow teachers, admin, principal, proprietor
    if session.get('user_role') not in ['admin', 'principal', 'proprietor', 'teacher']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    return render_template('student_analysis.html')
