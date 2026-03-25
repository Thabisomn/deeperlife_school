from app import db
from datetime import datetime

class StudentComment(db.Model):
    __tablename__ = 'student_comments'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    term = db.Column(db.String(20), nullable=False)          # e.g., "Term 1"
    academic_year = db.Column(db.String(9), nullable=False)  # e.g., "2025-2026"
    comment = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    student = db.relationship('Student', backref='comments')

    __table_args__ = (db.UniqueConstraint('student_id', 'term', 'academic_year', name='unique_student_term_year'),)

    def __repr__(self):
        return f'<Comment for student {self.student_id} - {self.term}>'
