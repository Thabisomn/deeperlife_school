from app import db
from datetime import datetime

class SchoolSettings(db.Model):
    __tablename__ = 'school_settings'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), default='School')
    latitude = db.Column(db.Float, nullable=False, default=0.0)
    longitude = db.Column(db.Float, nullable=False, default=0.0)
    radius_meters = db.Column(db.Float, nullable=False, default=100)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    term_start_date = db.Column(db.Date, nullable=True)
    term_weeks = db.Column(db.Integer, default=13)
    enforce_location = db.Column(db.Boolean, default=True)
