from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from app import db
from app.models import StudentAttendance, Student, Staff, User
from app.utils.email import send_email
from datetime import datetime, timedelta
from sqlalchemy import func

attendance_bp = Blueprint('attendance_bp', __name__)

# Helper function to check role permissions
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

# Helper to get staff ID from current user (if they are staff)
def get_current_staff_id():
    user_id = get_jwt_identity()
    staff = Staff.query.filter_by(user_id=user_id).first()
    return staff.id if staff else None

# Function to send attendance notifications
def send_attendance_notifications(student, date_str, status, remarks, action="marked"):
    # To student's user account if exists
    if student.user_id:
        user = User.query.get(student.user_id)
        if user and user.email:
            send_email(
                subject=f"Attendance Update for {student.full_name()}",
                recipient=user.email,
                body=f"Hello {student.full_name()},\n\nYour attendance for {date_str} has been {action} as: {status}.\nRemarks: {remarks}\n\nLogin to view details."
            )
    # To parent if linked
    if student.parent_id:
        parent = User.query.get(student.parent_id)
        if parent and parent.email:
            send_email(
                subject=f"Attendance Update for {student.full_name()}",
                recipient=parent.email,
                body=f"Hello,\n\nAttendance for {student.full_name()} on {date_str} has been {action} as: {status}.\nRemarks: {remarks}\n\nLogin to the parent portal."
            )

# CREATE: Mark attendance for a student (single)
@attendance_bp.route('/attendance', methods=['POST'])
@jwt_required()
def mark_attendance():
    # Allowed: admin, principal, proprietor, teacher
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    required_fields = ['student_id', 'date', 'status']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing {field}"}), 400

    # Validate student
    student = Student.query.get(data['student_id'])
    if not student:
        return jsonify({"error": "Student not found"}), 404

    # Validate date
    try:
        att_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date, use YYYY-MM-DD"}), 400

    # Check if already marked for that date
    existing = StudentAttendance.query.filter_by(
        student_id=data['student_id'], date=att_date
    ).first()
    if existing:
        return jsonify({"error": "Attendance already marked for this date"}), 409

    # Get recorder (if staff)
    recorder_id = get_current_staff_id() if is_allowed_role(['teacher']) else None

    attendance = StudentAttendance(
        student_id=data['student_id'],
        date=att_date,
        status=data['status'],
        remarks=data.get('remarks'),
        recorded_by=recorder_id
    )
    db.session.add(attendance)
    db.session.commit()

    # Send notifications
    send_attendance_notifications(student, data['date'], data['status'], data.get('remarks', ''), action="marked")

    return jsonify({
        "message": "Attendance marked",
        "attendance": {
            "id": attendance.id,
            "student_id": attendance.student_id,
            "date": attendance.date.isoformat(),
            "status": attendance.status,
            "remarks": attendance.remarks
        }
    }), 201

# CREATE: Bulk mark attendance for a class on a date
@attendance_bp.route('/attendance/bulk', methods=['POST'])
@jwt_required()
def bulk_mark_attendance():
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    required_fields = ['class_id', 'date', 'records']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing {field}"}), 400

    try:
        att_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date"}), 400

    # Get all students in the class
    class_id = data['class_id']
    students = Student.query.filter_by(class_id=class_id).all()
    student_ids = [s.id for s in students]

    records = data['records']
    created = []
    errors = []
    for rec in records:
        if 'student_id' not in rec or 'status' not in rec:
            errors.append({"error": "Missing student_id or status", "record": rec})
            continue
        if rec['student_id'] not in student_ids:
            errors.append({"error": "Student not in this class", "student_id": rec['student_id']})
            continue
        # Check duplicate
        existing = StudentAttendance.query.filter_by(
            student_id=rec['student_id'], date=att_date
        ).first()
        if existing:
            errors.append({"error": "Already marked", "student_id": rec['student_id']})
            continue

        attendance = StudentAttendance(
            student_id=rec['student_id'],
            date=att_date,
            status=rec['status'],
            remarks=rec.get('remarks')
        )
        db.session.add(attendance)
        created.append(rec['student_id'])

        # Send notification for each student
        student = Student.query.get(rec['student_id'])
        if student:
            send_attendance_notifications(student, data['date'], rec['status'], rec.get('remarks', ''), action="marked")

    db.session.commit()
    return jsonify({
        "message": f"Marked {len(created)} attendance records",
        "created_count": len(created),
        "errors": errors
    }), 201

# READ: Get attendance for a student (with date range)
@attendance_bp.route('/attendance/student/<int:student_id>', methods=['GET'])
@jwt_required()
def get_student_attendance(student_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = StudentAttendance.query.filter_by(student_id=student_id)
    if start_date:
        try:
            sd = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(StudentAttendance.date >= sd)
        except ValueError:
            return jsonify({"error": "Invalid start_date"}), 400
    if end_date:
        try:
            ed = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(StudentAttendance.date <= ed)
        except ValueError:
            return jsonify({"error": "Invalid end_date"}), 400

    records = query.order_by(StudentAttendance.date.desc()).all()
    result = [{
        "id": r.id,
        "date": r.date.isoformat(),
        "status": r.status,
        "remarks": r.remarks,
        "recorded_by": r.recorded_by
    } for r in records]

    # Optionally compute summary
    total = len(records)
    present = sum(1 for r in records if r.status == 'present')
    absent = sum(1 for r in records if r.status == 'absent')
    late = sum(1 for r in records if r.status == 'late')
    excused = sum(1 for r in records if r.status == 'excused')

    return jsonify({
        "student_id": student_id,
        "records": result,
        "summary": {
            "total": total,
            "present": present,
            "absent": absent,
            "late": late,
            "excused": excused,
            "attendance_percentage": round((present + late) / total * 100, 2) if total else 0
        }
    }), 200

# READ: Get attendance for a class on a specific date
@attendance_bp.route('/attendance/class/<int:class_id>', methods=['GET'])
@jwt_required()
def get_class_attendance(class_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    date_str = request.args.get('date')
    if not date_str:
        return jsonify({"error": "Missing date parameter"}), 400
    try:
        att_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Invalid date"}), 400

    # Get all students in class
    students = Student.query.filter_by(class_id=class_id).all()
    # Get attendance records for that date
    records = StudentAttendance.query.filter(
        StudentAttendance.student_id.in_([s.id for s in students]),
        StudentAttendance.date == att_date
    ).all()
    # Map for quick lookup
    record_map = {r.student_id: r for r in records}
    result = []
    for s in students:
        if s.id in record_map:
            r = record_map[s.id]
            result.append({
                "student_id": s.id,
                "student_name": s.full_name(),
                "status": r.status,
                "remarks": r.remarks,
                "attendance_id": r.id
            })
        else:
            result.append({
                "student_id": s.id,
                "student_name": s.full_name(),
                "status": None,
                "remarks": None,
                "attendance_id": None
            })
    return jsonify({
        "class_id": class_id,
        "date": att_date.isoformat(),
        "attendance": result
    }), 200

# UPDATE: Modify an attendance record
@attendance_bp.route('/attendance/<int:attendance_id>', methods=['PUT'])
@jwt_required()
def update_attendance(attendance_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    attendance = StudentAttendance.query.get(attendance_id)
    if not attendance:
        return jsonify({"error": "Record not found"}), 404

    data = request.get_json()
    changes = {}
    if 'status' in data:
        old_status = attendance.status
        attendance.status = data['status']
        changes['status'] = (old_status, data['status'])
    if 'remarks' in data:
        attendance.remarks = data['remarks']
    db.session.commit()

    # Send notifications if status changed
    if changes:
        student = Student.query.get(attendance.student_id)
        if student:
            send_attendance_notifications(
                student,
                attendance.date.isoformat(),
                attendance.status,
                attendance.remarks or '',
                action="updated"
            )

    return jsonify({"message": "Attendance updated"}), 200

# DELETE: Remove an attendance record
@attendance_bp.route('/attendance/<int:attendance_id>', methods=['DELETE'])
@jwt_required()
def delete_attendance(attendance_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    attendance = StudentAttendance.query.get(attendance_id)
    if not attendance:
        return jsonify({"error": "Record not found"}), 404
    db.session.delete(attendance)
    db.session.commit()
    return jsonify({"message": "Attendance deleted"}), 200
