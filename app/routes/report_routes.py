from app.models import Student, Grade, Assessment
from flask import Blueprint, request, jsonify, render_template, make_response
from flask_jwt_extended import jwt_required, get_jwt
from weasyprint import HTML
from app import db
from app.models import Student, Grade
from datetime import datetime
import io
from collections import defaultdict
report_bp = Blueprint('report_bp', __name__)

# Helper function to check role permissions
def is_allowed_role(allowed_roles):
    claims = get_jwt()
    user_role = claims.get('role')
    return user_role in allowed_roles

@report_bp.route('/reports/student/<int:student_id>', methods=['GET'])
@jwt_required()
def generate_report_card(student_id):
    # Allow teachers, admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    # Optional query parameter: term (e.g., 'Term 1')
    term = request.args.get('term', 'Term 1')
    
    # Get all grades for this student where assessment term matches
    grades = Grade.query.join(Grade.assessment).filter(
        Grade.student_id == student_id,
        Assessment.term == term
    ).all()

    if not grades:
        return jsonify({"error": f"No grades found for {term}"}), 404

    # Calculate totals
    total_score = sum(g.score for g in grades)
    total_max = sum(g.assessment.max_score for g in grades)
    average_pct = (total_score / total_max * 100) if total_max > 0 else 0

    # Prepare context for template
    context = {
        "student": student,
        "grades": grades,
        "term": term,
        "academic_year": "2025-2026",  # You can make this dynamic
        "total_score": total_score,
        "total_max": total_max,
        "average_pct": average_pct,
        "generation_date": datetime.now().strftime("%Y-%m-%d %H:%M")
    }

@report_bp.route('/reports/student/<int:student_id>/modern', methods=['GET'])
@jwt_required()
def generate_modern_report_card(student_id):
    # Allow teachers, admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    term = request.args.get('term', 'Term 1')
    year = request.args.get('year', '2025-2026')

    # Get grades for this student in the given term
    grades = Grade.query.join(Grade.assessment).filter(
        Grade.student_id == student_id,
        Assessment.term == term,
        Assessment.academic_year == year
    ).all()

    if not grades:
        return jsonify({"error": f"No grades found for {term} {year}"}), 404

    # Calculate totals and averages
    total_score = sum(g.score for g in grades)
    total_max = sum(g.assessment.max_score for g in grades)
    average_pct = (total_score / total_max * 100) if total_max > 0 else 0

    # Get comment for this term
    comment_obj = StudentComment.query.filter_by(
        student_id=student_id,
        term=term,
        academic_year=year
    ).first()
    comment = comment_obj.comment if comment_obj else "No comment entered."

    # Prepare subject data
    subjects_data = []
    for g in grades:
        subjects_data.append({
            'subject': g.assessment.subject.name,
            'assessment': g.assessment.name,
            'score': g.score,
            'max_score': g.assessment.max_score,
            'percentage': (g.score / g.assessment.max_score * 100) if g.assessment.max_score else 0
        })

    # Render HTML
    html = render_template('reports/modern_report.html',
                           student=student,
                           term=term,
                           year=year,
                           grades=subjects_data,
                           total_score=total_score,
                           total_max=total_max,
                           average_pct=average_pct,
                           comment=comment,
                           now=datetime.now)

    # Generate PDF if WeasyPrint is available
    if WEASYPRINT_AVAILABLE:
        pdf = HTML(string=html).write_pdf()
        response = make_response(pdf)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'inline; filename=report_{student_id}_{term}.pdf'
        return response
    else:
        return html

    # Render HTML
    html = render_template('reports/report_card.html', **context)

    # Generate PDF
    pdf = HTML(string=html).write_pdf()

    # Create response
    response = make_response(pdf)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'inline; filename=report_card_{student_id}.pdf'
    return response

@report_bp.route('/reports/student/<int:student_id>/lower', methods=['GET'])
@jwt_required()
def generate_lower_report(student_id):
    # Allow teachers, admin, principal, proprietor
    if not is_allowed_role(['admin', 'principal', 'proprietor', 'teacher']):
        return jsonify({"error": "Unauthorized"}), 403

    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    term = request.args.get('term', 'Term 1')
    year = request.args.get('year', '2025-2026')

    # Get all grades for this student in the given term
    grades = Grade.query.join(Grade.assessment).filter(
        Grade.student_id == student_id,
        Assessment.term == term,
        Assessment.academic_year == year
    ).all()

    if not grades:
        return jsonify({"error": f"No grades found for {term} {year}"}), 404

    # Organise grades by subject and subcategory (based on assessment name)
    # We assume assessment names follow a convention like "Subject - Subcategory"
    subjects = defaultdict(list)
    for g in grades:
        parts = g.assessment.name.split(' - ', 1)
        subject = parts[0] if len(parts) > 1 else 'Other'
        sub = parts[1] if len(parts) > 1 else g.assessment.name
        subjects[subject].append({
            'sub': sub,
            'score': g.score,
            'max': g.assessment.max_score,
            'pct': (g.score / g.assessment.max_score * 100) if g.assessment.max_score else 0
        })

    # Compute total and average
    total_score = sum(g.score for g in grades)
    total_max = sum(g.assessment.max_score for g in grades)
    average_pct = (total_score / total_max * 100) if total_max > 0 else 0

    # Determine performance level based on mastery scale
    def performance_level(pct):
        if pct >= 90:
            return "Excellent"
        elif pct >= 80:
            return "Very Good"
        elif pct >= 60:
            return "Good"
        elif pct >= 50:
            return "Average"
        else:
            return "Below Average"

    # Get comment (if any)
    comment_obj = StudentComment.query.filter_by(
        student_id=student_id,
        term=term,
        academic_year=year
    ).first()
    teacher_remarks = comment_obj.comment if comment_obj else ""

    # Render HTML
    html = render_template('reports/lower_report.html',
                           student=student,
                           term=term,
                           year=year,
                           subjects=subjects,
                           total_score=total_score,
                           total_max=total_max,
                           average_pct=average_pct,
                           performance_level=performance_level,
                           teacher_remarks=teacher_remarks,
                           now=datetime.now)

    # Generate PDF if WeasyPrint is available
    if WEASYPRINT_AVAILABLE:
        pdf = HTML(string=html).write_pdf()
        response = make_response(pdf)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'inline; filename=lower_report_{student_id}_{term}.pdf'
        return response
    else:
        return html
