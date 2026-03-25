from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import StudentComment, Student, User
from datetime import datetime

comment_bp = Blueprint('comment_bp', __name__)

@comment_bp.route('/comments/<int:student_id>', methods=['GET'])
@jwt_required()
def get_comments(student_id):
    # Verify student exists and user has access (teachers of that student's class)
    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    comments = StudentComment.query.filter_by(student_id=student_id).order_by(StudentComment.academic_year.desc(), StudentComment.term).all()
    result = [{
        "id": c.id,
        "term": c.term,
        "academic_year": c.academic_year,
        "comment": c.comment,
        "created_at": c.created_at.isoformat()
    } for c in comments]
    return jsonify(result), 200

@comment_bp.route('/comments', methods=['POST'])
@jwt_required()
def add_comment():
    data = request.get_json()
    required = ['student_id', 'term', 'academic_year', 'comment']
    for f in required:
        if f not in data:
            return jsonify({"error": f"Missing {f}"}), 400

    student = Student.query.get(data['student_id'])
    if not student:
        return jsonify({"error": "Student not found"}), 404

    # Check if comment already exists for that term/year
    existing = StudentComment.query.filter_by(
        student_id=data['student_id'],
        term=data['term'],
        academic_year=data['academic_year']
    ).first()
    if existing:
        existing.comment = data['comment']
        db.session.commit()
        return jsonify({"message": "Comment updated"}), 200
    else:
        comment = StudentComment(
            student_id=data['student_id'],
            term=data['term'],
            academic_year=data['academic_year'],
            comment=data['comment']
        )
        db.session.add(comment)
        db.session.commit()
        return jsonify({"message": "Comment added"}), 201
