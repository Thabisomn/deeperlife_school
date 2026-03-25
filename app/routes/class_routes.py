from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from app import db
from app.models import Class, Staff, Subject
from datetime import datetime
from sqlalchemy import or_

class_bp = Blueprint('class_bp', __name__)

def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

def staff_exists(staff_id):
    return Staff.query.get(staff_id) is not None

# CREATE
@class_bp.route('/classes', methods=['POST'])
@jwt_required()
def create_class():
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    data = request.get_json()
    required_fields = ['name', 'academic_year']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400

    class_teacher_id = data.get('class_teacher_id')
    if class_teacher_id and not staff_exists(class_teacher_id):
        return jsonify({"error": "Staff not found"}), 404

    assistant_teacher_id = data.get('assistant_teacher_id')
    if assistant_teacher_id and not staff_exists(assistant_teacher_id):
        return jsonify({"error": "Assistant teacher not found"}), 404

    new_class = Class(
        name=data['name'],
        academic_year=data['academic_year'],
        class_teacher_id=class_teacher_id,
        assistant_teacher_id=assistant_teacher_id
    )

    db.session.add(new_class)
    db.session.commit()

    return jsonify({
        "message": "Class created successfully",
        "class": {
            "id": new_class.id,
            "name": new_class.name,
            "academic_year": new_class.academic_year,
            "class_teacher_id": new_class.class_teacher_id,
            "assistant_teacher_id": new_class.assistant_teacher_id
        }
    }), 201

# READ all
@class_bp.route('/classes', methods=['GET'])
@jwt_required()
def get_classes():
    classes = Class.query.all()
    result = []
    for c in classes:
        teacher_name = c.class_teacher.full_name() if c.class_teacher else None
        assistant_name = c.assistant_teacher.full_name() if c.assistant_teacher else None
        result.append({
            "id": c.id,
            "name": c.name,
            "academic_year": c.academic_year,
            "class_teacher_id": c.class_teacher_id,
            "class_teacher_name": teacher_name,
            "assistant_teacher_id": c.assistant_teacher_id,
            "assistant_teacher_name": assistant_name,
            "student_count": c.students.count(),
            "subject_count": c.subjects.count(),
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None
        })
    return jsonify(result), 200

# READ one
@class_bp.route('/classes/<int:class_id>', methods=['GET'])
@jwt_required()
def get_class(class_id):
    class_obj = Class.query.get(class_id)
    if not class_obj:
        return jsonify({"error": "Class not found"}), 404

    teacher_name = class_obj.class_teacher.full_name() if class_obj.class_teacher else None
    assistant_name = class_obj.assistant_teacher.full_name() if class_obj.assistant_teacher else None

    return jsonify({
        "id": class_obj.id,
        "name": class_obj.name,
        "academic_year": class_obj.academic_year,
        "class_teacher_id": class_obj.class_teacher_id,
        "class_teacher_name": teacher_name,
        "assistant_teacher_id": class_obj.assistant_teacher_id,
        "assistant_teacher_name": assistant_name,
        "student_count": class_obj.students.count(),
        "subject_count": class_obj.subjects.count(),
        "created_at": class_obj.created_at.isoformat() if class_obj.created_at else None,
        "updated_at": class_obj.updated_at.isoformat() if class_obj.updated_at else None
    }), 200

# UPDATE
@class_bp.route('/classes/<int:class_id>', methods=['PUT'])
@jwt_required()
def update_class(class_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    class_obj = Class.query.get(class_id)
    if not class_obj:
        return jsonify({"error": "Class not found"}), 404

    data = request.get_json()

    if 'name' in data:
        class_obj.name = data['name']
    if 'academic_year' in data:
        class_obj.academic_year = data['academic_year']
    if 'class_teacher_id' in data:
        new_teacher_id = data['class_teacher_id']
        if new_teacher_id and not staff_exists(new_teacher_id):
            return jsonify({"error": "Staff not found"}), 404
        class_obj.class_teacher_id = new_teacher_id
    if 'assistant_teacher_id' in data:
        new_assistant_id = data['assistant_teacher_id']
        if new_assistant_id and not staff_exists(new_assistant_id):
            return jsonify({"error": "Assistant teacher not found"}), 404
        class_obj.assistant_teacher_id = new_assistant_id

    db.session.commit()
    return jsonify({"message": "Class updated successfully"}), 200

# DELETE
@class_bp.route('/classes/<int:class_id>', methods=['DELETE'])
@jwt_required()
def delete_class(class_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    class_obj = Class.query.get(class_id)
    if not class_obj:
        return jsonify({"error": "Class not found"}), 404

    if class_obj.students.count() > 0:
        return jsonify({"error": "Cannot delete class with enrolled students"}), 409
    if class_obj.subjects.count() > 0:
        return jsonify({"error": "Cannot delete class with subjects"}), 409

    db.session.delete(class_obj)
    db.session.commit()
    return jsonify({"message": "Class deleted successfully"}), 200

# GET classes where teacher is class teacher only (legacy)
@class_bp.route('/classes/teacher/<int:teacher_id>', methods=['GET'])
@jwt_required()
def get_classes_by_teacher(teacher_id):
    claims = get_jwt()
    role = claims.get('role')
    user_id = get_jwt_identity()
    if role not in ['admin', 'principal', 'proprietor']:
        staff = Staff.query.filter_by(user_id=user_id).first()
        if not staff or staff.id != teacher_id:
            return jsonify({"error": "Unauthorized"}), 403

    classes = Class.query.filter_by(class_teacher_id=teacher_id).all()
    result = [{
        "id": c.id,
        "name": c.name,
        "academic_year": c.academic_year,
        "student_count": c.students.count()
    } for c in classes]
    return jsonify(result), 200

# GET classes with subjects for teacher (including assistant and future subject assignments)
@class_bp.route('/classes/teacher/<int:teacher_id>/with-subjects', methods=['GET'])
@jwt_required()
def get_teacher_classes_with_subjects(teacher_id):
    claims = get_jwt()
    role = claims.get('role')
    user_id = get_jwt_identity()
    if role not in ['admin', 'principal', 'proprietor']:
        staff = Staff.query.filter_by(user_id=user_id).first()
        if not staff or staff.id != teacher_id:
            return jsonify({"error": "Unauthorized"}), 403

    # Classes where teacher is class teacher OR assistant
    homeroom_classes = Class.query.filter(
        (Class.class_teacher_id == teacher_id) | (Class.assistant_teacher_id == teacher_id)
    ).all()

    # Also include classes where teacher is a subject teacher (from future assignments)
    # For now, we just include homeroom classes.
    classes = homeroom_classes

    result = []
    for c in classes:
        role_in_class = 'class_teacher' if c.class_teacher_id == teacher_id else 'assistant'
        # Get all subjects for the class (teacher may or may not teach them)
        subjects = Subject.query.filter_by(class_id=c.id).all()
        subject_list = [{"id": s.id, "name": s.name} for s in subjects]
        result.append({
            "id": c.id,
            "name": c.name,
            "academic_year": c.academic_year,
            "student_count": c.students.count(),
            "role": role_in_class,
            "subjects": subject_list
        })
    return jsonify(result), 200
