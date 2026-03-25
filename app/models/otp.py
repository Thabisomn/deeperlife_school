from app import db
from datetime import datetime, timedelta
import secrets

class OTP(db.Model):
    __tablename__ = 'otps'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, index=True)
    code = db.Column(db.String(6), nullable=False)  # 6-digit numeric code
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)

    def __init__(self, email, code, expires_in=10):
        self.email = email
        self.code = code
        self.expires_at = datetime.utcnow() + timedelta(minutes=expires_in)

    def is_valid(self):
        return not self.used and datetime.utcnow() < self.expires_at

    @staticmethod
    def generate_code():
        return ''.join(secrets.choice('0123456789') for _ in range(6))
