from app.models import Student, Grade, Assessment, StudentAttendance, StudentRisk
from datetime import date
from sqlalchemy import func

def calculate_risk(student_id, term, academic_year):
    """
    Compute risk score for a student in a given term.
    Returns (risk_score, risk_level, factors_dict)
    """
    student = Student.query.get(student_id)
    if not student:
        return None, None, None

    factors = {}
    weights = {
        'grades': 0.5,
        'attendance': 0.3,
        'background': 0.2
    }

    # 1. Grades factor
    grades = Grade.query.join(Assessment).filter(
        Grade.student_id == student_id,
        Assessment.term == term,
        Assessment.academic_year == academic_year
    ).all()

    if grades:
        avg_pct = sum(g.score / g.assessment.max_score * 100 for g in grades) / len(grades)
        factors['average_grade'] = round(avg_pct, 1)
        if avg_pct < 50:
            grade_risk = 1.0
        elif avg_pct < 65:
            grade_risk = 0.7
        elif avg_pct < 80:
            grade_risk = 0.3
        else:
            grade_risk = 0.0
        factors['grade_risk'] = grade_risk
    else:
        grade_risk = 0.5
        factors['average_grade'] = None
        factors['grade_risk'] = grade_risk

    # 2. Attendance factor (simplified – all records)
    attendance_records = StudentAttendance.query.filter_by(student_id=student_id).all()
    if attendance_records:
        total = len(attendance_records)
        present = sum(1 for r in attendance_records if r.status in ['present', 'late'])
        attendance_rate = present / total if total > 0 else 1.0
        factors['attendance_rate'] = round(attendance_rate * 100, 1)
        if attendance_rate < 0.7:
            attendance_risk = 1.0
        elif attendance_rate < 0.85:
            attendance_risk = 0.6
        else:
            attendance_risk = 0.0
        factors['attendance_risk'] = attendance_risk
    else:
        attendance_risk = 0.5
        factors['attendance_rate'] = None
        factors['attendance_risk'] = attendance_risk

    # 3. Background factors
    background_risk = 0.0
    if student.disabilities or student.learning_difficulties:
        background_risk = 0.3
    if student.special_education_needs:
        background_risk = 0.6
    factors['background_risk'] = background_risk

    # Overall weighted score
    risk_score = (
        weights['grades'] * grade_risk +
        weights['attendance'] * attendance_risk +
        weights['background'] * background_risk
    )

    # Determine level
    if risk_score < 0.3:
        risk_level = "Low"
    elif risk_score < 0.6:
        risk_level = "Medium"
    else:
        risk_level = "High"

    factors['risk_score'] = risk_score

    return risk_score, risk_level, factors
