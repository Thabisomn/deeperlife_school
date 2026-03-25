from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app import db
from app.models import Student, Class, User
from datetime import datetime
from app.models import Class

student_bp = Blueprint('student_bp', __name__)

# Helper function to check if a class exists
def class_exists(class_id):
    return Class.query.get(class_id) is not None

# Helper function to check role permissions
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

# CREATE: Add a new student
@student_bp.route('/students', methods=['POST'])
@jwt_required()
def create_student():
    # Check role: only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    data = request.get_json()
    
    # Validate required fields
    required_fields = ['first_name', 'last_name', 'enrollment_date']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400
    
    # Check if class_id is provided and exists
    class_id = data.get('class_id')
    if class_id and not class_exists(class_id):
        return jsonify({"error": "Class not found"}), 404
    
    # Parse date_of_birth if provided
    date_of_birth = data.get('date_of_birth')
    if date_of_birth:
        try:
            date_of_birth = datetime.strptime(date_of_birth, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({"error": "Invalid date_of_birth format, use YYYY-MM-DD"}), 400
    
    # Parse enrollment_date (required)
    try:
        enrollment_date = datetime.strptime(data['enrollment_date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid enrollment_date format, use YYYY-MM-DD"}), 400

    # Create student object
    student = Student(
        user_id=data.get('user_id'),
        first_name=data['first_name'],
        last_name=data['last_name'],
        date_of_birth=date_of_birth,
        address=data.get('address'),
        guardian_name=data.get('guardian_name'),
        guardian_phone=data.get('guardian_phone'),
        enrollment_date=enrollment_date,
        class_id=class_id
    )
    
    db.session.add(student)
    db.session.commit()
    
    return jsonify({
        "message": "Student created successfully",
        "student": {
            "id": student.id,
            "first_name": student.first_name,
            "last_name": student.last_name,
            "full_name": student.full_name(),
            "class_id": student.class_id,
            "enrollment_date": student.enrollment_date.isoformat()
        }
    }), 201

# READ: Get all students (with optional filters)
@student_bp.route('/students', methods=['GET'])
@jwt_required()
def get_students():
    # Any authenticated user can view
    class_id = request.args.get('class_id', type=int)
    
    query = Student.query
    if class_id:
        query = query.filter_by(class_id=class_id)
    
    students = query.all()
    
    result = []
    for s in students:
        result.append({
            "id": s.id,
            "first_name": s.first_name,
            "last_name": s.last_name,
            "full_name": s.full_name(),
            "date_of_birth": s.date_of_birth.isoformat() if s.date_of_birth else None,
            "guardian_name": s.guardian_name,
            "guardian_phone": s.guardian_phone,
            "enrollment_date": s.enrollment_date.isoformat(),
            "class_id": s.class_id,
            "class_name": Class.query.get(s.class_id).name if s.class_id else None,
            "created_at": s.created_at.isoformat() if s.created_at else None
        })
    
    return jsonify(result), 200

# READ: Get a single student by ID
@student_bp.route('/students/<int:student_id>', methods=['GET'])
@jwt_required()
def get_student(student_id):
    # Any authenticated user can view
    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    
    return jsonify({
        "id": student.id,
        "first_name": student.first_name,
        "last_name": student.last_name,
        "full_name": student.full_name(),
        "date_of_birth": student.date_of_birth.isoformat() if student.date_of_birth else None,
        "address": student.address,
        "guardian_name": student.guardian_name,
        "guardian_phone": student.guardian_phone,
        "enrollment_date": student.enrollment_date.isoformat(),
        "class_id": student.class_id,
        "class_name": Class.query.get(student.class_id).name if student.class_id else None,
        "user_id": student.user_id,
        "created_at": student.created_at.isoformat() if student.created_at else None,
        "updated_at": student.updated_at.isoformat() if student.updated_at else None
    }), 200

# UPDATE: Modify a student
@student_bp.route('/students/<int:student_id>', methods=['PUT'])
@jwt_required()
def update_student(student_id):
    # Check role: only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    
    data = request.get_json()
    
    # Update fields if provided
    if 'first_name' in data:
        student.first_name = data['first_name']
    if 'last_name' in data:
        student.last_name = data['last_name']
    if 'date_of_birth' in data:
        dob = data['date_of_birth']
        if dob:
            try:
                student.date_of_birth = datetime.strptime(dob, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({"error": "Invalid date_of_birth format"}), 400
        else:
            student.date_of_birth = None
    if 'address' in data:
        student.address = data['address']
    if 'guardian_name' in data:
        student.guardian_name = data['guardian_name']
    if 'guardian_phone' in data:
        student.guardian_phone = data['guardian_phone']
    if 'enrollment_date' in data:
        try:
            student.enrollment_date = datetime.strptime(data['enrollment_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({"error": "Invalid enrollment_date format"}), 400
    if 'class_id' in data:
        new_class_id = data['class_id']
        if new_class_id and not class_exists(new_class_id):
            return jsonify({"error": "Class not found"}), 404
        student.class_id = new_class_id
    if 'user_id' in data:
        student.user_id = data['user_id']  # optional linking to user
    
    db.session.commit()
    
    return jsonify({"message": "Student updated successfully"}), 200

# DELETE: Remove a student
@student_bp.route('/students/<int:student_id>', methods=['DELETE'])
@jwt_required()
def delete_student(student_id):
    # Check role: only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    
    db.session.delete(student)
    db.session.commit()
    
    return jsonify({"message": "Student deleted successfully"}), 200
