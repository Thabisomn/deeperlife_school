from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests
from datetime import datetime
from flask import make_response

try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False


finance_pages_bp = Blueprint('finance', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

# Helper to fetch students for dropdown
def fetch_students():
    resp = requests.get(f'{API_BASE}/students', headers=headers())
    return resp.json() if resp.status_code == 200 else []

# -------------------- INVOICES --------------------
@finance_pages_bp.route('/invoices')
def list_invoices():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/invoices', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load invoices', 'danger')
        return redirect(url_for('main.index'))
    invoices = resp.json()
    return render_template('finance/invoices/list.html', invoices=invoices)

@finance_pages_bp.route('/invoices/create', methods=['GET', 'POST'])
def create_invoice():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'student_id': request.form['student_id'],
            'amount': request.form['amount'],
            'due_date': request.form['due_date'],
            'description': request.form.get('description', ''),
            'status': request.form.get('status', 'pending')
        }
        resp = requests.post(f'{API_BASE}/invoices', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Invoice created', 'success')
            return redirect(url_for('finance.list_invoices'))
        else:
            flash('Error creating invoice', 'danger')
    students = fetch_students()
    return render_template('finance/invoices/form.html', title='Create Invoice', invoice={}, students=students)

@finance_pages_bp.route('/invoices/<int:invoice_id>')
def view_invoice(invoice_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/invoices/{invoice_id}', headers=headers())
    if resp.status_code != 200:
        flash('Invoice not found', 'danger')
        return redirect(url_for('finance.list_invoices'))
    invoice = resp.json()
    return render_template('finance/invoices/view.html', invoice=invoice)

@finance_pages_bp.route('/invoices/<int:invoice_id>/pdf')
def invoice_pdf(invoice_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/invoices/{invoice_id}', headers=headers())
    if resp.status_code != 200:
        flash('Invoice not found', 'danger')
        return redirect(url_for('finance.list_invoices'))
    invoice = resp.json()
    if WEASYPRINT_AVAILABLE:
        # Generate PDF with WeasyPrint
        html = render_template('finance/invoices/print.html', invoice=invoice, now=datetime.now)
        pdf = HTML(string=html).write_pdf()
        response = make_response(pdf)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'inline; filename=invoice_{invoice_id}.pdf'
        return response
    else:
        # Fallback: show print‑friendly HTML (user can use browser's Print → Save as PDF)
        return render_template('finance/invoices/print.html', invoice=invoice, now=datetime.now)


@finance_pages_bp.route('/invoices/<int:invoice_id>/edit', methods=['GET', 'POST'])
def edit_invoice(invoice_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'amount': request.form['amount'],
            'due_date': request.form['due_date'],
            'description': request.form.get('description', ''),
            'status': request.form['status']
        }
        resp = requests.put(f'{API_BASE}/invoices/{invoice_id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Invoice updated', 'success')
            return redirect(url_for('finance.view_invoice', invoice_id=invoice_id))
        else:
            flash('Error updating invoice', 'danger')
    resp = requests.get(f'{API_BASE}/invoices/{invoice_id}', headers=headers())
    if resp.status_code != 200:
        flash('Invoice not found', 'danger')
        return redirect(url_for('finance.list_invoices'))
    invoice = resp.json()
    return render_template('finance/invoices/form.html', title='Edit Invoice', invoice=invoice, students=[])

@finance_pages_bp.route('/invoices/<int:invoice_id>/delete', methods=['POST'])
def delete_invoice(invoice_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.delete(f'{API_BASE}/invoices/{invoice_id}', headers=headers())
    if resp.status_code == 200:
        flash('Invoice deleted', 'success')
    else:
        flash('Error deleting invoice', 'danger')
    return redirect(url_for('finance.list_invoices'))

# -------------------- PAYMENTS --------------------
@finance_pages_bp.route('/payments')
def list_payments():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/payments', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load payments', 'danger')
        return redirect(url_for('main.index'))
    payments = resp.json()
    return render_template('finance/payments/list.html', payments=payments)

@finance_pages_bp.route('/payments/create', methods=['GET', 'POST'])
def create_payment():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Need to fetch invoices for dropdown
    inv_resp = requests.get(f'{API_BASE}/invoices', headers=headers())
    invoices = inv_resp.json() if inv_resp.status_code == 200 else []
    if request.method == 'POST':
        data = {
            'invoice_id': request.form['invoice_id'],
            'amount_paid': request.form['amount_paid'],
            'payment_date': request.form['payment_date'],
            'method': request.form.get('method'),
            'reference': request.form.get('reference')
        }
        resp = requests.post(f'{API_BASE}/payments', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Payment recorded', 'success')
            return redirect(url_for('finance.list_payments'))
        else:
            flash('Error recording payment', 'danger')
    return render_template('finance/payments/form.html', title='Record Payment', invoices=invoices)

@finance_pages_bp.route('/payments/<int:payment_id>/delete', methods=['POST'])
def delete_payment(payment_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.delete(f'{API_BASE}/payments/{payment_id}', headers=headers())
    if resp.status_code == 200:
        flash('Payment deleted', 'success')
    else:
        flash('Error deleting payment', 'danger')
    return redirect(url_for('finance.list_payments'))

# -------------------- EXPENSES --------------------
@finance_pages_bp.route('/expenses')
def list_expenses():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/expenses', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load expenses', 'danger')
        return redirect(url_for('main.index'))
    expenses = resp.json()
    return render_template('finance/expenses/list.html', expenses=expenses)

@finance_pages_bp.route('/expenses/create', methods=['GET', 'POST'])
def create_expense():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'description': request.form['description'],
            'amount': request.form['amount'],
            'date': request.form['date'],
            'category': request.form.get('category')
        }
        resp = requests.post(f'{API_BASE}/expenses', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Expense recorded', 'success')
            return redirect(url_for('finance.list_expenses'))
        else:
            flash('Error recording expense', 'danger')
    return render_template('finance/expenses/form.html', title='Add Expense', expense={})

@finance_pages_bp.route('/expenses/<int:expense_id>/edit', methods=['GET', 'POST'])
def edit_expense(expense_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    if request.method == 'POST':
        data = {
            'description': request.form['description'],
            'amount': request.form['amount'],
            'date': request.form['date'],
            'category': request.form.get('category')
        }
        resp = requests.put(f'{API_BASE}/expenses/{expense_id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Expense updated', 'success')
            return redirect(url_for('finance.list_expenses'))
        else:
            flash('Error updating expense', 'danger')
    resp = requests.get(f'{API_BASE}/expenses/{expense_id}', headers=headers())
    if resp.status_code != 200:
        flash('Expense not found', 'danger')
        return redirect(url_for('finance.list_expenses'))
    expense = resp.json()
    return render_template('finance/expenses/form.html', title='Edit Expense', expense=expense)

@finance_pages_bp.route('/expenses/<int:expense_id>/delete', methods=['POST'])
def delete_expense(expense_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.delete(f'{API_BASE}/expenses/{expense_id}', headers=headers())
    if resp.status_code == 200:
        flash('Expense deleted', 'success')
    else:
        flash('Error deleting expense', 'danger')
    return redirect(url_for('finance.list_expenses'))

# -------------------- SUMMARY --------------------
@finance_pages_bp.route('/finance/summary')
def summary():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/summary', headers=headers())
    if resp.status_code != 200:
        flash('Failed to load summary', 'danger')
        return redirect(url_for('main.index'))
    summary = resp.json()
    return render_template('finance/summary.html', summary=summary)

@finance_pages_bp.route('/defaulters')
def defaulters():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor', 'accountant']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    return render_template('finance/defaulters.html')

@finance_pages_bp.route('/finance/reports')
def reports():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor', 'accountant']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    today = datetime.now()
    return render_template('finance/reports.html', now=today)
