from app.models import Invoice
from datetime import date

def update_defaulter_flag(student, current_term, academic_year):
    # Count how many terms this student has overdue invoices
    invoices = Invoice.query.filter_by(student_id=student.id).all()
    overdue_count = 0
    for inv in invoices:
        if inv.status == 'pending' and inv.due_date < date.today():
            overdue_count += 1
    # If more than 2 overdue, mark as repeat defaulter
    student.is_repeat_defaulter = overdue_count >= 2
    db.session.commit()
