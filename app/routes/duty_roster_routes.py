from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app.models import DutyRoster

duty_roster_bp = Blueprint('duty_roster_bp', __name__)

@duty_roster_bp.route('/duty_roster', methods=['GET'])
@jwt_required()
def get_duty_roster():
    # Only admin/principal/proprietor can view all? For teachers, we need to allow access.
    # We'll allow authenticated users (teachers) to see the roster.
    rosters = DutyRoster.query.order_by(DutyRoster.week_number).all()
    result = []
    for r in rosters:
        result.append({
            'id': r.id,
            'week_number': r.week_number,
            'staff': [{'id': s.id, 'name': s.full_name()} for s in r.staff]
        })
    return jsonify(result), 200
