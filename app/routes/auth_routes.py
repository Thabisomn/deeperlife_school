from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models import User
from datetime import timedelta

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user."""
    data = request.get_json()
    
    # Validate required fields
    if not data or not data.get('email') or not data.get('password') or not data.get('role'):
        return jsonify({"error": "Missing required fields: email, password, role"}), 400
    
    # Check if user already exists
    existing_user = User.query.filter_by(email=data['email']).first()
    if existing_user:
        return jsonify({"error": "Email already registered"}), 409
    
    # Create new user
    user = User(
        email=data['email'],
        role=data['role'],
        active=True
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify({"message": "User created successfully", "user_id": user.id}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return JWT token."""
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Missing email or password"}), 400
    
    user = User.query.filter_by(email=data['email']).first()
    
    # Check if user exists and password is correct
    if not user or not user.check_password(data['password']):
        return jsonify({"error": "Invalid email or password"}), 401
    
    if not user.active:
        return jsonify({"error": "Account is disabled"}), 403
    
    # Create access token with user id and role as additional claims
    additional_claims = {"role": user.role}
    access_token = create_access_token(
    identity=str(user.id),  # ← convert to string
    additional_claims=additional_claims,
    expires_delta=timedelta(hours=24)
    )
    
    return jsonify({
        "access_token": access_token,
        "user_id": user.id,
        "email": user.email,
        "role": user.role
    }), 200

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    """Get current user's profile (protected)."""
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    return jsonify({
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "active": user.active,
        "created_at": user.created_at.isoformat() if user.created_at else None
    }), 200

# Optional: test route to verify token
@auth_bp.route('/test', methods=['GET'])
@jwt_required()
def test_auth():
    return jsonify({"message": "Auth route is working!"}), 200
