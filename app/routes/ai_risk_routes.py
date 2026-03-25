from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app.ai.predict_risk import predict_risk
from app.models import Student
import subprocess
import os

ai_risk_bp = Blueprint('ai_risk_bp', __name__)

@ai_risk_bp.route('/ai/predict/<int:student_id>', methods=['GET'])
@jwt_required()
def predict_student_risk(student_id):
    # Only teachers, admin, principal
    claims = get_jwt()
    role = claims.get('role')
    if role not in ['admin', 'principal', 'proprietor', 'teacher']:
        return jsonify({'error': 'Unauthorized'}), 403

    student = Student.query.get(student_id)
    if not student:
        return jsonify({'error': 'Student not found'}), 404

    result = predict_risk(student_id)
    if result is None:
        return jsonify({'error': 'Could not compute risk'}), 500
    return jsonify(result), 200
@ai_risk_bp.route('/ai/all-risk', methods=['GET'])
@jwt_required()
def get_all_risk():
    # Only admin/principal/proprietor allowed
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor']:
        return jsonify({"error": "Unauthorized"}), 403

    students = Student.query.all()
    result = []
    for student in students:
        risk_data = predict_risk(student.id)
        if risk_data:
            result.append({
                'student_id': student.id,
                'student_name': student.full_name(),
                'risk_level': risk_data['risk_level'],
                'probability': risk_data['probability'],
                'features': risk_data['features']
            })
    return jsonify(result), 200

@ai_risk_bp.route('/ai/train', methods=['POST'])
@jwt_required()
def train_model():
    # Only admin/principal/proprietor
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor']:
        return jsonify({"error": "Unauthorized"}), 403

    # Run training script (adjust path as needed)
    script_path = os.path.join(os.path.dirname(__file__), '..', 'ai', 'train_risk_model.py')
    try:
        result = subprocess.run(['python', script_path], capture_output=True, text=True, cwd=os.getcwd())
        if result.returncode == 0:
            return jsonify({"message": "Model retrained successfully", "output": result.stdout}), 200
        else:
            return jsonify({"error": "Training failed", "output": result.stderr}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500
