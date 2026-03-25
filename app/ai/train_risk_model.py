import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib
import os
from app import create_app
from app.models import Student, Grade, Assessment, StudentAttendance

app = create_app()
with app.app_context():
    # Gather data
    students = Student.query.all()
    data = []
    for student in students:
        # Average grade (percentage)
        grades = Grade.query.join(Assessment).filter(Grade.student_id == student.id).all()
        if len(grades) < 3:  # need enough data
            continue
        avg_grade = np.mean([g.score / g.assessment.max_score * 100 for g in grades])

        # Attendance rate
        attendance = StudentAttendance.query.filter_by(student_id=student.id).all()
        total = len(attendance)
        present = sum(1 for a in attendance if a.status in ['present', 'late'])
        attendance_rate = present / total if total else 1.0

        # Background factors
        orphan = 1 if student.is_orphan else 0
        disability = 1 if student.disability else 0
        sen = 1 if student.special_education_needs else 0

        # Target: we need a labelled risk. For training, we'll use a rule‑based risk from previous term.
        # In production, you'd need historical risk labels. For now, we'll simulate using the same rule.
        # This is a placeholder; you should replace with actual historical risk levels.
        risk_score = 0.5 * (100 - avg_grade)/100 + 0.3 * (1 - attendance_rate) + 0.2 * (orphan + disability + sen)/3
        if risk_score < 0.3:
            risk_label = 0  # Low
        elif risk_score < 0.6:
            risk_label = 1  # Medium
        else:
            risk_label = 2  # High

        data.append({
            'avg_grade': avg_grade,
            'attendance_rate': attendance_rate * 100,
            'orphan': orphan,
            'disability': disability,
            'sen': sen,
            'risk': risk_label
        })

    df = pd.DataFrame(data)
    if df.empty:
        print("Not enough data to train.")
        exit()

    X = df[['avg_grade', 'attendance_rate', 'orphan', 'disability', 'sen']]
    y = df['risk']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    print(classification_report(y_test, model.predict(X_test)))

    # Save model
    model_path = os.path.join(os.path.dirname(__file__), 'risk_model.pkl')
    joblib.dump(model, model_path)
    print(f"Model saved to {model_path}")
