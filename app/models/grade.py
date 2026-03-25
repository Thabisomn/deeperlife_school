from app import db
from datetime import datetime

class Grade(db.Model):
    __tablename__ = 'grades'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessments.id'), nullable=False)
    score = db.Column(db.Numeric(5, 2), nullable=False)
    remarks = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Ensure a student can't have duplicate grades for the same assessment
    __table_args__ = (db.UniqueConstraint('student_id', 'assessment_id', name='unique_student_assessment'),)

    def __repr__(self):
        return f'<Grade {self.student_id} - {self.assessment_id}: {self.score}>'
