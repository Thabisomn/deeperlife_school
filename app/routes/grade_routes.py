from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Grade, Student, Assessment
from datetime import datetime
from app.utils.email import send_email

grade_bp = Blueprint('grade_bp', __name__)

# Helper function to check role permissions
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

# Helper to check if student exists
def student_exists(student_id):
    return Student.query.get(student_id) is not None

# Helper to check if assessment exists
def assessment_exists(assessment_id):
    return Assessment.query.get(assessment_id) is not None

# Helper to check if a grade already exists for this student and assessment
def grade_exists(student_id, assessment_id):
    return Grade.query.filter_by(student_id=student_id, assessment_id=assessment_id).first() is not None

# CREATE: Add a new grade
@grade_bp.route('/grades', methods=['POST'])
@jwt_required()
def create_grade():
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    data = request.get_json()
    required_fields = ['student_id', 'assessment_id', 'score']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400

    student_id = data['student_id']
    assessment_id = data['assessment_id']

    if not student_exists(student_id):
        return jsonify({"error": "Student not found"}), 404
    if not assessment_exists(assessment_id):
        return jsonify({"error": "Assessment not found"}), 404
    if grade_exists(student_id, assessment_id):
        return jsonify({"error": "Grade already exists for this student and assessment. Use PUT to update."}), 409

    assessment = Assessment.query.get(assessment_id)
    score = data['score']
    if score < 0 or score > assessment.max_score:
        return jsonify({"error": f"Score must be between 0 and {assessment.max_score}"}), 400

    grade = Grade(
        student_id=student_id,
        assessment_id=assessment_id,
        score=score,
        remarks=data.get('remarks')
    )
    db.session.add(grade)
    db.session.commit()

    # Send email notifications
    student = Student.query.get(student_id)
    if student:
        if student.user_id:
            user = User.query.get(student.user_id)
            if user and user.email:
                send_email(
                    subject="New Grade Added",
                    recipient=user.email,
                    body=f"Hello {student.full_name()},\n\nA new grade has been recorded:\n"
                         f"Subject: {assessment.subject.name}\n"
                         f"Assessment: {assessment.name}\n"
                         f"Score: {score}/{assessment.max_score}\n"
                         f"Term: {assessment.term} {assessment.academic_year}\n\n"
                         f"Log in to view details."
                )
        if student.parent_id:
            parent = User.query.get(student.parent_id)
            if parent and parent.email:
                send_email(
                    subject=f"Grade Update for {student.full_name()}",
                    recipient=parent.email,
                    body=f"Hello,\n\nA new grade has been recorded for {student.full_name()}:\n"
                         f"Subject: {assessment.subject.name}\n"
                         f"Assessment: {assessment.name}\n"
                         f"Score: {score}/{assessment.max_score}\n"
                         f"Term: {assessment.term} {assessment.academic_year}\n\n"
                         f"Log in to the parent portal to view more."
                ),

    return jsonify({
        "message": "Grade created successfully",
        "grade": {
            "id": grade.id,
            "student_id": grade.student_id,
            "student_name": grade.student.full_name() if grade.student else None,
            "assessment_id": grade.assessment_id,
            "assessment_name": grade.assessment.name if grade.assessment else None,
            "score": str(grade.score),
            "remarks": grade.remarks,
            "created_at": grade.created_at.isoformat() if grade.created_at else None
        }
    }), 201

# READ: Get all grades (with optional filters)
@grade_bp.route('/grades', methods=['GET'])
@jwt_required()
def get_grades():
    student_id = request.args.get('student_id', type=int)
    assessment_id = request.args.get('assessment_id', type=int)
    
    query = Grade.query
    if student_id:
        query = query.filter_by(student_id=student_id)
    if assessment_id:
        query = query.filter_by(assessment_id=assessment_id)
    
    grades = query.all()
    result = []
    for g in grades:
        result.append({
            "id": g.id,
            "student_id": g.student_id,
            "student_name": g.student.full_name() if g.student else None,
            "assessment_id": g.assessment_id,
            "assessment_name": g.assessment.name if g.assessment else None,
            "score": str(g.score),
            "remarks": g.remarks,
            "created_at": g.created_at.isoformat() if g.created_at else None
        })
    return jsonify(result), 200

# READ: Get a single grade by ID
@grade_bp.route('/grades/<int:grade_id>', methods=['GET'])
@jwt_required()
def get_grade(grade_id):
    grade = Grade.query.get(grade_id)
    if not grade:
        return jsonify({"error": "Grade not found"}), 404
    
    return jsonify({
        "id": grade.id,
        "student_id": grade.student_id,
        "student_name": grade.student.full_name() if grade.student else None,
        "assessment_id": grade.assessment_id,
        "assessment_name": grade.assessment.name if grade.assessment else None,
        "score": str(grade.score),
        "remarks": grade.remarks,
        "created_at": grade.created_at.isoformat() if grade.created_at else None,
        "updated_at": grade.updated_at.isoformat() if grade.updated_at else None
    }), 200

# UPDATE: Modify a grade
@grade_bp.route('/grades/<int:grade_id>', methods=['PUT'])
@jwt_required()
def update_grade(grade_id):
    # Only admin, principal, proprietor, teacher
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    grade = Grade.query.get(grade_id)
    if not grade:
        return jsonify({"error": "Grade not found"}), 404
    
    data = request.get_json()
    
    # Update fields if provided
    if 'score' in data:
        # Validate against assessment's max_score
        new_score = data['score']
        if new_score < 0 or new_score > grade.assessment.max_score:
            return jsonify({"error": f"Score must be between 0 and {grade.assessment.max_score}"}), 400
        grade.score = new_score
    if 'remarks' in data:
        grade.remarks = data['remarks']
    
    db.session.commit()
    
    return jsonify({"message": "Grade updated successfully"}), 200

# DELETE: Remove a grade
@grade_bp.route('/grades/<int:grade_id>', methods=['DELETE'])
@jwt_required()
def delete_grade(grade_id):
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    grade = Grade.query.get(grade_id)
    if not grade:
        return jsonify({"error": "Grade not found"}), 404
    
    db.session.delete(grade)
    db.session.commit()
    
    return jsonify({"message": "Grade deleted successfully"}), 200
