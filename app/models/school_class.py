from app import db
from datetime import datetime

class Class(db.Model):
    __tablename__ = 'classes'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    academic_year = db.Column(db.String(9), nullable=False)
    class_teacher_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)
    assistant_teacher_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships – no backrefs here
    students = db.relationship('Student', backref='class', lazy='dynamic')
    subjects = db.relationship('Subject', backref='class', lazy='dynamic')
    class_teacher = db.relationship('Staff', foreign_keys=[class_teacher_id])
    assistant_teacher = db.relationship('Staff', foreign_keys=[assistant_teacher_id])

    def __repr__(self):
        return f'<Class {self.name} ({self.academic_year})>'
