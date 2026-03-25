# app/ai/train.py
import joblib
import os
import pandas as pd
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.metrics import mean_absolute_error, r2_score
from app.ai.models import get_student_features

# Path where the trained model will be saved
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'performance_model.pkl')

def train_model():
    """
    Fetch training data, engineer features, train a Gradient Boosting model,
    evaluate it, and save it to disk.
    """
    print("Fetching training data...")
    # You can pass a specific term; adjust if you have data from different terms
    df = get_student_features(term='Term 1')
    if df.empty:
        print("No training data found. Please add some grades first.")
        return None

    # Define feature columns (must match the keys returned by get_student_features)
    feature_cols = [
        'avg_pct',
        'num_assessments',
        'pct_std',
        'avg_subject_mean',
        'max_subject_mean',
        'min_subject_mean'
    ]
    # If previous term data is available, include it
    if 'prev_term_avg' in df.columns:
        # Drop rows where previous term average is missing (optional)
        df = df.dropna(subset=['prev_term_avg'])
        feature_cols.append('prev_term_avg')

    X = df[feature_cols]
    y = df['target']

    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # Option 1: Simple model without hyperparameter tuning (faster)
    # model = GradientBoostingRegressor(
    #     n_estimators=100, learning_rate=0.1, max_depth=3, random_state=42
    # )
    # model.fit(X_train, y_train)

    # Option 2: With grid search (more accurate, but slower)
    print("Training with grid search...")
    param_grid = {
        'n_estimators': [100, 200],
        'learning_rate': [0.05, 0.1],
        'max_depth': [3, 5],
        'min_samples_split': [2, 5]
    }
    gb = GradientBoostingRegressor(random_state=42)
    grid = GridSearchCV(
        gb, param_grid, cv=3,
        scoring='neg_mean_absolute_error',
        n_jobs=-1, verbose=1
    )
    grid.fit(X_train, y_train)

    best_model = grid.best_estimator_
    print(f"Best parameters: {grid.best_params_}")

    # Evaluate
    y_pred = best_model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    print(f"Test MAE: {mae:.2f}")
    print(f"Test R²: {r2:.2f}")

    # Save model
    joblib.dump(best_model, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")

    return best_model

if __name__ == '__main__':
    train_model()
