from app import db
from datetime import datetime

class ItemCategory(db.Model):
    __tablename__ = 'item_categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship('Item', backref='category', lazy='dynamic')

    def __repr__(self):
        return f'<Category {self.name}>'

class Item(db.Model):
    __tablename__ = 'items'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500))
    category_id = db.Column(db.Integer, db.ForeignKey('item_categories.id'), nullable=True)
    unit = db.Column(db.String(50))  # e.g., pieces, kg, meters
    current_quantity = db.Column(db.Numeric(10, 2), default=0)
    reorder_level = db.Column(db.Numeric(10, 2), default=0)  # minimum stock before reorder
    cost_price = db.Column(db.Numeric(10, 2))  # purchase price per unit
    selling_price = db.Column(db.Numeric(10, 2))  # if sold
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    movements = db.relationship('StockMovement', backref='item', lazy='dynamic')

    def __repr__(self):
        return f'<Item {self.name}>'
