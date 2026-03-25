from flask import Blueprint, render_template, session, redirect, url_for, flash
import requests

proprietor_pages_bp = Blueprint('proprietor', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

@proprietor_pages_bp.route('/proprietor/dashboard')
def dashboard():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if session.get('user_role') != 'proprietor':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Fetch aggregated data from existing APIs
    students_resp = requests.get(f'{API_BASE}/students', headers=headers())
    total_students = len(students_resp.json()) if students_resp.status_code == 200 else 0

    staff_resp = requests.get(f'{API_BASE}/staff', headers=headers())
    total_staff = len(staff_resp.json()) if staff_resp.status_code == 200 else 0

    summary_resp = requests.get(f'{API_BASE}/summary', headers=headers())
    if summary_resp.status_code == 200:
        summary = summary_resp.json()
        total_payments = float(summary.get('total_payments', 0))
        total_expenses = float(summary.get('total_expenses', 0))
        net_income = float(summary.get('net_income', 0))
        pending_fees = float(summary.get('outstanding_invoices_total', 0))
    else:
        total_payments = total_expenses = net_income = pending_fees = 0

    # At‑risk students (high risk)
    risk_resp = requests.get(f'{API_BASE}/risk/all-risk', headers=headers())
    high_risk = 0
    if risk_resp.status_code == 200:
        students = risk_resp.json()
        high_risk = sum(1 for s in students if s.get('risk_level') == 'High')

    return render_template('proprietor/dashboard.html',
                           total_students=total_students,
                           total_staff=total_staff,
                           total_payments=total_payments,
                           total_expenses=total_expenses,
                           net_income=net_income,
                           pending_fees=pending_fees,
                           high_risk=high_risk)
