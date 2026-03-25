import joblib
import os
import numpy as np
from app.models import Student, Grade, Assessment
from sqlalchemy import and_

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'performance_model.pkl')

_model = None
_feature_cols = None

def load_model():
    global _model, _feature_cols
    if _model is None:
        if os.path.exists(MODEL_PATH):
            _model = joblib.load(MODEL_PATH)
            # Get feature names from model (if it's a scikit-learn model)
            _feature_cols = _model.feature_names_in_ if hasattr(_model, 'feature_names_in_') else None
        else:
            raise FileNotFoundError("Model not found. Train it first.")
    return _model, _feature_cols

def get_features_for_student(student_id, term='Term 1', previous_term=None):
    student = Student.query.get(student_id)
    if not student:
        return None

    # Grades for current term
    grades = Grade.query.join(Assessment).filter(
        and_(Grade.student_id == student_id, Assessment.term == term)
    ).all()
    if len(grades) < 2:
        return None  # not enough data

    percentages = []
    subject_scores = {}
    for g in grades:
        pct = (g.score / g.assessment.max_score) * 100
        percentages.append(pct)
        subj_name = g.assessment.subject.name
        subject_scores.setdefault(subj_name, []).append(pct)

    avg_pct = np.mean(percentages)
    num_assess = len(percentages)
    pct_std = np.std(percentages) if len(percentages) > 1 else 0

    subj_means = [np.mean(v) for v in subject_scores.values()]
    avg_subject_mean = np.mean(subj_means) if subj_means else avg_pct
    max_subject_mean = np.max(subj_means) if subj_means else avg_pct
    min_subject_mean = np.min(subj_means) if subj_means else avg_pct

    features = {
        'avg_pct': avg_pct,
        'num_assessments': num_assess,
        'pct_std': pct_std,
        'avg_subject_mean': avg_subject_mean,
        'max_subject_mean': max_subject_mean,
        'min_subject_mean': min_subject_mean,
    }

    # Previous term if requested
    if previous_term:
        prev_grades = Grade.query.join(Assessment).filter(
            and_(Grade.student_id == student_id, Assessment.term == previous_term)
        ).all()
        if prev_grades:
            prev_pcts = [(g.score / g.assessment.max_score) * 100 for g in prev_grades]
            features['prev_term_avg'] = np.mean(prev_pcts) if prev_pcts else None
        else:
            features['prev_term_avg'] = None
    return features

def predict_student_performance(student_id, term='Term 1', previous_term=None):
    model, feature_names = load_model()
    features = get_features_for_student(student_id, term, previous_term)
    if features is None:
        return None

    # Build feature vector in correct order
    if feature_names is not None:
        # Ensure we have all expected features; if missing, fill with 0
        feature_vector = [features.get(name, 0) for name in feature_names]
    else:
        # Fallback order (should match training)
        feature_vector = [
            features['avg_pct'],
            features['num_assessments'],
            features['pct_std'],
            features['avg_subject_mean'],
            features['max_subject_mean'],
            features['min_subject_mean'],
        ]
        if 'prev_term_avg' in features and features['prev_term_avg'] is not None:
            feature_vector.append(features['prev_term_avg'])
    pred = model.predict([feature_vector])[0]
    return pred
