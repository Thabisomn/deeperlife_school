from app import db
from datetime import datetime

class Staff(db.Model):
    __tablename__ = 'staff'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.String(200))
    date_hired = db.Column(db.Date, nullable=False)
    salary = db.Column(db.Numeric(10, 2))
    gender = db.Column(db.String(10), nullable=True)  # 'male' or 'female'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships – no backrefs to avoid conflicts
    class_teacher_of = db.relationship(
        'Class',
        foreign_keys='Class.class_teacher_id',
        lazy='dynamic'
    )
    assistant_teacher_of = db.relationship(
        'Class',
        foreign_keys='Class.assistant_teacher_id',
        lazy='dynamic'
    )
    subjects_taught = db.relationship('Subject', backref='teacher', lazy='dynamic')

    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __repr__(self):
        return f'<Staff {self.full_name()}>'
