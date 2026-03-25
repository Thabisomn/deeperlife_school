from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Student, Grade, Assessment, StudentAttendance, StudentRisk, Class, Invoice, Payment
from datetime import datetime, timedelta
from sqlalchemy import func, extract

analytics_bp = Blueprint('analytics_bp', __name__)

def is_admin():
    claims = get_jwt()
    return claims.get('role') in ['admin', 'principal', 'proprietor']

@analytics_bp.route('/analytics/performance', methods=['GET'])
@jwt_required()
def performance_chart():
    if not is_admin():
        return jsonify({"error": "Unauthorized"}), 403
    # Get performance per class (average grade percentage)
    classes = Class.query.all()
    labels = []
    data = []
    for cls in classes:
        # Get all students in this class
        students = cls.students.all()
        if not students:
            continue
        # Get latest grades for these students (maybe average of all assessments in current term)
        # For simplicity, we'll use the most recent term's average
        latest_term = db.session.query(Assessment.term).order_by(Assessment.id.desc()).first()
        if latest_term:
            term = latest_term[0]
        else:
            term = 'Term 1'
        avg_grade = db.session.query(func.avg(Grade.score / Assessment.max_score * 100)).join(Assessment).filter(
            Grade.student_id.in_([s.id for s in students]),
            Assessment.term == term
        ).scalar()
        if avg_grade:
            labels.append(cls.name)
            data.append(round(avg_grade, 1))
    return jsonify(labels=labels, data=data)

@analytics_bp.route('/analytics/attendance', methods=['GET'])
@jwt_required()
def attendance_chart():
    if not is_admin():
        return jsonify({"error": "Unauthorized"}), 403
    # Attendance rate per class
    classes = Class.query.all()
    labels = []
    data = []
    for cls in classes:
        students = cls.students.all()
        if not students:
            continue
        # Get attendance records for these students in current month (or term)
        # For simplicity, we'll get overall attendance rate from all records
        total_records = StudentAttendance.query.filter(StudentAttendance.student_id.in_([s.id for s in students])).count()
        if total_records == 0:
            continue
        present = StudentAttendance.query.filter(
            StudentAttendance.student_id.in_([s.id for s in students]),
            StudentAttendance.status.in_(['present', 'late'])
        ).count()
        rate = present / total_records * 100
        labels.append(cls.name)
        data.append(round(rate, 1))
    return jsonify(labels=labels, data=data)

@analytics_bp.route('/analytics/risk-distribution', methods=['GET'])
@jwt_required()
def risk_distribution():
    if not is_admin():
        return jsonify({"error": "Unauthorized"}), 403
    # Count students by risk level for current term
    term = request.args.get('term', 'Term 1')
    year = request.args.get('year', '2025-2026')
    low = StudentRisk.query.filter_by(term=term, academic_year=year, risk_level='Low').count()
    medium = StudentRisk.query.filter_by(term=term, academic_year=year, risk_level='Medium').count()
    high = StudentRisk.query.filter_by(term=term, academic_year=year, risk_level='High').count()
    return jsonify(labels=['Low', 'Medium', 'High'], data=[low, medium, high])

@analytics_bp.route('/analytics/financial', methods=['GET'])
@jwt_required()
def financial_chart():
    if not is_admin():
        return jsonify({"error": "Unauthorized"}), 403
    # Monthly income vs expenses for last 6 months
    today = datetime.today()
    labels = []
    income_data = []
    expense_data = []
    for i in range(5, -1, -1):
        month = today.month - i
        year = today.year
        if month <= 0:
            month += 12
            year -= 1
        month_str = datetime(year, month, 1).strftime('%b %Y')
        labels.append(month_str)
        # Income from payments in that month
        income = db.session.query(func.sum(Payment.amount_paid)).filter(
            extract('month', Payment.payment_date) == month,
            extract('year', Payment.payment_date) == year
        ).scalar() or 0
        # Expenses in that month
        expense = db.session.query(func.sum(Expense.amount)).filter(
            extract('month', Expense.date) == month,
            extract('year', Expense.date) == year
        ).scalar() or 0
        income_data.append(float(income))
        expense_data.append(float(expense))
    return jsonify(labels=labels, income=income_data, expenses=expense_data)
