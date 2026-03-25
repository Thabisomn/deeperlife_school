from app import db
from datetime import datetime

class StockMovement(db.Model):
    __tablename__ = 'stock_movements'

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('items.id'), nullable=False)
    quantity = db.Column(db.Numeric(10, 2), nullable=False)  # positive for addition, negative for removal
    movement_type = db.Column(db.String(50), nullable=False)  # purchase, sale, issuance, adjustment, return
    date = db.Column(db.DateTime, default=datetime.utcnow)
    reference = db.Column(db.String(100))  # e.g., invoice number, requisition ID
    notes = db.Column(db.String(500))
    created_by = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)  # staff who recorded
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    recorder = db.relationship('Staff', foreign_keys=[created_by])

    def __repr__(self):
        return f'<Movement {self.movement_type} {self.quantity} of item {self.item_id}>'
