from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from app import db
from app.models import User
from werkzeug.security import generate_password_hash

user_bp = Blueprint('user_bp', __name__)

# Helper to check if current user is admin/principal/proprietor
def is_admin():
    claims = get_jwt()
    role = claims.get('role')
    return role in ['admin', 'principal', 'proprietor']

# GET all users (admin only)
@user_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    if not is_admin():
        return jsonify({"error": "Unauthorized"}), 403
    users = User.query.all()
    result = []
    for u in users:
        result.append({
            "id": u.id,
            "email": u.email,
            "role": u.role,
            "active": u.active,
            "created_at": u.created_at.isoformat() if u.created_at else None
        })
    return jsonify(result), 200

# GET single user (admin only)
@user_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    if not is_admin():
        return jsonify({"error": "Unauthorized"}), 403
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "active": user.active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None
    }), 200

# CREATE user (admin only)
@user_bp.route('/users', methods=['POST'])
@jwt_required()
def create_user():
    if not is_admin():
        return jsonify({"error": "Unauthorized"}), 403
    data = request.get_json()
    required = ['email', 'password', 'role']
    for f in required:
        if f not in data:
            return jsonify({"error": f"Missing {f}"}), 400
    # Check if email already exists
    if User.query.filter_by(email=data['email']).first():
        return jsonify({"error": "Email already registered"}), 409
    user = User(
        email=data['email'],
        password_hash=generate_password_hash(data['password']),
        role=data['role'],
        active=data.get('active', True),
        confirmed=data.get('confirmed', True)    
    )
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "User created", "user_id": user.id}), 201

# UPDATE user 
@user_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    try:
        current_user_id = get_jwt_identity()
        try:
            current_user_id = int(current_user_id)
        except:
            pass

        # Only allow users to update their own password
        if current_user_id != user_id:
            return jsonify({"error": "Unauthorized"}), 403

        user = User.query.get(user_id)
        if not user:
            return jsonify({"error": "User not found"}), 404

        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        if 'password' in data:
            from werkzeug.security import generate_password_hash
            user.password_hash = generate_password_hash(data['password'])
        else:
            return jsonify({"error": "No password provided"}), 400

        db.session.commit()
        return jsonify({"message": "Password updated"}), 200
    except Exception as e:
        # Log the error to console and return a 500 with the error message
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# DELETE (deactivate) user – soft delete? We'll just set active=False
@user_bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    if not is_admin():
        return jsonify({"error": "Unauthorized"}), 403
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    # Option: hard delete, but better to deactivate
    user.active = False
    db.session.commit()
    return jsonify({"message": "User deactivated"}), 200
