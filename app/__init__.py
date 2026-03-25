from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_mail import Mail
from config import Config
from flask_ckeditor import CKEditor
ckeditor = CKEditor()

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
mail = Mail()

# Import all models (so SQLAlchemy sees them)
from app.models import (
    User, Staff, Student, Class, Subject, Assessment, Grade,
    Invoice, Payment, Expense, StudentAttendance, StaffClockRecord,
    ItemCategory, Item, StockMovement, NoticeCategory, Notice,
    StudentComment, StudentRisk, SubjectTeacherAssignment,
    SchoolSettings
)

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(app)
    mail.init_app(app)   # Critical for email
    ckeditor.init_app(app)
    # ========== API BLUEPRINTS ==========
    from app.routes.auth_routes import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')

    from app.routes.student_routes import student_bp
    app.register_blueprint(student_bp, url_prefix='/api')

    from app.routes.class_routes import class_bp
    app.register_blueprint(class_bp, url_prefix='/api')

    from app.routes.subject_routes import subject_bp
    app.register_blueprint(subject_bp, url_prefix='/api')

    from app.routes.staff_routes import staff_bp
    app.register_blueprint(staff_bp, url_prefix='/api')

    from app.routes.assessment_routes import assessment_bp
    app.register_blueprint(assessment_bp, url_prefix='/api')

    from app.routes.grade_routes import grade_bp
    app.register_blueprint(grade_bp, url_prefix='/api')

    from app.routes.report_routes import report_bp
    app.register_blueprint(report_bp, url_prefix='/api')

    from app.routes.finance_routes import finance_bp
    app.register_blueprint(finance_bp, url_prefix='/api')

    from app.routes.ai_routes import ai_bp
    app.register_blueprint(ai_bp, url_prefix='/api')

    from app.routes.attendance_routes import attendance_bp
    app.register_blueprint(attendance_bp, url_prefix='/api')

    from app.routes.staff_clock_routes import staff_clock_bp
    app.register_blueprint(staff_clock_bp, url_prefix='/api')

    from app.routes.inventory_routes import inventory_bp
    app.register_blueprint(inventory_bp, url_prefix='/api')

    from app.routes.notice_routes import notice_bp
    app.register_blueprint(notice_bp, url_prefix='/api')

    from app.routes.comment_routes import comment_bp
    app.register_blueprint(comment_bp, url_prefix='/api')

    from app.routes.risk_routes import risk_bp
    app.register_blueprint(risk_bp, url_prefix='/api')

    from app.routes.ai_risk_routes import ai_risk_bp
    app.register_blueprint(ai_risk_bp, url_prefix='/api')

    from app.routes.settings_routes import settings_bp
    app.register_blueprint(settings_bp, url_prefix='/api')

    from app.routes.library_routes import library_bp
    app.register_blueprint(library_bp, url_prefix='/api')

    # ========== USER ROUTES (ADD THESE) ==========
    from app.routes.user_routes import user_bp
    app.register_blueprint(user_bp, url_prefix='/api')

    # ========== FRONTEND BLUEPRINTS ==========
    from app.routes.main_routes import main_bp
    from app.routes.auth_pages import auth_pages_bp
    app.register_blueprint(main_bp, url_prefix='/')
    app.register_blueprint(auth_pages_bp, url_prefix='/auth')

    from app.routes.student_pages import student_pages_bp
    app.register_blueprint(student_pages_bp, url_prefix='/')

    from app.routes.staff_pages import staff_pages_bp
    app.register_blueprint(staff_pages_bp, url_prefix='/')

    from app.routes.notice_pages import notice_pages_bp
    app.register_blueprint(notice_pages_bp, url_prefix='/')

    from app.routes.student_portal import student_portal_bp
    app.register_blueprint(student_portal_bp, url_prefix='/')

    from app.routes.parent_pages import parent_pages_bp
    app.register_blueprint(parent_pages_bp, url_prefix='/')

    from app.routes.clock_pages import clock_pages_bp
    app.register_blueprint(clock_pages_bp, url_prefix='/')

    from app.routes.lesson_plan_pages import lesson_plan_pages_bp
    app.register_blueprint(lesson_plan_pages_bp, url_prefix='/')

    from app.routes.class_pages import class_pages_bp
    app.register_blueprint(class_pages_bp, url_prefix='/')

    from app.routes.user_pages import user_pages_bp
    app.register_blueprint(user_pages_bp, url_prefix='/')

    from app.routes.settings_pages import settings_pages_bp
    app.register_blueprint(settings_pages_bp, url_prefix='/')

    from app.routes.early_warning_pages import early_warning_bp
    app.register_blueprint(early_warning_bp, url_prefix='/')

    from app.routes.grade_pages import grade_pages_bp
    app.register_blueprint(grade_pages_bp, url_prefix='/')

    from app.routes.duty_roster_routes import duty_roster_bp
    app.register_blueprint(duty_roster_bp, url_prefix='/api')

    from app.routes.duty_roster_pages import duty_roster_bp
    app.register_blueprint(duty_roster_bp, url_prefix='/')

    from app.routes.teacher_pages import teacher_pages_bp
    app.register_blueprint(teacher_pages_bp, url_prefix='/')

    from app.routes.profile_pages import profile_pages_bp
    app.register_blueprint(profile_pages_bp, url_prefix='/')

    from app.routes.assessments_pages import assessments_pages_bp
    app.register_blueprint(assessments_pages_bp, url_prefix='/')

    from app.routes.grades_pages import grades_pages_bp
    app.register_blueprint(grades_pages_bp, url_prefix='/')

    from app.routes.proprietor_pages import proprietor_pages_bp
    app.register_blueprint(proprietor_pages_bp, url_prefix='/')

    from app.routes.proprietor_api import proprietor_api_bp
    app.register_blueprint(proprietor_api_bp, url_prefix='/api')

    from app.routes.student_analysis_pages import student_analysis_bp
    app.register_blueprint(student_analysis_bp, url_prefix='/')

    from app.routes.library_pages import library_pages_bp
    app.register_blueprint(library_pages_bp, url_prefix='/')
    
    # ========== FINANCE & INVENTORY FRONTEND (YOUR MISSING ONES) ==========
    from app.routes.finance_pages import finance_pages_bp
    app.register_blueprint(finance_pages_bp, url_prefix='/')

    from app.routes.inventory_pages import inventory_pages_bp
    app.register_blueprint(inventory_pages_bp, url_prefix='/')

    @app.context_processor
    def inject_current_duty():
        from app.models import DutyRoster
        from app.utils.date_utils import get_current_week_number
        current_duty = None
        week_num = get_current_week_number()
        if week_num:
            roster = DutyRoster.query.filter_by(week_number=week_num).first()
            if roster:
                current_duty = roster.staff
        return dict(current_duty_staff=current_duty)

    @app.route('/')
    def index():
        return {"message": "Welcome to Deeper Life English Medium School API"}

    return app
