# app/ai/models.py (updated)
from app.models import Student, Grade, Assessment
import pandas as pd
import numpy as np
from sqlalchemy import func, and_

def get_student_features(term=None, previous_term=None):
    """
    Build a DataFrame with enhanced student features and target.
    Features: average percentage, number of assessments, std dev of percentages,
              average percentage per subject (collapsed to min/mean/max across subjects),
              previous term average (if provided).
    """
    data = []
    students = Student.query.all()
    for student in students:
        # Base query for current term grades
        query = Grade.query.join(Assessment).filter(Grade.student_id == student.id)
        if term:
            query = query.filter(Assessment.term == term)
        grades = query.all()
        if len(grades) < 2:  # need at least 2 assessments for meaningful features
            continue

        # Compute percentages
        percentages = []
        subject_scores = {}  # per subject list of percentages
        for g in grades:
            pct = (g.score / g.assessment.max_score) * 100
            percentages.append(pct)
            subj_name = g.assessment.subject.name
            subject_scores.setdefault(subj_name, []).append(pct)

        avg_pct = np.mean(percentages)
        num_assess = len(percentages)
        pct_std = np.std(percentages) if len(percentages) > 1 else 0

        # Per‑subject aggregates (min, max, mean across subjects)
        subj_means = [np.mean(v) for v in subject_scores.values()]
        avg_subject_mean = np.mean(subj_means) if subj_means else avg_pct
        max_subject_mean = np.max(subj_means) if subj_means else avg_pct
        min_subject_mean = np.min(subj_means) if subj_means else avg_pct

        # Previous term average (if provided)
        prev_avg = None
        if previous_term:
            prev_query = Grade.query.join(Assessment).filter(
                and_(Grade.student_id == student.id, Assessment.term == previous_term)
            ).all()
            if prev_query:
                prev_pcts = [(g.score / g.assessment.max_score) * 100 for g in prev_query]
                prev_avg = np.mean(prev_pcts) if prev_pcts else None

        # Target: maybe final exam score or overall average? For now, we'll use overall average
        target = avg_pct

        # Build feature row
        row = {
            'student_id': student.id,
            'avg_pct': avg_pct,
            'num_assessments': num_assess,
            'pct_std': pct_std,
            'avg_subject_mean': avg_subject_mean,
            'max_subject_mean': max_subject_mean,
            'min_subject_mean': min_subject_mean,
        }
        if prev_avg is not None:
            row['prev_term_avg'] = prev_avg
        row['target'] = target
        data.append(row)

    return pd.DataFrame(data)
