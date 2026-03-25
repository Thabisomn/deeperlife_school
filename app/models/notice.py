from app import db
from datetime import datetime

class NoticeCategory(db.Model):
    __tablename__ = 'notice_categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    notices = db.relationship('Notice', backref='category', lazy='dynamic')

    def __repr__(self):
        return f'<NoticeCategory {self.name}>'

class Notice(db.Model):
    __tablename__ = 'notices'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('notice_categories.id'), nullable=True)
    posted_by = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)  # staff who posted
    target_audience = db.Column(db.String(50), default='all')  # all, students, teachers, parents
    posted_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.Date, nullable=True)  # if set, notice expires
    is_active = db.Column(db.Boolean, default=True)  # can be manually deactivated
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    poster = db.relationship('Staff', foreign_keys=[posted_by])

    def __repr__(self):
        return f'<Notice {self.title}>'
