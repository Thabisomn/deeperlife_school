from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from app import db
from app.models import Staff, StaffClockRecord
from datetime import datetime, date, timedelta
from sqlalchemy import func
from math import radians, sin, cos, sqrt, atan2
from app.models import SchoolSettings
from datetime import datetime, date

staff_clock_bp = Blueprint('staff_clock_bp', __name__)

# Helper: check role
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

# Helper: get staff ID from current user
def get_current_staff():
    user_id = get_jwt_identity()
    staff = Staff.query.filter_by(user_id=user_id).first()
    return staff

def is_within_school(lat, lng):
    settings = SchoolSettings.query.first()
    if not settings or not settings.enforce_location:
        return True  # location not enforced
    # Haversine formula
    R = 6371000  # metres
    lat1 = radians(lat)
    lat2 = radians(settings.latitude)
    delta_lat = radians(lat - settings.latitude)
    delta_lng = radians(lng - settings.longitude)
    a = sin(delta_lat/2)**2 + cos(lat1) * cos(lat2) * sin(delta_lng/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    distance = R * c
    return distance <= settings.radius_meters

# CLOCK IN
@staff_clock_bp.route('/staff/clock-in', methods=['POST'])
@jwt_required()
def clock_in():
    staff = get_current_staff()
    if not staff:
        return jsonify({"error": "Staff record not found for current user"}), 404

    # Check if already clocked in today
    today = date.today()
    open_record = StaffClockRecord.query.filter(
        StaffClockRecord.staff_id == staff.id,
        func.date(StaffClockRecord.clock_in) == today,
        StaffClockRecord.clock_out == None
    ).first()
    if open_record:
        return jsonify({"error": "You are already clocked in. Please clock out first."}), 400

    # Parse JSON request
    data = request.get_json()
    if data is None:
        return jsonify({"error": "Missing JSON body"}), 400

    lat = data.get('lat')
    lng = data.get('lng')
    if lat is None or lng is None:
        return jsonify({"error": "Location required"}), 400

    # Validate location
    if not is_within_school(lat, lng):
        return jsonify({"error": "You must be at school to clock in."}), 403

    now = datetime.now()
    record = StaffClockRecord(
        staff_id=staff.id,
        clock_in=now,
        date=now.date()
    )
    db.session.add(record)
    db.session.commit()

    return jsonify({
        "message": "Clocked in successfully",
        "record": {
            "id": record.id,
            "staff_id": record.staff_id,
            "staff_name": staff.full_name(),
            "clock_in": record.clock_in.isoformat()
        }
    }), 201


# CLOCK OUT
@staff_clock_bp.route('/staff/clock-out', methods=['POST'])
@jwt_required()
def clock_out():
    staff = get_current_staff()
    if not staff:
        return jsonify({"error": "Staff record not found for current user"}), 404

    # Find open record for today
    today = date.today()
    open_record = StaffClockRecord.query.filter(
        StaffClockRecord.staff_id == staff.id,
        func.date(StaffClockRecord.clock_in) == today,
        StaffClockRecord.clock_out == None
    ).first()
    if not open_record:
        return jsonify({"error": "No active clock-in found. Please clock in first."}), 400

    # Parse JSON request
    data = request.get_json()
    if data is None:
        return jsonify({"error": "Missing JSON body"}), 400

    lat = data.get('lat')
    lng = data.get('lng')
    if lat is None or lng is None:
        return jsonify({"error": "Location required"}), 400

    # Validate location
    if not is_within_school(lat, lng):
        return jsonify({"error": "You must be at school to clock out."}), 403

    open_record.clock_out = datetime.now()
    db.session.commit()

    return jsonify({
        "message": "Clocked out successfully",
        "record": {
            "id": open_record.id,
            "clock_in": open_record.clock_in.isoformat(),
            "clock_out": open_record.clock_out.isoformat(),
            "duration_hours": open_record.duration()
        }
    }), 200


# ADMIN: Force clock-out (if someone forgot)
@staff_clock_bp.route('/staff/<int:staff_id>/clock-out', methods=['POST'])
@jwt_required()
def admin_clock_out(staff_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    staff = Staff.query.get(staff_id)
    if not staff:
        return jsonify({"error": "Staff not found"}), 404

    open_record = StaffClockRecord.query.filter(
        StaffClockRecord.staff_id == staff_id,
        StaffClockRecord.clock_out == None
    ).first()
    if not open_record:
        return jsonify({"error": "No active clock-in found for this staff"}), 400

    open_record.clock_out = datetime.now()
    db.session.commit()
    return jsonify({"message": "Staff clocked out by admin", "clock_out": open_record.clock_out.isoformat()}), 200

# GET current status (for logged-in staff)
@staff_clock_bp.route('/staff/clock-status', methods=['GET'])
@jwt_required()
def clock_status():
    staff = get_current_staff()
    if not staff:
        return jsonify({"error": "Staff not found"}), 404

    today = date.today()
    record = StaffClockRecord.query.filter(
        StaffClockRecord.staff_id == staff.id,
        func.date(StaffClockRecord.clock_in) == today
    ).order_by(StaffClockRecord.clock_in.desc()).first()

    if record:
        return jsonify({
            "staff_id": staff.id,
            "staff_name": staff.full_name(),
            "clock_in": record.clock_in.isoformat() if record else None,
            "clock_out": record.clock_out.isoformat() if record and record.clock_out else None,
            "is_clocked_in": record is not None and record.clock_out is None
        }), 200
    else:
        return jsonify({
            "staff_id": staff.id,
            "staff_name": staff.full_name(),
            "clock_in": None,
            "clock_out": None,
            "is_clocked_in": False
        }), 200

# GET clock records for a staff (admin or self)
@staff_clock_bp.route('/staff/<int:staff_id>/records', methods=['GET'])
@jwt_required()
def get_staff_records(staff_id):
    # Only admin or the staff themselves can view
    current_staff = get_current_staff()
    if not (current_staff and (current_staff.id == staff_id or is_allowed_role(['admin', 'principal', 'proprietor']))):
        return jsonify({"error": "Unauthorized"}), 403

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = StaffClockRecord.query.filter_by(staff_id=staff_id)
    if start_date:
        try:
            sd = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(StaffClockRecord.date >= sd)
        except ValueError:
            return jsonify({"error": "Invalid start_date"}), 400
    if end_date:
        try:
            ed = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(StaffClockRecord.date <= ed)
        except ValueError:
            return jsonify({"error": "Invalid end_date"}), 400

    records = query.order_by(StaffClockRecord.clock_in.desc()).all()
    result = []
    for r in records:
        result.append({
            "id": r.id,
            "clock_in": r.clock_in.isoformat(),
            "clock_out": r.clock_out.isoformat() if r.clock_out else None,
            "date": r.date.isoformat(),
            "duration": r.duration(),
            "notes": r.notes
        })
    return jsonify(result), 200

# ADMIN: Get all staff currently clocked in
@staff_clock_bp.route('/staff/clocked-in', methods=['GET'])
@jwt_required()
def currently_clocked_in():
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    open_records = StaffClockRecord.query.filter(StaffClockRecord.clock_out == None).all()
    result = []
    for r in open_records:
        result.append({
            "staff_id": r.staff_id,
            "staff_name": r.staff.full_name(),
            "clock_in": r.clock_in.isoformat()
        })
    return jsonify(result), 200
