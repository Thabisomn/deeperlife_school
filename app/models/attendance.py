from app import db
from datetime import datetime

class StudentAttendance(db.Model):
    __tablename__ = 'student_attendance'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)  # present, absent, late, excused
    remarks = db.Column(db.String(200))
    recorded_by = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)  # staff who marked
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    student = db.relationship('Student', backref='attendance_records')
    recorder = db.relationship('Staff', foreign_keys=[recorded_by])

    __table_args__ = (db.UniqueConstraint('student_id', 'date', name='unique_student_date'),)

    def __repr__(self):
        return f'<Attendance {self.student_id} on {self.date}: {self.status}>'
