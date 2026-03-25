from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests

library_pages_bp = Blueprint('library', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

def headers():
    return {'Authorization': f'Bearer {session.get("access_token")}'}

def fetch_subjects():
    resp = requests.get(f'{API_BASE}/subjects', headers=headers())
    return resp.json() if resp.status_code == 200 else []

def fetch_classes():
    resp = requests.get(f'{API_BASE}/classes', headers=headers())
    return resp.json() if resp.status_code == 200 else []

# List books (teacher and above)
@library_pages_bp.route('/library')
def list_books():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    # Allow teachers, admin, etc.
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor', 'teacher']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Get filters from query string
    subject_id = request.args.get('subject_id', type=int)
    class_id = request.args.get('class_id', type=int)
    search = request.args.get('q', '')
    url = f'{API_BASE}/library/books'
    params = {}
    if subject_id:
        params['subject_id'] = subject_id
    if class_id:
        params['class_id'] = class_id
    if search:
        params['q'] = search
    resp = requests.get(url, params=params, headers=headers())
    books = resp.json() if resp.status_code == 200 else []
    # For filters dropdown
    subjects = fetch_subjects()
    classes = fetch_classes()
    return render_template('library/list.html', books=books, subjects=subjects, classes=classes,
                           selected_subject=subject_id, selected_class=class_id, search=search)

# Book details
@library_pages_bp.route('/library/book/<int:book_id>')
def book_detail(book_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    resp = requests.get(f'{API_BASE}/library/books/{book_id}', headers=headers())
    if resp.status_code != 200:
        flash('Book not found', 'danger')
        return redirect(url_for('library.list_books'))
    book = resp.json()
    return render_template('library/detail.html', book=book)

# Admin: list all books with edit/delete
@library_pages_bp.route('/library/admin')
def admin_books():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    resp = requests.get(f'{API_BASE}/library/books', headers=headers())
    books = resp.json() if resp.status_code == 200 else []
    return render_template('library/admin.html', books=books)

# Create book (admin)
@library_pages_bp.route('/library/create', methods=['GET', 'POST'])
def create_book():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        data = {
            'title': request.form['title'],
            'author': request.form.get('author') or None,
            'isbn': request.form.get('isbn') or None,
            'publisher': request.form.get('publisher') or None,
            'year': request.form.get('year') or None,
            'edition': request.form.get('edition') or None,
            'description': request.form.get('description') or None,
            'quantity': request.form.get('quantity', 1),
            'cover': request.form.get('cover') or None,
            'subject_id': request.form.get('subject_id') or None,
            'class_id': request.form.get('class_id') or None
        }
        resp = requests.post(f'{API_BASE}/library/books', json=data, headers=headers())
        if resp.status_code == 201:
            flash('Book created successfully', 'success')
            return redirect(url_for('library.admin_books'))
        else:
            flash('Error creating book', 'danger')
    # GET: show form
    subjects = fetch_subjects()
    classes = fetch_classes()
    return render_template('library/form.html', title='Add Book', book={}, subjects=subjects, classes=classes)

# Edit book (admin)
@library_pages_bp.route('/library/edit/<int:book_id>', methods=['GET', 'POST'])
def edit_book(book_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        data = {
            'title': request.form['title'],
            'author': request.form.get('author') or None,
            'isbn': request.form.get('isbn') or None,
            'publisher': request.form.get('publisher') or None,
            'year': request.form.get('year') or None,
            'edition': request.form.get('edition') or None,
            'description': request.form.get('description') or None,
            'quantity': request.form.get('quantity', 1),
            'cover': request.form.get('cover') or None,
            'subject_id': request.form.get('subject_id') or None,
            'class_id': request.form.get('class_id') or None
        }
        resp = requests.put(f'{API_BASE}/library/books/{book_id}', json=data, headers=headers())
        if resp.status_code == 200:
            flash('Book updated successfully', 'success')
            return redirect(url_for('library.admin_books'))
        else:
            flash('Error updating book', 'danger')
    # GET: fetch book data
    resp = requests.get(f'{API_BASE}/library/books/{book_id}', headers=headers())
    if resp.status_code != 200:
        flash('Book not found', 'danger')
        return redirect(url_for('library.admin_books'))
    book = resp.json()
    subjects = fetch_subjects()
    classes = fetch_classes()
    return render_template('library/form.html', title='Edit Book', book=book, subjects=subjects, classes=classes)

# Delete book (admin)
@library_pages_bp.route('/library/delete/<int:book_id>', methods=['POST'])
def delete_book(book_id):
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    resp = requests.delete(f'{API_BASE}/library/books/{book_id}', headers=headers())
    if resp.status_code == 200:
        flash('Book deleted', 'success')
    else:
        flash('Error deleting book', 'danger')
    return redirect(url_for('library.admin_books'))

import csv
import io

@library_pages_bp.route('/library/import', methods=['GET', 'POST'])
def import_books():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    role = session.get('user_role')
    if role not in ['admin', 'principal', 'proprietor']:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        file = request.files.get('csv_file')
        if not file:
            flash('No file uploaded.', 'danger')
            return redirect(url_for('library.import_books'))

        # Parse CSV
        stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
        csv_input = csv.DictReader(stream)
        books_created = 0
        errors = []

        for row in csv_input:
            # Map subject name to id
            subject_name = row.get('subject_name') or row.get('subject')
            subject_id = None
            if subject_name:
                subject = Subject.query.filter_by(name=subject_name).first()
                if subject:
                    subject_id = subject.id
                else:
                    errors.append(f"Subject '{subject_name}' not found for book '{row.get('title')}'")
                    continue

            # Map class name to id
            class_name = row.get('class_name') or row.get('class')
            class_id = None
            if class_name:
                cls = Class.query.filter_by(name=class_name).first()
                if cls:
                    class_id = cls.id
                else:
                    errors.append(f"Class '{class_name}' not found for book '{row.get('title')}'")
                    continue

            # Create book
            book = Book(
                title=row.get('title'),
                author=row.get('author'),
                isbn=row.get('isbn'),
                publisher=row.get('publisher'),
                year=row.get('year'),
                edition=row.get('edition'),
                description=row.get('description'),
                quantity=int(row.get('quantity', 1)),
                cover=row.get('cover'),
                subject_id=subject_id,
                class_id=class_id
            )
            db.session.add(book)
            books_created += 1

        db.session.commit()
        flash(f'Imported {books_created} books. Errors: {len(errors)}', 'success' if books_created else 'danger')
        if errors:
            flash('Errors: ' + '; '.join(errors[:5]), 'warning')
        return redirect(url_for('library.admin_books'))

    # GET: show form
    return render_template('library/import.html')
