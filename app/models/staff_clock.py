from app import db
from datetime import datetime

class StaffClockRecord(db.Model):
    __tablename__ = 'staff_clock_records'

    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)
    clock_in = db.Column(db.DateTime, nullable=False)
    clock_out = db.Column(db.DateTime, nullable=True)
    date = db.Column(db.Date, nullable=False)  # derived from clock_in for easy querying
    notes = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    staff = db.relationship('Staff', backref='clock_records')

    def duration(self):
        if self.clock_out:
            return (self.clock_out - self.clock_in).total_seconds() / 3600  # hours
        return None

    def __repr__(self):
        return f'<StaffClock {self.staff_id} {self.clock_in}>'
