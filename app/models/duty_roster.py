from app import db
from datetime import datetime

duty_roster_staff = db.Table('duty_roster_staff',
    db.Column('duty_roster_id', db.Integer, db.ForeignKey('duty_roster.id'), primary_key=True),
    db.Column('staff_id', db.Integer, db.ForeignKey('staff.id'), primary_key=True)
)

class DutyRoster(db.Model):
    __tablename__ = 'duty_roster'
    id = db.Column(db.Integer, primary_key=True)
    week_number = db.Column(db.Integer, nullable=False, unique=True)
    staff = db.relationship('Staff', secondary=duty_roster_staff, backref='duties')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
