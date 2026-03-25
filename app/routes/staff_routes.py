from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from app import db
from app.models import Staff, User
from datetime import datetime

staff_bp = Blueprint('staff_bp', __name__)

# Helper function to check role permissions
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

# Helper to check if a user exists
def user_exists(user_id):
    return User.query.get(user_id) is not None

# Helper to check if user is already linked to another staff
def user_already_linked(user_id):
    return Staff.query.filter_by(user_id=user_id).first() is not None

# CREATE: Add new staff
@staff_bp.route('/staff', methods=['POST'])
@jwt_required()
def create_staff():
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    data = request.get_json()
    
    # Validate required fields
    required_fields = ['first_name', 'last_name', 'date_hired']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400
    
    # Check user_id if provided
    user_id = data.get('user_id')
    if user_id:
        if not user_exists(user_id):
            return jsonify({"error": "User not found"}), 404
        if user_already_linked(user_id):
            return jsonify({"error": "User already linked to another staff"}), 409
    
    # Parse date_hired
    try:
        date_hired = datetime.strptime(data['date_hired'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date format, use YYYY-MM-DD"}), 400
    
    # Create staff
    data = request.get_json()
    # ... validation ...
    gender = data.get('gender')   # new
    staff = Staff(
        user_id=data.get('user_id'),
        first_name=data['first_name'],
        last_name=data['last_name'],
        phone=data.get('phone'),
        address=data.get('address'),
        date_hired=date_hired,
        salary=data.get('salary'),
        gender=gender              # new
    )
    db.session.add(staff)
    db.session.commit()
    
    return jsonify({
        "message": "Staff created successfully",
        "staff": {
            "id": staff.id,
            "first_name": staff.first_name,
            "last_name": staff.last_name,
            "full_name": staff.full_name(),
            "email": staff.user.email if staff.user else None,
            "role": staff.user.role if staff.user else None,
            "phone": staff.phone,
            "date_hired": staff.date_hired.isoformat(),
            "salary": str(staff.salary) if staff.salary else None
        }
    }), 201

# READ: Get all staff
@staff_bp.route('/staff', methods=['GET'])
@jwt_required()
def get_all_staff():
    staff_list = Staff.query.all()
    result = []
    for s in staff_list:
        result.append({
            "id": s.id,
            "first_name": s.first_name,
            "last_name": s.last_name,
            "full_name": s.full_name(),
            "email": s.user.email if s.user else None,
            "role": s.user.role if s.user else None,
            "phone": s.phone,
            "date_hired": s.date_hired.isoformat(),
            "salary": str(s.salary) if s.salary else None,
            "created_at": s.created_at.isoformat() if s.created_at else None
        })
    return jsonify(result), 200

# READ: Get single staff by ID
@staff_bp.route('/staff/<int:staff_id>', methods=['GET'])
@jwt_required()
def get_staff(staff_id):
    staff = Staff.query.get(staff_id)
    if not staff:
        return jsonify({"error": "Staff not found"}), 404
    
    return jsonify({
        "id": staff.id,
        "user_id": staff.user_id,
        "first_name": staff.first_name,
        "last_name": staff.last_name,
        "full_name": staff.full_name(),
        "email": staff.user.email if staff.user else None,
        "role": staff.user.role if staff.user else None,
        "phone": staff.phone,
        "address": staff.address,
        "date_hired": staff.date_hired.isoformat(),
        "salary": str(staff.salary) if staff.salary else None,
        "created_at": staff.created_at.isoformat() if staff.created_at else None,
        "updated_at": staff.updated_at.isoformat() if staff.updated_at else None
    }), 200

# UPDATE: Modify staff
@staff_bp.route('/staff/<int:staff_id>', methods=['PUT'])
@jwt_required()
def update_staff(staff_id):
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    staff = Staff.query.get(staff_id)
    if not staff:
        return jsonify({"error": "Staff not found"}), 404
    
    data = request.get_json()
    
    # Update fields if provided
    if 'first_name' in data:
        staff.first_name = data['first_name']
    if 'last_name' in data:
        staff.last_name = data['last_name']
    if 'phone' in data:
        staff.phone = data['phone']
    if 'address' in data:
        staff.address = data['address']
    if 'date_hired' in data:
        try:
            staff.date_hired = datetime.strptime(data['date_hired'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({"error": "Invalid date format, use YYYY-MM-DD"}), 400
    if 'salary' in data:
        staff.salary = data['salary']
    if 'gender' in data:
        staff.gender = data['gender']    
    if 'user_id' in data:
        new_user_id = data['user_id']
        if new_user_id:
            if not user_exists(new_user_id):
                return jsonify({"error": "User not found"}), 404
            # Check if new user already linked to a different staff
            existing = Staff.query.filter(Staff.user_id == new_user_id, Staff.id != staff_id).first()
            if existing:
                return jsonify({"error": "User already linked to another staff"}), 409
        staff.user_id = new_user_id
    
    db.session.commit()
    
    return jsonify({"message": "Staff updated successfully"}), 200

# DELETE: Remove staff
@staff_bp.route('/staff/<int:staff_id>', methods=['DELETE'])
@jwt_required()
def delete_staff(staff_id):
    # Only admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized: insufficient privileges"}), 403

    staff = Staff.query.get(staff_id)
    if not staff:
        return jsonify({"error": "Staff not found"}), 404
    
    # Check if staff is class teacher of any class
    if staff.class_teacher_of.count() > 0:
        return jsonify({"error": "Cannot delete staff who is a class teacher"}), 409
    # Check if staff teaches any subjects
    if staff.subjects_taught.count() > 0:
        return jsonify({"error": "Cannot delete staff who teaches subjects"}), 409
    
    db.session.delete(staff)
    db.session.commit()
    
    return jsonify({"message": "Staff deleted successfully"}), 200

@staff_bp.route('/staff/me', methods=['GET'])
@jwt_required()
def get_my_staff():
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    staff = Staff.query.filter_by(user_id=user_id).first()
    if not staff:
        return jsonify({"error": "Staff record not found"}), 404
    return jsonify({
        "id": staff.id,
        "full_name": staff.full_name(),
        "first_name": staff.first_name,
        "last_name": staff.last_name
    }), 200

