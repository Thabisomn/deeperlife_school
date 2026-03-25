from flask import Blueprint, request, jsonify, make_response
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Student, Grade, Assessment
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
import io

report_bp = Blueprint('report_bp', __name__)

# ... (role helper as before)

@report_bp.route('/reports/student/<int:student_id>/pdf', methods=['GET'])
@jwt_required()
def generate_report_pdf(student_id):
    # ... (authorization, get student and grades as before)
    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    term = request.args.get('term', 'Term 1')
    grades = Grade.query.join(Grade.assessment).filter(
        Grade.student_id == student_id, Assessment.term == term
    ).all()
    if not grades:
        return jsonify({"error": f"No grades for {term}"}), 404

    # Calculate totals
    total_score = sum(g.score for g in grades)
    total_max = sum(g.assessment.max_score for g in grades)
    avg_pct = (total_score / total_max * 100) if total_max else 0

    # Create PDF
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(1*inch, height-1*inch, "Deeper Life English Medium School")
    c.setFont("Helvetica", 12)
    c.drawString(1*inch, height-1.5*inch, f"Student Report Card – {term}")

    # Student info
    c.setFont("Helvetica-Bold", 10)
    c.drawString(1*inch, height-2.5*inch, f"Name: {student.full_name()}")
    c.drawString(1*inch, height-3*inch, f"Class: {student.class.name if student.class else 'N/A'}")
    c.drawString(1*inch, height-3.5*inch, f"Date: {datetime.now().strftime('%Y-%m-%d')}")

    # Table headers
    y = height - 4.5*inch
    c.setFont("Helvetica-Bold", 10)
    c.drawString(1*inch, y, "Subject")
    c.drawString(3*inch, y, "Assessment")
    c.drawString(4.5*inch, y, "Score")
    c.drawString(5.5*inch, y, "Max")
    c.drawString(6.5*inch, y, "%")
    y -= 0.2*inch
    c.line(1*inch, y+0.1*inch, 7.5*inch, y+0.1*inch)

    # Grades
    c.setFont("Helvetica", 10)
    for g in grades:
        y -= 0.2*inch
        pct = (g.score / g.assessment.max_score) * 100
        c.drawString(1*inch, y, g.assessment.subject.name[:20])
        c.drawString(3*inch, y, g.assessment.name[:20])
        c.drawString(4.5*inch, y, str(g.score))
        c.drawString(5.5*inch, y, str(g.assessment.max_score))
        c.drawString(6.5*inch, y, f"{pct:.1f}%")

    # Summary
    y -= 0.4*inch
    c.setFont("Helvetica-Bold", 10)
    c.drawString(1*inch, y, f"Total: {total_score} / {total_max}  Average: {avg_pct:.1f}%")

    c.save()
    buffer.seek(0)

    # Return PDF
    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'inline; filename=report_{student_id}.pdf'
    return response
