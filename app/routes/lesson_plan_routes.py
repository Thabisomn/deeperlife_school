from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import LessonPlan, Staff
from datetime import datetime

lesson_plan_bp = Blueprint('lesson_plan_bp', __name__)

@lesson_plan_bp.route('/lesson_plans', methods=['GET'])
@jwt_required()
def get_plans():
    user_id = get_jwt_identity()
    staff = Staff.query.filter_by(user_id=user_id).first()
    if not staff:
        return jsonify({"error": "Staff not found"}), 404
    # For now, return all plans (later filter by teacher)
    plans = LessonPlan.query.all()
    result = []
    for p in plans:
        result.append({
            'id': p.id,
            'teacher_id': p.teacher_id,
            'subject_id': p.subject_id,
            'class_id': p.class_id,
            'topic': p.topic,
            'sub_topic': p.sub_topic,
            'date': p.date.isoformat() if p.date else None,
            'duration': p.duration,
            'objectives': p.objectives,
            'materials': p.materials,
            'teaching_steps': p.teaching_steps,
            'assessment': p.assessment,
            'reflection': p.reflection,
            'created_at': p.created_at.isoformat() if p.created_at else None
        })
    return jsonify(result), 200

@lesson_plan_bp.route('/lesson_plans', methods=['POST'])
@jwt_required()
def create_plan():
    user_id = get_jwt_identity()
    staff = Staff.query.filter_by(user_id=user_id).first()
    if not staff:
        return jsonify({"error": "Staff not found"}), 404
    data = request.get_json()
    required = ['teacher_id', 'subject_id', 'class_id', 'topic', 'date']
    for f in required:
        if f not in data:
            return jsonify({"error": f"Missing {f}"}), 400
    plan = LessonPlan(
        teacher_id=data['teacher_id'],
        subject_id=data['subject_id'],
        class_id=data['class_id'],
        topic=data['topic'],
        sub_topic=data.get('sub_topic'),
        date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
        duration=data.get('duration'),
        objectives=data.get('objectives'),
        materials=data.get('materials'),
        teaching_steps=data.get('teaching_steps'),
        assessment=data.get('assessment'),
        reflection=data.get('reflection')
    )
    db.session.add(plan)
    db.session.commit()
    return jsonify({"message": "Plan created", "id": plan.id}), 201

@lesson_plan_bp.route('/lesson_plans/<int:plan_id>', methods=['GET'])
@jwt_required()
def get_plan(plan_id):
    plan = LessonPlan.query.get(plan_id)
    if not plan:
        return jsonify({"error": "Not found"}), 404
    return jsonify({
        'id': plan.id,
        'teacher_id': plan.teacher_id,
        'subject_id': plan.subject_id,
        'class_id': plan.class_id,
        'topic': plan.topic,
        'sub_topic': plan.sub_topic,
        'date': plan.date.isoformat() if plan.date else None,
        'duration': plan.duration,
        'objectives': plan.objectives,
        'materials': plan.materials,
        'teaching_steps': plan.teaching_steps,
        'assessment': plan.assessment,
        'reflection': plan.reflection
    }), 200

@lesson_plan_bp.route('/lesson_plans/<int:plan_id>', methods=['PUT'])
@jwt_required()
def update_plan(plan_id):
    plan = LessonPlan.query.get(plan_id)
    if not plan:
        return jsonify({"error": "Not found"}), 404
    data = request.get_json()
    if 'topic' in data:
        plan.topic = data['topic']
    if 'sub_topic' in data:
        plan.sub_topic = data['sub_topic']
    if 'date' in data:
        plan.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
    if 'duration' in data:
        plan.duration = data['duration']
    if 'objectives' in data:
        plan.objectives = data['objectives']
    if 'materials' in data:
        plan.materials = data['materials']
    if 'teaching_steps' in data:
        plan.teaching_steps = data['teaching_steps']
    if 'assessment' in data:
        plan.assessment = data['assessment']
    if 'reflection' in data:
        plan.reflection = data['reflection']
    db.session.commit()
    return jsonify({"message": "Updated"}), 200

@lesson_plan_bp.route('/lesson_plans/<int:plan_id>', methods=['DELETE'])
@jwt_required()
def delete_plan(plan_id):
    plan = LessonPlan.query.get(plan_id)
    if not plan:
        return jsonify({"error": "Not found"}), 404
    db.session.delete(plan)
    db.session.commit()
    return jsonify({"message": "Deleted"}), 200
