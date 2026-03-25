from app import db
from datetime import datetime

class StudentRisk(db.Model):
    __tablename__ = 'student_risks'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    term = db.Column(db.String(20), nullable=False)          # e.g., "Term 1"
    academic_year = db.Column(db.String(9), nullable=False)  # e.g., "2025-2026"
    risk_score = db.Column(db.Float, nullable=False)         # 0.0 to 1.0
    risk_level = db.Column(db.String(20), nullable=False)    # "Low", "Medium", "High"
    factors = db.Column(db.JSON, nullable=True)              # store detailed reasons
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    student = db.relationship('Student', backref='risk_records')

    __table_args__ = (db.UniqueConstraint('student_id', 'term', 'academic_year', name='unique_risk_per_term'),)

    def __repr__(self):
        return f'<Risk {self.student_id} - {self.term}: {self.risk_level}>'

