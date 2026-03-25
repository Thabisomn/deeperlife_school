from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import StudentRisk, Student
from app.utils.risk import calculate_risk
from datetime import datetime

risk_bp = Blueprint('risk_bp', __name__)

@risk_bp.route('/risk/update/<int:student_id>', methods=['POST'])
@jwt_required()
def update_student_risk(student_id):
    # Only admin, principal, proprietor, or teacher of that student
    # (simplified: require admin for now)
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor']:
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    term = data.get('term')
    academic_year = data.get('academic_year')
    if not term or not academic_year:
        return jsonify({"error": "Missing term or academic_year"}), 400

    score, level, factors = calculate_risk(student_id, term, academic_year)
    if score is None:
        return jsonify({"error": "Student not found"}), 404

    # Store or update
    risk = StudentRisk.query.filter_by(
        student_id=student_id,
        term=term,
        academic_year=academic_year
    ).first()
    if risk:
        risk.risk_score = score
        risk.risk_level = level
        risk.factors = factors
    else:
        risk = StudentRisk(
            student_id=student_id,
            term=term,
            academic_year=academic_year,
            risk_score=score,
            risk_level=level,
            factors=factors
        )
        db.session.add(risk)
    db.session.commit()
    return jsonify({"message": "Risk updated", "risk_level": level}), 200

    # Background and health information
    medical_conditions = db.Column(db.Text, nullable=True)        # e.g., asthma, allergies
    disabilities = db.Column(db.Text, nullable=True)              # e.g., visual impairment, hearing impairment
    learning_difficulties = db.Column(db.Text, nullable=True)     # e.g., dyslexia, ADHD
    socio_economic_status = db.Column(db.String(50), nullable=True)  # e.g., Low, Medium, High (optional)
    special_education_needs = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text, nullable=True)                     # general notes for teachers

@risk_bp.route('/risk/student/<int:student_id>', methods=['GET'])
@jwt_required()
def get_student_risk(student_id):
    term = request.args.get('term')
    year = request.args.get('academic_year')
    if not term or not year:
        return jsonify({"error": "Missing term or academic_year"}), 400
    risk = StudentRisk.query.filter_by(
        student_id=student_id,
        term=term,
        academic_year=year
    ).first()
    if not risk:
        return jsonify({"error": "No risk data for this student"}), 404
    return jsonify({
        "risk_level": risk.risk_level,
        "risk_score": risk.risk_score,
        "factors": risk.factors
    }), 200

@risk_bp.route('/risk/high-risk', methods=['GET'])
@jwt_required()
def list_high_risk():
    # Only admins/principals
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor']:
        return jsonify({"error": "Unauthorized"}), 403
    term = request.args.get('term')
    year = request.args.get('academic_year')
    if not term or not year:
        return jsonify({"error": "Missing term or academic_year"}), 400
    risks = StudentRisk.query.filter_by(
        term=term,
        academic_year=year,
        risk_level='High'
    ).all()
    result = []
    for r in risks:
        result.append({
            "student_id": r.student_id,
            "student_name": r.student.full_name(),
            "risk_score": r.risk_score,
            "factors": r.factors
        })

@risk_bp.route('/risk/update-all', methods=['POST'])
@jwt_required()
def update_all_risks():
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor']:
        return jsonify({"error": "Unauthorized"}), 403
    data = request.get_json()
    term = data.get('term')
    academic_year = data.get('academic_year')
    if not term or not academic_year:
        return jsonify({"error": "Missing term or academic_year"}), 400
    students = Student.query.all()
    count = 0
    for s in students:
        score, level, factors = calculate_risk(s.id, term, academic_year)
        if score is not None:
            risk = StudentRisk.query.filter_by(
                student_id=s.id,
                term=term,
                academic_year=academic_year
            ).first()
            if risk:
                risk.risk_score = score
                risk.risk_level = level
                risk.factors = factors
            else:
                risk = StudentRisk(
                    student_id=s.id,
                    term=term,
                    academic_year=academic_year,
                    risk_score=score,
                    risk_level=level,
                    factors=factors
                )
                db.session.add(risk)
            count += 1
    db.session.commit()
    return jsonify({"message": f"Updated {count} students."}), 200
