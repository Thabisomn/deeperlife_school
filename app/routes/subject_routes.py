from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Subject, Class, Staff
from datetime import datetime

subject_bp = Blueprint('subject_bp', __name__)

# Helper function to check role permissions
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

# Helper to check if a class exists
def class_exists(class_id):
    return Class.query.get(class_id) is not None

# Helper to check if a staff exists (teacher)
def staff_exists(staff_id):
    return Staff.query.get(staff_id) is not None

# CREATE: Add a new subject
@subject_bp.route('/subjects', methods=['POST'])
@jwt_required()
def create_subject():
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    data = request.get_json()
    
    # Validate required fields
    required_fields = ['name', 'class_id']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400
    
    # Check if class exists
    class_id = data['class_id']
    if not class_exists(class_id):
        return jsonify({"error": "Class not found"}), 404
    
    # Check if teacher exists (if provided)
    teacher_id = data.get('teacher_id')
    if teacher_id and not staff_exists(teacher_id):
        return jsonify({"error": "Teacher (staff) not found"}), 404
    
    # Create subject
    subject = Subject(
        name=data['name'],
        class_id=class_id,
        teacher_id=teacher_id
    )
    
    db.session.add(subject)
    db.session.commit()
    
    return jsonify({
        "message": "Subject created successfully",
        "subject": {
            "id": subject.id,
            "name": subject.name,
            "class_id": subject.class_id,
            "teacher_id": subject.teacher_id
        }
    }), 201

# READ: Get all subjects (with optional filter by class)
@subject_bp.route('/subjects', methods=['GET'])
@jwt_required()
def get_subjects():
    class_id = request.args.get('class_id', type=int)
    
    query = Subject.query
    if class_id:
        query = query.filter_by(class_id=class_id)
    
    subjects = query.all()
    result = []
    for s in subjects:
        teacher_name = s.teacher.full_name() if s.teacher else None
        class_name = s.class_.name if s.class_ else None
        result.append({
            "id": s.id,
            "name": s.name,
            "class_id": s.class_id,
            "class_name": class_name,
            "teacher_id": s.teacher_id,
            "teacher_name": teacher_name,
            "created_at": s.created_at.isoformat() if s.created_at else None
        })
    return jsonify(result), 200

# READ: Get a single subject by ID
@subject_bp.route('/subjects/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_subject(subject_id):
    subject = Subject.query.get(subject_id)
    if not subject:
        return jsonify({"error": "Subject not found"}), 404
    
    teacher_name = subject.teacher.full_name() if subject.teacher else None
    class_name = subject.class_.name if subject.class_ else None
    
    return jsonify({
        "id": subject.id,
        "name": subject.name,
        "class_id": subject.class_id,
        "class_name": class_name,
        "teacher_id": subject.teacher_id,
        "teacher_name": teacher_name,
        "created_at": subject.created_at.isoformat() if subject.created_at else None,
        "updated_at": subject.updated_at.isoformat() if subject.updated_at else None
    }), 200

# UPDATE: Modify a subject
@subject_bp.route('/subjects/<int:subject_id>', methods=['PUT'])
@jwt_required()
def update_subject(subject_id):
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    subject = Subject.query.get(subject_id)
    if not subject:
        return jsonify({"error": "Subject not found"}), 404
    
    data = request.get_json()
    
    # Update fields if provided
    if 'name' in data:
        subject.name = data['name']
    if 'class_id' in data:
        new_class_id = data['class_id']
        if not class_exists(new_class_id):
            return jsonify({"error": "Class not found"}), 404
        subject.class_id = new_class_id
    if 'teacher_id' in data:
        new_teacher_id = data['teacher_id']
        if new_teacher_id and not staff_exists(new_teacher_id):
            return jsonify({"error": "Teacher not found"}), 404
        subject.teacher_id = new_teacher_id
    
    db.session.commit()
    
    return jsonify({"message": "Subject updated successfully"}), 200

# DELETE: Remove a subject
@subject_bp.route('/subjects/<int:subject_id>', methods=['DELETE'])
@jwt_required()
def delete_subject(subject_id):
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    subject = Subject.query.get(subject_id)
    if not subject:
        return jsonify({"error": "Subject not found"}), 404
    
    # Check if subject has assessments (optional)
    if subject.assessments.count() > 0:
        return jsonify({"error": "Cannot delete subject with existing assessments"}), 409
    
    db.session.delete(subject)
    db.session.commit()
    
    return jsonify({"message": "Subject deleted successfully"}), 200
