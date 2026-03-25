from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Invoice, Payment, Expense, Student
from datetime import datetime, date
from sqlalchemy import func
from datetime import datetime, timedelta
from sqlalchemy import func, extract
from collections import defaultdict

finance_bp = Blueprint('finance_bp', __name__)

# Helper function to check role permissions
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

# Helper to check if student exists
def student_exists(student_id):
    return Student.query.get(student_id) is not None

# Helper to check if invoice exists
def invoice_exists(invoice_id):
    return Invoice.query.get(invoice_id) is not None

# ==================== INVOICE CRUD ====================

@finance_bp.route('/invoices', methods=['POST'])
@jwt_required()
def create_invoice():
    # Only admin, principal, proprietor, accountant
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    data = request.get_json()
    required_fields = ['student_id', 'amount', 'due_date']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400

    if not student_exists(data['student_id']):
        return jsonify({"error": "Student not found"}), 404

    try:
        due_date = datetime.strptime(data['due_date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date format, use YYYY-MM-DD"}), 400

    invoice = Invoice(
        student_id=data['student_id'],
        amount=data['amount'],
        due_date=due_date,
        status=data.get('status', 'pending'),
        description=data.get('description', '')
    )
    db.session.add(invoice)
    db.session.commit()
    return jsonify({
        "message": "Invoice created",
        "invoice": {
            "id": invoice.id,
            "student_id": invoice.student_id,
            "student_name": invoice.student.full_name() if invoice.student else None,
            "amount": str(invoice.amount),
            "due_date": invoice.due_date.isoformat(),
            "status": invoice.status,
            "description": invoice.description
        }
    }), 201

@finance_bp.route('/invoices', methods=['GET'])
@jwt_required()
def get_invoices():
    # Allow all authenticated users to view? We'll allow all for now.
    status = request.args.get('status')
    student_id = request.args.get('student_id', type=int)

    query = Invoice.query
    if status:
        query = query.filter_by(status=status)
    if student_id:
        query = query.filter_by(student_id=student_id)

    invoices = query.all()
    result = []
    for inv in invoices:
        result.append({
            "id": inv.id,
            "student_id": inv.student_id,
            "student_name": inv.student.full_name() if inv.student else None,
            "amount": str(inv.amount),
            "due_date": inv.due_date.isoformat(),
            "status": inv.status,
            "description": inv.description,
            "created_at": inv.created_at.isoformat() if inv.created_at else None
        })
    return jsonify(result), 200

@finance_bp.route('/invoices/<int:invoice_id>', methods=['GET'])
@jwt_required()
def get_invoice(invoice_id):
    invoice = Invoice.query.get(invoice_id)
    if not invoice:
        return jsonify({"error": "Invoice not found"}), 404
    return jsonify({
        "id": invoice.id,
        "student_id": invoice.student_id,
        "student_name": invoice.student.full_name() if invoice.student else None,
        "amount": str(invoice.amount),
        "due_date": invoice.due_date.isoformat(),
        "status": invoice.status,
        "description": invoice.description,
        "payments": [{
            "id": p.id,
            "amount_paid": str(p.amount_paid),
            "payment_date": p.payment_date.isoformat(),
            "method": p.method,
            "reference": p.reference
        } for p in invoice.payments]
    }), 200

@finance_bp.route('/invoices/<int:invoice_id>', methods=['PUT'])
@jwt_required()
def update_invoice(invoice_id):
    # Only admin, principal, proprietor, accountant
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized"}), 403

    invoice = Invoice.query.get(invoice_id)
    if not invoice:
        return jsonify({"error": "Invoice not found"}), 404

    data = request.get_json()
    updatable = ['amount', 'due_date', 'status', 'description', 'student_id']
    for field in updatable:
        if field in data:
            if field == 'due_date':
                try:
                    setattr(invoice, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                except ValueError:
                    return jsonify({"error": "Invalid date format"}), 400
            elif field == 'student_id' and not student_exists(data[field]):
                return jsonify({"error": "Student not found"}), 404
            else:
                setattr(invoice, field, data[field])
    db.session.commit()
    return jsonify({"message": "Invoice updated"}), 200

@finance_bp.route('/invoices/<int:invoice_id>', methods=['DELETE'])
@jwt_required()
def delete_invoice(invoice_id):
    # Only admin, principal, proprietor (maybe accountant also)
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    invoice = Invoice.query.get(invoice_id)
    if not invoice:
        return jsonify({"error": "Invoice not found"}), 404
    if invoice.payments.count() > 0:
        return jsonify({"error": "Cannot delete invoice with payments"}), 409
    db.session.delete(invoice)
    db.session.commit()
    return jsonify({"message": "Invoice deleted"}), 200

# ==================== PAYMENT CRUD ====================

@finance_bp.route('/payments', methods=['POST'])
@jwt_required()
def create_payment():
    # Only admin, principal, proprietor, accountant
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    required_fields = ['invoice_id', 'amount_paid', 'payment_date']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing {field}"}), 400

    if not invoice_exists(data['invoice_id']):
        return jsonify({"error": "Invoice not found"}), 404

    try:
        payment_date = datetime.strptime(data['payment_date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date"}), 400

    payment = Payment(
        invoice_id=data['invoice_id'],
        amount_paid=data['amount_paid'],
        payment_date=payment_date,
        method=data.get('method'),
        reference=data.get('reference')
    )
    db.session.add(payment)

    # Optionally update invoice status if fully paid
    invoice = Invoice.query.get(data['invoice_id'])
    total_paid = sum(p.amount_paid for p in invoice.payments) + data['amount_paid']
    if total_paid >= invoice.amount:
        invoice.status = 'paid'
    else:
        invoice.status = 'partial'

    db.session.commit()
    return jsonify({"message": "Payment recorded"}), 201

@finance_bp.route('/payments', methods=['GET'])
@jwt_required()
def get_payments():
    invoice_id = request.args.get('invoice_id', type=int)
    query = Payment.query
    if invoice_id:
        query = query.filter_by(invoice_id=invoice_id)
    payments = query.all()
    result = [{
        "id": p.id,
        "invoice_id": p.invoice_id,
        "amount_paid": str(p.amount_paid),
        "payment_date": p.payment_date.isoformat(),
        "method": p.method,
        "reference": p.reference
    } for p in payments]
    return jsonify(result), 200

@finance_bp.route('/payments/<int:payment_id>', methods=['DELETE'])
@jwt_required()
def delete_payment(payment_id):
    # Only admin, principal, proprietor (maybe accountant)
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    payment = Payment.query.get(payment_id)
    if not payment:
        return jsonify({"error": "Payment not found"}), 404
    db.session.delete(payment)
    # Recalculate invoice status
    invoice = payment.invoice
    if invoice:
        total_paid = sum(p.amount_paid for p in invoice.payments)
        if total_paid >= invoice.amount:
            invoice.status = 'paid'
        elif total_paid > 0:
            invoice.status = 'partial'
        else:
            invoice.status = 'pending'
        db.session.add(invoice)
    db.session.commit()
    return jsonify({"message": "Payment deleted"}), 200

# ==================== EXPENSE CRUD ====================

@finance_bp.route('/expenses', methods=['POST'])
@jwt_required()
def create_expense():
    # Only admin, principal, proprietor, accountant
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    required_fields = ['description', 'amount', 'date']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing {field}"}), 400

    try:
        exp_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date"}), 400

    expense = Expense(
        description=data['description'],
        amount=data['amount'],
        date=exp_date,
        category=data.get('category')
    )
    db.session.add(expense)
    db.session.commit()
    return jsonify({"message": "Expense created", "id": expense.id}), 201

@finance_bp.route('/expenses', methods=['GET'])
@jwt_required()
def get_expenses():
    category = request.args.get('category')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = Expense.query
    if category:
        query = query.filter_by(category=category)
    if start_date:
        try:
            s = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(Expense.date >= s)
        except ValueError:
            return jsonify({"error": "Invalid start_date"}), 400
    if end_date:
        try:
            e = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(Expense.date <= e)
        except ValueError:
            return jsonify({"error": "Invalid end_date"}), 400

    expenses = query.all()
    result = [{
        "id": e.id,
        "description": e.description,
        "amount": str(e.amount),
        "date": e.date.isoformat(),
        "category": e.category
    } for e in expenses]
    return jsonify(result), 200

@finance_bp.route('/expenses/<int:expense_id>', methods=['GET'])
@jwt_required()
def get_expense(expense_id):
    expense = Expense.query.get(expense_id)
    if not expense:
        return jsonify({"error": "Expense not found"}), 404
    return jsonify({
        "id": expense.id,
        "description": expense.description,
        "amount": str(expense.amount),
        "date": expense.date.isoformat(),
        "category": expense.category
    }), 200

@finance_bp.route('/expenses/<int:expense_id>', methods=['PUT'])
@jwt_required()
def update_expense(expense_id):
    # Only admin, principal, proprietor, accountant
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'accountant']):
        return jsonify({"error": "Unauthorized"}), 403

    expense = Expense.query.get(expense_id)
    if not expense:
        return jsonify({"error": "Expense not found"}), 404

    data = request.get_json()
    if 'description' in data:
        expense.description = data['description']
    if 'amount' in data:
        expense.amount = data['amount']
    if 'date' in data:
        try:
            expense.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({"error": "Invalid date"}), 400
    if 'category' in data:
        expense.category = data['category']
    db.session.commit()
    return jsonify({"message": "Expense updated"}), 200

@finance_bp.route('/expenses/<int:expense_id>', methods=['DELETE'])
@jwt_required()
def delete_expense(expense_id):
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    expense = Expense.query.get(expense_id)
    if not expense:
        return jsonify({"error": "Expense not found"}), 404
    db.session.delete(expense)
    db.session.commit()
    return jsonify({"message": "Expense deleted"}), 200

# ==================== SUMMARY ENDPOINTS ====================

@finance_bp.route('/summary', methods=['GET'])
@jwt_required()
def financial_summary():
    # All authenticated users can view summary
    # Total revenue (payments) for a period
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    # Payments total
    payments_query = db.session.query(func.sum(Payment.amount_paid))
    if start_date:
        try:
            s = datetime.strptime(start_date, '%Y-%m-%d').date()
            payments_query = payments_query.filter(Payment.payment_date >= s)
        except ValueError:
            return jsonify({"error": "Invalid start_date"}), 400
    if end_date:
        try:
            e = datetime.strptime(end_date, '%Y-%m-%d').date()
            payments_query = payments_query.filter(Payment.payment_date <= e)
        except ValueError:
            return jsonify({"error": "Invalid end_date"}), 400
    total_payments = payments_query.scalar() or 0

    # Expenses total
    expenses_query = db.session.query(func.sum(Expense.amount))
    if start_date:
        expenses_query = expenses_query.filter(Expense.date >= s)
    if end_date:
        expenses_query = expenses_query.filter(Expense.date <= e)
    total_expenses = expenses_query.scalar() or 0

    # Outstanding invoices (pending + partial)
    outstanding = db.session.query(func.sum(Invoice.amount)).filter(
        Invoice.status.in_(['pending', 'partial'])
    ).scalar() or 0

    # Counts
    pending_invoices = Invoice.query.filter_by(status='pending').count()
    paid_invoices = Invoice.query.filter_by(status='paid').count()

    return jsonify({
        "period": {
            "start_date": start_date,
            "end_date": end_date
        },
        "total_payments": str(total_payments),
        "total_expenses": str(total_expenses),
        "net_income": str(total_payments - total_expenses),
        "outstanding_invoices_total": str(outstanding),
        "pending_invoices_count": pending_invoices,
        "paid_invoices_count": paid_invoices
    }), 200

@finance_bp.route('/insights', methods=['GET'])
@jwt_required()
def financial_insights():
    # Get date ranges
    today = date.today()
    first_day_month = today.replace(day=1)
    last_month = first_day_month - timedelta(days=1)
    first_day_last_month = last_month.replace(day=1)

    # Current month payments
    current_payments = db.session.query(func.sum(Payment.amount_paid)).filter(
        Payment.payment_date >= first_day_month
    ).scalar() or 0

    # Last month payments
    last_payments = db.session.query(func.sum(Payment.amount_paid)).filter(
        Payment.payment_date >= first_day_last_month,
        Payment.payment_date < first_day_month
    ).scalar() or 0

    # Current month expenses
    current_expenses = db.session.query(func.sum(Expense.amount)).filter(
        Expense.date >= first_day_month
    ).scalar() or 0

    # Last month expenses
    last_expenses = db.session.query(func.sum(Expense.amount)).filter(
        Expense.date >= first_day_last_month,
        Expense.date < first_day_month
    ).scalar() or 0

    # Overdue invoices (due date < today, status not 'paid')
    overdue = db.session.query(func.count(Invoice.id), func.sum(Invoice.amount)).filter(
        Invoice.due_date < today,
        Invoice.status != 'paid'
    ).first()
    overdue_count = overdue[0] or 0
    overdue_amount = overdue[1] or 0

    # Upcoming invoices (due in next 7 days, not paid)
    next_week = today + timedelta(days=7)
    upcoming = db.session.query(func.count(Invoice.id), func.sum(Invoice.amount)).filter(
        Invoice.due_date >= today,
        Invoice.due_date <= next_week,
        Invoice.status != 'paid'
    ).first()
    upcoming_count = upcoming[0] or 0
    upcoming_amount = upcoming[1] or 0

    # Top expense categories this month
    top_categories = db.session.query(
        Expense.category, func.sum(Expense.amount).label('total')
    ).filter(
        Expense.date >= first_day_month
    ).group_by(Expense.category).order_by(func.sum(Expense.amount).desc()).limit(5).all()
    top_cats = [{'category': c or 'Other', 'total': str(t)} for c, t in top_categories]

    # Calculate percentage changes
    def pct_change(current, last):
        if last == 0:
            return 100 if current > 0 else 0
        return round((current - last) / last * 100, 1)

    # Anomaly detection: expense > 2*average of last 3 months
    three_months_ago = today - timedelta(days=90)
    avg_expense = db.session.query(func.avg(Expense.amount)).filter(
        Expense.date >= three_months_ago,
        Expense.date < first_day_month
    ).scalar() or 0
    high_expense_flag = current_expenses > avg_expense * 2 if avg_expense else False

    return jsonify({
        'current_month': {
            'payments': str(current_payments),
            'expenses': str(current_expenses),
        },
        'last_month': {
            'payments': str(last_payments),
            'expenses': str(last_expenses),
        },
        'changes': {
            'payments_pct': pct_change(current_payments, last_payments),
            'expenses_pct': pct_change(current_expenses, last_expenses),
        },
        'overdue': {
            'count': overdue_count,
            'amount': str(overdue_amount),
        },
        'upcoming': {
            'count': upcoming_count,
            'amount': str(upcoming_amount),
        },
        'top_categories': top_cats,
        'anomalies': {
            'high_expenses': high_expense_flag,
        }
    }), 200

@finance_bp.route('/profit-loss', methods=['GET'])
@jwt_required()
def profit_loss():
    # Only admin/principal/accountant
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor', 'accountant']:
        return jsonify({"error": "Unauthorized"}), 403

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    today = date.today()
    if not start_date:
        start_date = today.replace(day=1).isoformat()  # first day of month
    if not end_date:
        end_date = today.isoformat()

    try:
        sd = datetime.strptime(start_date, '%Y-%m-%d').date()
        ed = datetime.strptime(end_date, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date format"}), 400

    # Payments (income) in period
    payments = db.session.query(func.sum(Payment.amount_paid)).filter(
        Payment.payment_date >= sd,
        Payment.payment_date <= ed
    ).scalar() or 0

    # Expenses in period
    expenses = db.session.query(func.sum(Expense.amount)).filter(
        Expense.date >= sd,
        Expense.date <= ed
    ).scalar() or 0

    # Breakdown by expense category
    expense_cats = db.session.query(
        Expense.category, func.sum(Expense.amount).label('total')
    ).filter(
        Expense.date >= sd,
        Expense.date <= ed
    ).group_by(Expense.category).all()
    expense_breakdown = [{'category': c or 'Other', 'amount': str(t)} for c, t in expense_cats]

    # Breakdown by income type (invoice description)
    income_by_desc = db.session.query(
        Invoice.description, func.sum(Payment.amount_paid).label('total')
    ).join(Payment, Payment.invoice_id == Invoice.id).filter(
        Payment.payment_date >= sd,
        Payment.payment_date <= ed
    ).group_by(Invoice.description).all()
    income_breakdown = [{'description': d or 'Other', 'amount': str(t)} for d, t in income_by_desc]

    return jsonify({
        'period': {'start': start_date, 'end': end_date},
        'total_payments': str(payments),
        'total_expenses': str(expenses),
        'net_income': str(payments - expenses),
        'expense_breakdown': expense_breakdown,
        'income_breakdown': income_breakdown
    }), 200

@finance_bp.route('/balance-sheet', methods=['GET'])
@jwt_required()
def balance_sheet():
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor', 'accountant']:
        return jsonify({"error": "Unauthorized"}), 403

    # Assets: cash in bank (payments received minus expenses paid)
    total_payments = db.session.query(func.sum(Payment.amount_paid)).scalar() or 0
    total_expenses = db.session.query(func.sum(Expense.amount)).scalar() or 0
    cash = total_payments - total_expenses

    # Liabilities: unpaid invoices (outstanding)
    outstanding = db.session.query(func.sum(Invoice.amount)).filter(
        Invoice.status != 'paid'
    ).scalar() or 0

    # Equity: net assets minus liabilities
    equity = cash - outstanding  # simplified

    return jsonify({
        'assets': {'cash': str(cash)},
        'liabilities': {'outstanding_invoices': str(outstanding)},
        'equity': str(equity)
    }), 200

@finance_bp.route('/cash-flow', methods=['GET'])
@jwt_required()
def cash_flow():
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor', 'accountant']:
        return jsonify({"error": "Unauthorized"}), 403

    months = request.args.get('months', 6, type=int)
    data = []
    today = date.today()
    for i in range(months):
        month = today.replace(day=1) - timedelta(days=30*i)
        month_start = month.replace(day=1)
        next_month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
        month_end = next_month - timedelta(days=1)

        payments = db.session.query(func.sum(Payment.amount_paid)).filter(
            Payment.payment_date >= month_start,
            Payment.payment_date <= month_end
        ).scalar() or 0

        expenses = db.session.query(func.sum(Expense.amount)).filter(
            Expense.date >= month_start,
            Expense.date <= month_end
        ).scalar() or 0

        data.append({
            'month': month_start.strftime('%Y-%m'),
            'payments': str(payments),
            'expenses': str(expenses),
            'net': str(payments - expenses)
        })
    return jsonify(data[::-1]), 200  # reverse to get oldest first

@finance_bp.route('/proprietor/trends', methods=['GET'])
@jwt_required()
def proprietor_trends():
    # Only proprietor (and maybe admin) can access
    claims = get_jwt()
    if claims.get('role') not in ['proprietor', 'admin']:
        return jsonify({"error": "Unauthorized"}), 403

    # Get last 12 months of data
    today = date.today()
    data = []
    for i in range(12):
        month_start = (today.replace(day=1) - timedelta(days=30*i)).replace(day=1)
        next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
        month_end = next_month - timedelta(days=1)

        payments = db.session.query(func.sum(Payment.amount_paid)).filter(
            Payment.payment_date >= month_start,
            Payment.payment_date <= month_end
        ).scalar() or 0

        expenses = db.session.query(func.sum(Expense.amount)).filter(
            Expense.date >= month_start,
            Expense.date <= month_end
        ).scalar() or 0

        # New enrollments in that month (students whose enrollment_date falls in month)
        enrollments = Student.query.filter(
            Student.enrollment_date >= month_start,
            Student.enrollment_date <= month_end
        ).count()

        data.append({
            'month': month_start.strftime('%Y-%m'),
            'payments': float(payments),
            'expenses': float(expenses),
            'net': float(payments - expenses),
            'enrollments': enrollments
        })

    return jsonify(data[::-1]), 200  # reverse to get oldest first
