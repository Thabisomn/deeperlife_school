from app import db
from datetime import datetime

class ProjectSkillGrade(db.Model):
    __tablename__ = 'project_skill_grades'

    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey('project_skills.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    score = db.Column(db.Numeric(5, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    skill = db.relationship('ProjectSkill', backref='grades')
    student = db.relationship('Student', backref='project_grades')
