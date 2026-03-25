from app import db
from datetime import datetime

class LessonPlan(db.Model):
    __tablename__ = 'lesson_plans'
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    topic = db.Column(db.String(200), nullable=False)
    sub_topic = db.Column(db.String(200))
    date = db.Column(db.Date, nullable=False)
    duration = db.Column(db.String(50))
    objectives = db.Column(db.Text)
    materials = db.Column(db.Text)
    teaching_steps = db.Column(db.Text)
    assessment = db.Column(db.Text)
    reflection = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    teacher = db.relationship('Staff', backref='lesson_plans')
    subject = db.relationship('Subject', backref='lesson_plans')
    class_ = db.relationship('Class', backref='lesson_plans')
