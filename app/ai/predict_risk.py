import joblib
import os
import numpy as np
from app.models import Student, Grade, Assessment, StudentAttendance

model_path = os.path.join(os.path.dirname(__file__), 'risk_model.pkl')
model = None
feature_names = ['avg_grade', 'attendance_rate', 'orphan', 'disability', 'sen']

def load_model():
    global model
    if model is None:
        model = joblib.load(model_path)
    return model

def predict_risk(student_id):
    student = Student.query.get(student_id)
    if not student:
        return None

    # Compute features
    grades = Grade.query.join(Assessment).filter(Grade.student_id == student_id).all()
    if len(grades) < 3:
        avg_grade = 50.0  # default
    else:
        avg_grade = np.mean([g.score / g.assessment.max_score * 100 for g in grades])

    attendance = StudentAttendance.query.filter_by(student_id=student_id).all()
    total = len(attendance)
    present = sum(1 for a in attendance if a.status in ['present', 'late'])
    attendance_rate = (present / total * 100) if total else 100.0

    orphan = 1 if student.is_orphan else 0
    disability = 1 if student.disability else 0
    sen = 1 if student.special_education_needs else 0

    features = np.array([[avg_grade, attendance_rate, orphan, disability, sen]])
    model = load_model()
    pred = model.predict(features)[0]
    proba = model.predict_proba(features)[0]

    risk_levels = ['Low', 'Medium', 'High']
    return {
        'risk_level': risk_levels[pred],
        'probability': proba.tolist(),
        'features': {
            'avg_grade': avg_grade,
            'attendance_rate': attendance_rate,
            'orphan': orphan,
            'disability': disability,
            'sen': sen
        }
    }
