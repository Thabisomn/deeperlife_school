from app import db
from datetime import datetime

class SubjectTeacherAssignment(db.Model):
    __tablename__ = 'subject_teacher_assignments'

    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    class_ = db.relationship('Class', backref='subject_assignments')
    subject = db.relationship('Subject', backref='teacher_assignments')
    teacher = db.relationship('Staff', backref='subject_assignments')

    __table_args__ = (db.UniqueConstraint('class_id', 'subject_id', 'teacher_id', name='unique_class_subject_teacher'),)

    def __repr__(self):
        return f'<Assignment class={self.class_id} subject={self.subject_id} teacher={self.teacher_id}>'
