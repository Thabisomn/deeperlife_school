from app import db
from datetime import datetime

class Assessment(db.Model):
    __tablename__ = 'assessments'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    max_score = db.Column(db.Numeric(5, 2), nullable=False)
    term = db.Column(db.String(20), nullable=False)       # e.g., "Term 1", "Term 2"
    academic_year = db.Column(db.String(9), nullable=False)  # e.g., "2025-2026"
    is_project = db.Column(db.Boolean, default=False)      # true for Arts & Entrepreneurship projects
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    grades = db.relationship('Grade', backref='assessment', lazy='dynamic')
    subject = db.relationship('Subject', back_populates='assessments')
    def __repr__(self):
        return f'<Assessment {self.name} - {self.term}>'
