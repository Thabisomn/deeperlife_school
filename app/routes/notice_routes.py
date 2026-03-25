from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from app import db
from app.models import Notice, NoticeCategory, Staff, User
from datetime import datetime, date
from sqlalchemy import or_, and_

notice_bp = Blueprint('notice_bp', __name__)

# ---------- Helper Functions ----------
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

def get_current_staff_id():
    user_id = get_jwt_identity()
    staff = Staff.query.filter_by(user_id=user_id).first()
    return staff.id if staff else None

# ---------- Notice Categories ----------
@notice_bp.route('/notice/categories', methods=['POST'])
@jwt_required()
def create_category():
    # Only admin/principal/proprietor can create categories
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    if not data or 'name' not in data:
        return jsonify({"error": "Category name required"}), 400

    existing = NoticeCategory.query.filter_by(name=data['name']).first()
    if existing:
        return jsonify({"error": "Category already exists"}), 409

    category = NoticeCategory(
        name=data['name'],
        description=data.get('description')
    )
    db.session.add(category)
    db.session.commit()
    return jsonify({
        "message": "Category created",
        "category": {"id": category.id, "name": category.name}
    }), 201

@notice_bp.route('/notice/categories', methods=['GET'])
@jwt_required()
def get_categories():
    categories = NoticeCategory.query.all()
    result = [{
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "notice_count": c.notices.count()
    } for c in categories]
    return jsonify(result), 200

# ---------- Notices ----------
@notice_bp.route('/notices', methods=['POST'])
@jwt_required()
def create_notice():
    # Only admin, principal, proprietor, teacher (any staff) can post
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    staff_id = get_current_staff_id()
    if not staff_id:
        return jsonify({"error": "Staff record not found for current user"}), 404

    data = request.get_json()
    required = ['title', 'content']
    for f in required:
        if f not in data:
            return jsonify({"error": f"Missing {f}"}), 400

    # Validate category if provided
    if data.get('category_id'):
        cat = NoticeCategory.query.get(data['category_id'])
        if not cat:
            return jsonify({"error": "Category not found"}), 404

    # Parse expiry date if provided
    expiry = None
    if data.get('expiry_date'):
        try:
            expiry = datetime.strptime(data['expiry_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({"error": "Invalid expiry_date format, use YYYY-MM-DD"}), 400

    notice = Notice(
        title=data['title'],
        content=data['content'],
        category_id=data.get('category_id'),
        posted_by=staff_id,
        target_audience=data.get('target_audience', 'all'),
        expiry_date=expiry,
        is_active=data.get('is_active', True)
    )
    db.session.add(notice)
    db.session.commit()

    return jsonify({
        "message": "Notice posted",
        "notice": {
            "id": notice.id,
            "title": notice.title,
            "content": notice.content,
            "category_id": notice.category_id,
            "posted_by": notice.posted_by,
            "posted_date": notice.posted_date.isoformat(),
            "expiry_date": notice.expiry_date.isoformat() if notice.expiry_date else None,
            "target_audience": notice.target_audience,
            "is_active": notice.is_active
        }
    }), 201

@notice_bp.route('/notices', methods=['GET'])
@jwt_required()
def get_notices():
    # All authenticated users can view notices
    # Build base query: active, not expired, and either no expiry or expiry >= today
    today = date.today()
    query = Notice.query.filter(
        Notice.is_active == True,
        or_(Notice.expiry_date == None, Notice.expiry_date >= today)
    )

    # Additional filters
    category_id = request.args.get('category_id', type=int)
    if category_id:
        query = query.filter_by(category_id=category_id)

    target = request.args.get('target')
    if target:
        query = query.filter_by(target_audience=target)

    # Execute query to get notices
    notices = query.order_by(Notice.posted_date.desc()).all()

    result = []
    for n in notices:
        poster_name = n.poster.full_name() if n.poster else "Unknown"
        cat_name = n.category.name if n.category else None
        result.append({
            "id": n.id,
            "title": n.title,
            "content": n.content,
            "category_id": n.category_id,
            "category_name": cat_name,
            "posted_by": n.posted_by,
            "posted_by_name": poster_name,
            "posted_date": n.posted_date.isoformat(),
            "expiry_date": n.expiry_date.isoformat() if n.expiry_date else None,
            "target_audience": n.target_audience,
            "is_active": n.is_active
        })
    return jsonify(result), 200

@notice_bp.route('/notices/<int:notice_id>', methods=['GET'])
@jwt_required()
def get_notice(notice_id):
    notice = Notice.query.get(notice_id)
    if not notice:
        return jsonify({"error": "Notice not found"}), 404

    poster_name = notice.poster.full_name() if notice.poster else "Unknown"
    cat_name = notice.category.name if notice.category else None
    return jsonify({
        "id": notice.id,
        "title": notice.title,
        "content": notice.content,
        "category_id": notice.category_id,
        "category_name": cat_name,
        "posted_by": notice.posted_by,
        "posted_by_name": notice.poster.full_name() if notice.poster else "Unknown",
        "posted_date": notice.posted_date.isoformat(),
        "expiry_date": notice.expiry_date.isoformat() if notice.expiry_date else None,
        "target_audience": notice.target_audience,
        "is_active": notice.is_active
    }), 200

@notice_bp.route('/notices/<int:notice_id>', methods=['PUT'])
@jwt_required()
def update_notice(notice_id):
    # Only the original poster or admin/principal can update
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    notice = Notice.query.get(notice_id)
    if not notice:
        return jsonify({"error": "Notice not found"}), 404

    staff_id = get_current_staff_id()
    # Check if current user is the poster or has elevated role
    if not (staff_id == notice.posted_by or is_allowed_role(['admin', 'principal', 'proprietor'])):
        return jsonify({"error": "You can only edit your own notices"}), 403

    data = request.get_json()
    updatable = ['title', 'content', 'category_id', 'target_audience', 'expiry_date', 'is_active']
    for field in updatable:
        if field in data:
            if field == 'expiry_date' and data[field]:
                try:
                    setattr(notice, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                except ValueError:
                    return jsonify({"error": "Invalid date format"}), 400
            else:
                setattr(notice, field, data[field])

    db.session.commit()
    return jsonify({"message": "Notice updated"}), 200

@notice_bp.route('/notices/<int:notice_id>', methods=['DELETE'])
@jwt_required()
def delete_notice(notice_id):
    # Only admin/principal or the original poster can delete
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    notice = Notice.query.get(notice_id)
    if not notice:
        return jsonify({"error": "Notice not found"}), 404

    staff_id = get_current_staff_id()
    if not (staff_id == notice.posted_by or is_allowed_role(['admin', 'principal', 'proprietor'])):
        return jsonify({"error": "You can only delete your own notices"}), 403

    db.session.delete(notice)
    db.session.commit()
    return jsonify({"message": "Notice deleted"}), 200
