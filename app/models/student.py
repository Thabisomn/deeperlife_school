from app import db
from datetime import datetime

class Student(db.Model):
    __tablename__ = 'students'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=True)  # nullable if no login
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date)
    address = db.Column(db.String(200))
    guardian_name = db.Column(db.String(100))
    guardian_phone = db.Column(db.String(20))
    enrollment_date = db.Column(db.Date, nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=True)  # will be set after Class model
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    parent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    parent = db.relationship('User', foreign_keys=[parent_id])

    # Background and health information
    medical_conditions = db.Column(db.Text, nullable=True)        # e.g., asthma, allergies
    disabilities = db.Column(db.Text, nullable=True)              # e.g., visual impairment, hearing impairment
    learning_difficulties = db.Column(db.Text, nullable=True)     # e.g., dyslexia, ADHD
    socio_economic_status = db.Column(db.String(50), nullable=True)  # e.g., Low, Medium, High (optional)
    special_education_needs = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text, nullable=True)                     # general notes for teachers
    # Background information for early warning
    is_orphan = db.Column(db.Boolean, default=False)
    disability = db.Column(db.String(100), nullable=True)          # e.g., 'visual', 'hearing', 'physical', 'intellectual'
    medical_conditions = db.Column(db.Text, nullable=True)         # e.g., asthma, epilepsy
    socioeconomic_status = db.Column(db.String(50), nullable=True) # 'low', 'medium', 'high'
    special_education_needs = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text, nullable=True)                      # general comments
    
    # Relationships
    grades = db.relationship('Grade', backref='student', lazy='dynamic')
    invoices = db.relationship('Invoice', backref='student', lazy='dynamic')

    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __repr__(self):
        return f'<Student {self.full_name()}>'
    is_repeat_defaulter = db.Column(db.Boolean, default=False)

    def days_overdue(self):
        """Return total days overdue across all unpaid invoices."""
        from app.models import Invoice
        today = date.today()
        total = 0
        for inv in Invoice.query.filter_by(student_id=self.id, status='pending').all():
            if inv.due_date < today:
                total += (today - inv.due_date).days
        return total
