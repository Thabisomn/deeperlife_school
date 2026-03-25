from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Payment, Expense, Student
from datetime import datetime, timedelta
from sqlalchemy import func, extract

proprietor_api_bp = Blueprint('proprietor_api_bp', __name__)

def is_proprietor():
    claims = get_jwt()
    return claims.get('role') == 'proprietor'

@proprietor_api_bp.route('/proprietor/trends', methods=['GET'])
@jwt_required()
def trends():
    if not is_proprietor():
        return jsonify({'error': 'Unauthorized'}), 403

    # Last 12 months
    end = datetime.now().date()
    start = end - timedelta(days=365)

    # Monthly payments
    payments = db.session.query(
        extract('year', Payment.payment_date).label('year'),
        extract('month', Payment.payment_date).label('month'),
        func.sum(Payment.amount_paid).label('total')
    ).filter(Payment.payment_date >= start).group_by('year', 'month').order_by('year', 'month').all()

    payments_by_month = {}
    for p in payments:
        key = f"{int(p.year)}-{int(p.month):02d}"
        payments_by_month[key] = float(p.total)

    # Monthly expenses
    expenses = db.session.query(
        extract('year', Expense.date).label('year'),
        extract('month', Expense.date).label('month'),
        func.sum(Expense.amount).label('total')
    ).filter(Expense.date >= start).group_by('year', 'month').order_by('year', 'month').all()

    expenses_by_month = {}
    for e in expenses:
        key = f"{int(e.year)}-{int(e.month):02d}"
        expenses_by_month[key] = float(e.total)

    # Monthly enrollment (students joining each month)
    enrollments = db.session.query(
        extract('year', Student.enrollment_date).label('year'),
        extract('month', Student.enrollment_date).label('month'),
        func.count(Student.id).label('count')
    ).filter(Student.enrollment_date >= start).group_by('year', 'month').order_by('year', 'month').all()

    enrollments_by_month = {}
    for e in enrollments:
        key = f"{int(e.year)}-{int(e.month):02d}"
        enrollments_by_month[key] = e.count

    # Generate list of months from start to now
    months = []
    current = start.replace(day=1)
    while current <= end:
        key = current.strftime('%Y-%m')
        months.append({
            'month': key,
            'payments': payments_by_month.get(key, 0),
            'expenses': expenses_by_month.get(key, 0),
            'net': payments_by_month.get(key, 0) - expenses_by_month.get(key, 0),
            'enrollments': enrollments_by_month.get(key, 0)
        })
        # next month
        current = (current.replace(day=28) + timedelta(days=4)).replace(day=1)

    # Year-over-year totals
    this_year = end.year
    last_year = this_year - 1

    def year_total(model, date_field, year):
        start_y = datetime(year, 1, 1).date()
        end_y = datetime(year, 12, 31).date()
        if model == Payment:
            return db.session.query(func.sum(Payment.amount_paid)).filter(Payment.payment_date.between(start_y, end_y)).scalar() or 0
        elif model == Expense:
            return db.session.query(func.sum(Expense.amount)).filter(Expense.date.between(start_y, end_y)).scalar() or 0
        elif model == Student:
            return db.session.query(func.count(Student.id)).filter(Student.enrollment_date.between(start_y, end_y)).scalar() or 0
        return 0

    yoy = {
        'payments': {
            'this_year': float(year_total(Payment, 'payment_date', this_year)),
            'last_year': float(year_total(Payment, 'payment_date', last_year))
        },
        'expenses': {
            'this_year': float(year_total(Expense, 'date', this_year)),
            'last_year': float(year_total(Expense, 'date', last_year))
        },
        'enrollments': {
            'this_year': year_total(Student, 'enrollment_date', this_year),
            'last_year': year_total(Student, 'enrollment_date', last_year)
        }
    }

    return jsonify({'months': months, 'yoy': yoy})
