from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import SchoolSettings
from datetime import datetime

settings_bp = Blueprint('settings_bp', __name__)

def is_admin():
    claims = get_jwt()
    return claims.get('role') in ['admin', 'principal', 'proprietor']

@settings_bp.route('/settings/school', methods=['GET'])
@jwt_required()
def get_school_settings():
    settings = SchoolSettings.query.first()
    if not settings:
        settings = SchoolSettings(latitude=0.0, longitude=0.0, radius_meters=100)
        db.session.add(settings)
        db.session.commit()
    return jsonify({
        'latitude': settings.latitude,
        'longitude': settings.longitude,
        'radius_meters': settings.radius_meters
    }), 200

@settings_bp.route('/settings/school', methods=['PUT'])
@jwt_required()
def update_school_settings():
    if not is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.get_json()
    settings = SchoolSettings.query.first()
    if not settings:
        settings = SchoolSettings()
        db.session.add(settings)

    if 'latitude' in data:
        settings.latitude = data['latitude']
    if 'longitude' in data:
        settings.longitude = data['longitude']
    if 'radius_meters' in data:
        settings.radius_meters = data['radius_meters']
    if 'enforce_location' in data:
        settings.enforce_location = data['enforce_location']
    if 'term_start_date' in data:
        try:
            settings.term_start_date = datetime.strptime(data['term_start_date'], '%Y-%m-%d').date()
        except:
            pass
    if 'term_weeks' in data:
        settings.term_weeks = data['term_weeks']

    db.session.commit()
    return jsonify({'message': 'Settings updated'}), 200
