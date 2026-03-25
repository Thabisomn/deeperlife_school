from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Assessment, Subject
from datetime import datetime

assessment_bp = Blueprint('assessment_bp', __name__)

# Helper function to check role permissions
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

# Helper to check if a subject exists
def subject_exists(subject_id):
    return Subject.query.get(subject_id) is not None

# CREATE: Add a new assessment
@assessment_bp.route('/assessments', methods=['POST'])
@jwt_required()
def create_assessment():
    # Only admin, principal, proprietor, teacher? (Teachers can create assessments for their subjects)
    # We'll allow teacher for now – but you could add extra check that teacher teaches the subject.
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    data = request.get_json()
    
    # Validate required fields
    required_fields = ['name', 'subject_id', 'date', 'max_score', 'term']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400
    
    # Check if subject exists
    subject_id = data['subject_id']
    if not subject_exists(subject_id):
        return jsonify({"error": "Subject not found"}), 404
    
    # Parse date
    try:
        assessment_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date format, use YYYY-MM-DD"}), 400
    
    # Create assessment
    assessment = Assessment(
        name=data['name'],
        subject_id=subject_id,
        date=assessment_date,
        max_score=data['max_score'],
        term=data['term']
    )
    
    db.session.add(assessment)
    db.session.commit()
    
    return jsonify({
        "message": "Assessment created successfully",
        "assessment": {
            "id": assessment.id,
            "name": assessment.name,
            "subject_id": assessment.subject_id,
            "subject_name": assessment.subject.name if assessment.subject else None,
            "date": assessment.date.isoformat(),
            "max_score": str(assessment.max_score),
            "term": assessment.term
        }
    }), 201

# READ: Get all assessments (with optional filters)
@assessment_bp.route('/assessments', methods=['GET'])
@jwt_required()
def get_assessments():
    subject_id = request.args.get('subject_id', type=int)
    term = request.args.get('term')
    
    query = Assessment.query
    if subject_id:
        query = query.filter_by(subject_id=subject_id)
    if term:
        query = query.filter_by(term=term)
    
    assessments = query.all()
    result = []
    for a in assessments:
        result.append({
            "id": a.id,
            "name": a.name,
            "subject_id": a.subject_id,
            "subject_name": a.subject.name if a.subject else None,
            "date": a.date.isoformat(),
            "max_score": str(a.max_score),
            "term": a.term,
            "created_at": a.created_at.isoformat() if a.created_at else None
        })
    return jsonify(result), 200

# READ: Get a single assessment by ID
@assessment_bp.route('/assessments/<int:assessment_id>', methods=['GET'])
@jwt_required()
def get_assessment(assessment_id):
    assessment = Assessment.query.get(assessment_id)
    if not assessment:
        return jsonify({"error": "Assessment not found"}), 404
    
    return jsonify({
        "id": assessment.id,
        "name": assessment.name,
        "subject_id": assessment.subject_id,
        "subject_name": assessment.subject.name if assessment.subject else None,
        "date": assessment.date.isoformat(),
        "max_score": str(assessment.max_score),
        "term": assessment.term,
        "created_at": assessment.created_at.isoformat() if assessment.created_at else None,
        "updated_at": assessment.updated_at.isoformat() if assessment.updated_at else None
    }), 200

# UPDATE: Modify an assessment
@assessment_bp.route('/assessments/<int:assessment_id>', methods=['PUT'])
@jwt_required()
def update_assessment(assessment_id):
    # Only admin, principal, proprietor, teacher (with possible subject check)
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    assessment = Assessment.query.get(assessment_id)
    if not assessment:
        return jsonify({"error": "Assessment not found"}), 404
    
    data = request.get_json()
    
    # Update fields if provided
    if 'name' in data:
        assessment.name = data['name']
    if 'subject_id' in data:
        new_subject_id = data['subject_id']
        if not subject_exists(new_subject_id):
            return jsonify({"error": "Subject not found"}), 404
        assessment.subject_id = new_subject_id
    if 'date' in data:
        try:
            assessment.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({"error": "Invalid date format, use YYYY-MM-DD"}), 400
    if 'max_score' in data:
        assessment.max_score = data['max_score']
    if 'term' in data:
        assessment.term = data['term']
    
    db.session.commit()
    
    return jsonify({"message": "Assessment updated successfully"}), 200

# DELETE: Remove an assessment
@assessment_bp.route('/assessments/<int:assessment_id>', methods=['DELETE'])
@jwt_required()
def delete_assessment(assessment_id):
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    assessment = Assessment.query.get(assessment_id)
    if not assessment:
        return jsonify({"error": "Assessment not found"}), 404
    
    # Check if assessment has grades
    if assessment.grades.count() > 0:
        return jsonify({"error": "Cannot delete assessment with existing grades"}), 409
    
    db.session.delete(assessment)
    db.session.commit()
    
    return jsonify({"message": "Assessment deleted successfully"}), 200
