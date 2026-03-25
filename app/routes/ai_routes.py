from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from app import db
from app.models import Student, Grade, Assessment, StudentAttendance, StudentRisk, User
from app.ai.train import train_model
from app.ai.predict import predict_student_performance
import requests
import os

ai_bp = Blueprint('ai_bp', __name__)

# ---------- Helper function for LLM analysis ----------
def generate_llm_analysis(student, avg_grade, attendance_rate, risk):
    """Call local Ollama to generate a natural‑language analysis."""
    # Compute values safely
    student_class = getattr(student, 'class', None)
    class_name = student_class.name if student_class else 'Not assigned'
    avg_grade_str = f"{avg_grade:.1f}%" if avg_grade is not None else "No grades recorded"
    attendance_str = f"{attendance_rate:.1f}%" if attendance_rate is not None else "No attendance recorded"
    risk_level_str = risk.risk_level if risk else 'Not calculated'
    risk_score_str = f"{risk.risk_score:.2f}" if risk else 'N/A'
            
    prompt = f"""
Student: {student.full_name()}
Class: {class_name}
Average Grade: {avg_grade_str}
Attendance Rate: {attendance_str}
Risk Level: {risk_level_str} (Score: {risk_score_str})
Background:
- Orphan: {student.is_orphan}
- Disability: {student.disability or 'None'}
- Special Education Needs: {student.special_education_needs}
- Medical Conditions: {student.medical_conditions or 'None'}

Write a brief, empathetic academic analysis of this student. Mention any strengths, areas of concern, and suggest one concrete intervention.
"""
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "tinyllama",
                "prompt": prompt,
                "stream": False,
                "options": {"num_predict": 150}  # limit response length for speed
            },
            timeout=120
        )
        if response.status_code == 200:
            return response.json()["response"]
        else:
            print(f"Ollama error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Ollama request failed: {e}")
        return None

# ---------- Existing routes ----------
@ai_bp.route('/ai/train', methods=['POST'])
@jwt_required()
def train():
    # Only admin/principal/proprietor can trigger training
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor']:
        return jsonify({"error": "Unauthorized"}), 403
    try:
        train_model()
        return jsonify({"message": "Model trained successfully"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@ai_bp.route('/ai/predict/<int:student_id>', methods=['GET'])
@jwt_required()
def predict(student_id):
    term = request.args.get('term', 'Term 1')
    try:
        pred = predict_student_performance(student_id, term)
        if pred is None:
            return jsonify({"error": "No data for student"}), 404
        return jsonify({
            "student_id": student_id,
            "term": term,
            "predicted_final_grade": round(pred, 2)
        }), 200
    except FileNotFoundError:
        return jsonify({"error": "Model not trained yet. Call /ai/train first."}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@ai_bp.route('/ai/atrisk/<int:student_id>', methods=['GET'])
@jwt_required()
def at_risk(student_id):
    term = request.args.get('term', 'Term 1')
    threshold = request.args.get('threshold', 50, type=float)
    try:
        pred = predict_student_performance(student_id, term)
        if pred is None:
            return jsonify({"error": "No data for student"}), 404
        at_risk_flag = pred < threshold
        return jsonify({
            "student_id": student_id,
            "term": term,
            "predicted_score": round(pred, 2),
            "at_risk": at_risk_flag,
            "threshold": threshold
        }), 200
    except FileNotFoundError:
        return jsonify({"error": "Model not trained yet. Call /ai/train first."}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------- Student analysis endpoint (with LLM) ----------
@ai_bp.route('/ai/analyze/<int:student_id>', methods=['GET'])
@jwt_required()
def analyze_student(student_id):
    # Only teachers, admin, principal, proprietor
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'principal', 'proprietor', 'teacher']:
        return jsonify({"error": "Unauthorized"}), 403

    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    # Gather grades data
    grades = Grade.query.join(Assessment).filter(Grade.student_id == student_id).all()
    avg_grade = None
    if grades:
        total_pct = sum((g.score / g.assessment.max_score) * 100 for g in grades)
        avg_grade = total_pct / len(grades)

    # Gather attendance data
    attendance = StudentAttendance.query.filter_by(student_id=student_id).all()
    total_days = len(attendance)
    present_days = sum(1 for a in attendance if a.status in ['present', 'late'])
    attendance_rate = (present_days / total_days * 100) if total_days else None

    # Get latest risk data
    risk = StudentRisk.query.filter_by(student_id=student_id).order_by(StudentRisk.updated_at.desc()).first()

    # Generate LLM analysis
    llm_analysis = generate_llm_analysis(student, avg_grade, attendance_rate, risk)

    if llm_analysis:
        final_analysis = llm_analysis
    else:
        final_analysis = "⚠️ AI analysis is currently unavailable. Please ensure Ollama is running and the model 'tinyllama' is installed."

    return jsonify({
        "student": {
            "id": student.id,
            "name": student.full_name(),
            "class": getattr(student, 'class', None).name if getattr(student, 'class', None) else None,
            "enrollment_date": student.enrollment_date.isoformat()
        },
        "metrics": {
            "avg_grade": avg_grade,
            "attendance_rate": attendance_rate,
            "risk_level": risk.risk_level if risk else None,
            "risk_score": risk.risk_score if risk else None
        },
        "analysis": final_analysis
    }), 200
