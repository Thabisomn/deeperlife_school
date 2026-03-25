from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

totp_secret = db.Column(db.String(32), nullable=True)
totp_enabled = db.Column(db.Boolean, default=False)

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(50), nullable=True)
    last_name = db.Column(db.String(50), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # proprietor, principal, admin, accountant, teacher
    active = db.Column(db.Boolean, default=True)
    confirmed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships (will be populated later)
    staff_profile = db.relationship('Staff', backref='user', uselist=False, cascade='all, delete-orphan')
    student_profile = db.relationship('Student',
                                      foreign_keys='Student.user_id',
                                      backref='user',
                                      uselist=False,
                                      cascade='all, delete-orphan')

    children = db.relationship('Student',
                               foreign_keys='Student.parent_id',
                               backref='guardian',  # different backref name
                               lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email}>'
