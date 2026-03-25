from app import db
from datetime import datetime

class ProjectSkill(db.Model):
    __tablename__ = 'project_skills'

    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessments.id'), nullable=False)
    skill_name = db.Column(db.String(100), nullable=False)   # e.g., "Planning", "Craftsmanship"
    max_score = db.Column(db.Numeric(5, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    assessment = db.relationship('Assessment', backref='skills')
