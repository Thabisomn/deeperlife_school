from datetime import date
from app.models import SchoolSettings

def get_current_week_number():
    settings = SchoolSettings.query.first()
    if not settings or not settings.term_start_date:
        return None
    start = settings.term_start_date
    today = date.today()
    days_diff = (today - start).days
    if days_diff < 0:
        return None
    week = (days_diff // 7) + 1
    if settings.term_weeks and week > settings.term_weeks:
        return None
    return week
