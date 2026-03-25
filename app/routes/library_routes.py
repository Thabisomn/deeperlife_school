from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Book, Subject, Class
from datetime import datetime

library_bp = Blueprint('library_bp', __name__)

def is_allowed_role(allowed_roles):
    claims = get_jwt()
    return claims.get('role') in allowed_roles

# GET all books (with optional filters)
@library_bp.route('/library/books', methods=['GET'])
@jwt_required()
def get_books():
    subject_id = request.args.get('subject_id', type=int)
    class_id = request.args.get('class_id', type=int)
    search = request.args.get('q', '')
    query = Book.query
    if subject_id:
        query = query.filter_by(subject_id=subject_id)
    if class_id:
        query = query.filter_by(class_id=class_id)
    if search:
        query = query.filter(
            Book.title.ilike(f'%{search}%') |
            Book.author.ilike(f'%{search}%')
        )
    books = query.all()
    result = []
    for b in books:
        result.append({
            'id': b.id,
            'title': b.title,
            'author': b.author,
            'isbn': b.isbn,
            'publisher': b.publisher,
            'year': b.year,
            'edition': b.edition,
            'description': b.description,
            'quantity': b.quantity,
            'cover': b.cover,
            'subject_id': b.subject_id,
            'subject_name': b.subject.name if b.subject else None,
            'class_id': b.class_id,
            'class_name': b.class_.name if b.class_ else None,
            'created_at': b.created_at.isoformat() if b.created_at else None
        })
    return jsonify(result), 200

# GET single book
@library_bp.route('/library/books/<int:book_id>', methods=['GET'])
@jwt_required()
def get_book(book_id):
    book = Book.query.get(book_id)
    if not book:
        return jsonify({'error': 'Book not found'}), 404
    return jsonify({
        'id': book.id,
        'title': book.title,
        'author': book.author,
        'isbn': book.isbn,
        'publisher': book.publisher,
        'year': book.year,
        'edition': book.edition,
        'description': book.description,
        'quantity': book.quantity,
        'cover': book.cover,
        'subject_id': book.subject_id,
        'subject_name': book.subject.name if book.subject else None,
        'class_id': book.class_id,
        'class_name': book.class_.name if book.class_ else None,
        'created_at': book.created_at.isoformat() if book.created_at else None,
        'updated_at': book.updated_at.isoformat() if book.updated_at else None
    }), 200

# CREATE book (admin only)
@library_bp.route('/library/books', methods=['POST'])
@jwt_required()
def create_book():
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.get_json()
    required = ['title']
    for f in required:
        if f not in data:
            return jsonify({'error': f'Missing {f}'}), 400
    book = Book(
        title=data['title'],
        author=data.get('author'),
        isbn=data.get('isbn'),
        publisher=data.get('publisher'),
        year=data.get('year'),
        edition=data.get('edition'),
        description=data.get('description'),
        quantity=data.get('quantity', 1),
        cover=data.get('cover'),
        subject_id=data.get('subject_id'),
        class_id=data.get('class_id')
    )
    db.session.add(book)
    db.session.commit()
    return jsonify({'message': 'Book created', 'id': book.id}), 201

# UPDATE book (admin only)
@library_bp.route('/library/books/<int:book_id>', methods=['PUT'])
@jwt_required()
def update_book(book_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({'error': 'Unauthorized'}), 403
    book = Book.query.get(book_id)
    if not book:
        return jsonify({'error': 'Book not found'}), 404
    data = request.get_json()
    updatable = ['title', 'author', 'isbn', 'publisher', 'year', 'edition',
                 'description', 'quantity', 'cover', 'subject_id', 'class_id']
    for field in updatable:
        if field in data:
            setattr(book, field, data[field])
    db.session.commit()
    return jsonify({'message': 'Book updated'}), 200

# DELETE book (admin only)
@library_bp.route('/library/books/<int:book_id>', methods=['DELETE'])
@jwt_required()
def delete_book(book_id):
    if not is_allowed_role(['admin', 'principal', 'proprietor']):
        return jsonify({'error': 'Unauthorized'}), 403
    book = Book.query.get(book_id)
    if not book:
        return jsonify({'error': 'Book not found'}), 404
    db.session.delete(book)
    db.session.commit()
    return jsonify({'message': 'Book deleted'}), 200
