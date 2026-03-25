from flask import Blueprint, render_template, session, redirect, url_for

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    return render_template('index.html',
                           email=session.get('user_email'),
                           role=session.get('user_role'))

from flask import request, render_template
from app.models import Student, Staff, Class, Subject, Notice, Invoice
from sqlalchemy import or_

@main_bp.route('/search')
def search():
    if 'access_token' not in session:
        return redirect(url_for('auth.login_page'))
    q = request.args.get('q', '').strip()
    if not q:
        return render_template('search/results.html', results={}, query=q)

    role = session.get('user_role')
    results = {}

    # Students (everyone can see)
    students = Student.query.filter(
        or_(
            Student.first_name.ilike(f'%{q}%'),
            Student.last_name.ilike(f'%{q}%'),
            Student.guardian_name.ilike(f'%{q}%')
        )
    ).limit(20).all()
    results['students'] = students

    # Staff (everyone can see, maybe restrict some fields later)
    staff = Staff.query.filter(
        or_(
            Staff.first_name.ilike(f'%{q}%'),
            Staff.last_name.ilike(f'%{q}%')
        )
    ).limit(20).all()
    results['staff'] = staff

    # Classes (everyone)
    classes = Class.query.filter(Class.name.ilike(f'%{q}%')).limit(20).all()
    results['classes'] = classes

    # Subjects (everyone)
    subjects = Subject.query.filter(Subject.name.ilike(f'%{q}%')).limit(20).all()
    results['subjects'] = subjects

    # Notices (everyone)
    notices = Notice.query.filter(
        or_(
            Notice.title.ilike(f'%{q}%'),
            Notice.content.ilike(f'%{q}%')
        )
    ).limit(20).all()
    results['notices'] = notices

    # Invoices (only admin, principal, proprietor, accountant)
    if role in ['admin', 'principal', 'proprietor', 'accountant']:
        # Search by invoice ID, student name, or description
        invoices = Invoice.query.join(Invoice.student).filter(
            or_(
                Invoice.id == (int(q) if q.isdigit() else -1),
                Invoice.description.ilike(f'%{q}%'),
                Student.first_name.ilike(f'%{q}%'),
                Student.last_name.ilike(f'%{q}%')
            )
        ).limit(20).all()
        results['invoices'] = invoices

    return render_template('search/results.html', results=results, query=q)
