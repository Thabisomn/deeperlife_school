from app.utils.email import send_email
from flask import Blueprint, render_template, session, redirect, url_for, flash, request
import requests
from werkzeug.security import generate_password_hash
from flask_mail import Message
from app import mail, db
from app.models import User
from app.utils.password import validate_password
from app.models.otp import OTP
from datetime import datetime, timedelta
from flask import url_for
from app import db
from app.utils.tokens import generate_reset_token, verify_reset_token
from app.models import Staff
from email_validator import validate_email, EmailNotValidError

auth_pages_bp = Blueprint('auth', __name__)
API_BASE = 'http://127.0.0.1:5000/api'

@auth_pages_bp.route('/login', methods=['GET'])
def login_page():
    return render_template('auth/login.html')

@auth_pages_bp.route('/login', methods=['POST'])
def login():
    email = request.form.get('email')
    password = request.form.get('password')
    print(f"Login attempt for: {email}")
    response = requests.post(f'{API_BASE}/auth/login', json={
        'email': email,
        'password': password
    })
    print(f"API response status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        # Get user details from database
        user = User.query.filter_by(email=data['email']).first()
        if user and not user.confirmed:
            flash('Please confirm your email address before logging in.', 'warning')
            return redirect(url_for('auth.login_page'))

        if user:
            # Check if this user has a staff record
            staff = Staff.query.filter_by(user_id=user.id).first()
            if staff:
                # Use staff's name and title
                session['first_name'] = staff.first_name
                session['last_name'] = staff.last_name
                if staff.gender == 'female':
                    session['title'] = 'Teacher'
                elif staff.gender == 'male':
                    session['title'] = 'Sir'
                else:
                    session['title'] = 'Teacher'  # fallback
            else:
                # No staff record – use user's own name (if any) and role as title
                session['first_name'] = user.first_name
                session['last_name'] = user.last_name
                session['title'] = session.get('user_role', '').capitalize()
        else:
            session['first_name'] = ''
            session['last_name'] = ''
            session['title'] = ''


        session['access_token'] = data['access_token']
        session['user_email'] = data['email']
        session['user_role'] = data['role']
        session['user_id'] = data['user_id']
        print(f"Session set: {session.get('user_role')}")
        flash('Login successful!', 'success')
        return redirect(url_for('main.index'))
    else:
        print(f"Login failed: {response.text}")
        flash('Invalid email or password', 'danger')
        return redirect(url_for('auth.login_page'))

@auth_pages_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        confirm = request.form.get('confirm_password')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        role = request.form.get('role', 'teacher')

        # Validation (as before)
        if not email or not password or not confirm:
            flash('All fields are required.', 'danger')
            return redirect(url_for('auth.register'))
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.register'))
        errors = validate_password(password)
        if errors:
            for err in errors:
                flash(err, 'danger')
            return redirect(url_for('auth.register'))

        allowed_roles = ['teacher', 'accountant', 'admin', 'principal', 'proprietor']
        if role not in allowed_roles:
            flash('Registration for this role is not allowed.', 'danger')
            return redirect(url_for('auth.register'))

        existing = User.query.filter_by(email=email).first()
        if existing:
            flash('Email already registered.', 'danger')
            return redirect(url_for('auth.register'))

        # Create user (confirmed = False)
        user = User(
            email=email,
            first_name=first_name,
            last_name=last_name,
            password_hash=generate_password_hash(password),
            role=role,
            active=True,
            confirmed=False
        )
        db.session.add(user)
        db.session.commit()   # Commit now so we have user ID, but still unconfirmed

        # Generate OTP
        code = OTP.generate_code()
        otp = OTP(email=email, code=code)
        db.session.add(otp)
        db.session.commit()

        # Send email with OTP
        msg = Message('Your Verification Code',
                      recipients=[email])
        msg.body = f'''Hello {first_name},

Your verification code is: {code}

This code will expire in 10 minutes.

If you did not register, please ignore this email.
'''
        try:
            mail.send(msg)
            flash('A verification code has been sent to your email.', 'info')
            # Store email in session for OTP verification
            session['pending_email'] = email
            return redirect(url_for('auth.verify_otp'))
        except Exception as e:
            print(f"Email error: {e}")
            flash('Error sending verification code. Please try again.', 'danger')
            return redirect(url_for('auth.register'))

    # GET request
    return render_template('auth/register.html')

    try:
        valid = validate_email(email)
        email = valid.email  # normalized form
    except EmailNotValidError as e:
        flash(str(e), 'danger')
        return redirect(url_for('auth.register'))


@auth_pages_bp.route('/confirm/<token>')
def confirm_email(token):
    email = confirm_token(token)
    if not email:
        flash('The confirmation link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.login_page'))
    user = User.query.filter_by(email=email).first_or_404()
    if user.confirmed:
        flash('Account already confirmed. Please log in.', 'success')
    else:
        user.confirmed = True
        db.session.commit()
        flash('You have confirmed your account. Thank you!', 'success')
    return redirect(url_for('auth.login_page'))

@auth_pages_bp.route('/resend-confirmation', methods=['GET', 'POST'])
def resend_confirmation():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        if user and not user.confirmed:
            token = generate_confirmation_token(user.email)
            confirm_url = url_for('auth.confirm_email', token=token, _external=True)
            msg = Message('Confirm Your Email',
                          recipients=[user.email])
            msg.body = f'''Please confirm your email address by clicking the link below:
{confirm_url}
'''
            try:
                mail.send(msg)
                flash('A new confirmation email has been sent.', 'info')
            except:
                flash('Error sending email. Try again later.', 'danger')
        else:
            # Don't reveal if email exists or already confirmed
            flash('If the email is registered and unconfirmed, a new confirmation link will be sent.', 'info')
        return redirect(url_for('auth.login_page'))
    return render_template('auth/resend_confirmation.html')

@auth_pages_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        if not email:
            flash('Please enter your email address.', 'danger')
            return redirect(url_for('auth.forgot_password'))

        # Check if user exists (don't reveal if not)
        user = User.query.filter_by(email=email).first()
    
        if user:
            # Generate a password reset token
            token = generate_reset_token(email)
            reset_url = url_for('auth.reset_password', token=token, _external=True)

            # Plain text version
            msg_body = f'''To reset your password, visit the following link:
{reset_url}

If you did not make this request, simply ignore this email.
'''

            # HTML version with button
            html_body = f'''
<!DOCTYPE html>
<html>
<head>
    <style>
        .button {{
            display: inline-block;
            padding: 12px 24px;
            background-color: #1a2b4c;
            color: white;
            text-decoration: none;
            border-radius: 6px;
            font-family: Arial, sans-serif;
            font-size: 16px;
            margin: 20px 0;
        }}
        .button:hover {{
            background-color: #2c3e6e;
        }}
    </style>
</head>
<body>
    <p>You requested a password reset for your account.</p>
    <p>Click the button below to reset your password:</p>
    <p><a href="{reset_url}" class="button">Reset Password</a></p>
    <p>If the button doesn't work, copy and paste this link into your browser:</p>
    <p><a href="{reset_url}">{reset_url}</a></p>
    <p>If you did not request this, please ignore this email.</p>
</body>
</html>
'''

            # Send email using SendGrid (with HTML)
            if send_email(email, 'Password Reset Request', msg_body, html_body):
                print(f"Password reset email sent to {email} with link: {reset_url}")
                flash('A password reset link has been sent to your email.', 'info')
            else:
                flash('Error sending email. Please try again later.', 'danger')
        else:
            # Don't reveal that email doesn't exist
            flash('If that email is registered, a reset link will be sent.', 'info')

        return redirect(url_for('auth.login_page'))

    # GET request – show the form
    return render_template('auth/forgot_password.html')

@auth_pages_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    email = verify_reset_token(token)
    if not email:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm = request.form.get('confirm_password')

        if not password or not confirm:
            flash('All fields are required.', 'danger')
            return redirect(url_for('auth.reset_password', token=token))

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.reset_password', token=token))

        # Optional: add password strength validation here

        user = User.query.filter_by(email=email).first()
        if user:
            user.password_hash = generate_password_hash(password)
            db.session.commit()
            flash('Your password has been updated. You can now log in.', 'success')
            return redirect(url_for('auth.login_page'))
        else:
            flash('User not found.', 'danger')
            return redirect(url_for('auth.forgot_password'))

    # GET request – show the reset form
    return render_template('auth/reset_password.html')

@auth_pages_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login_page'))

@auth_pages_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if 'pending_email' not in session:
        flash('No pending verification.', 'danger')
        return redirect(url_for('auth.register'))

    if request.method == 'POST':
        code = request.form.get('code')
        if not code:
            flash('Please enter the code.', 'danger')
            return redirect(url_for('auth.verify_otp'))

        # Find the latest OTP for this email that is still valid
        otp = OTP.query.filter_by(email=session['pending_email'], used=False).order_by(OTP.created_at.desc()).first()
        if not otp or not otp.is_valid():
            flash('Invalid or expired code. Please request a new one.', 'danger')
            return redirect(url_for('auth.verify_otp'))

        if otp.code != code:
            flash('Incorrect code. Please try again.', 'danger')
            return redirect(url_for('auth.verify_otp'))

        # Mark OTP as used and confirm user
        otp.used = True
        user = User.query.filter_by(email=session['pending_email']).first()
        if user:
            user.confirmed = True
            db.session.commit()
            session.pop('pending_email', None)
            flash('Email verified! You can now log in.', 'success')
            return redirect(url_for('auth.login_page'))
        else:
            flash('User not found.', 'danger')
            return redirect(url_for('auth.register'))

    # GET: show form
    return render_template('auth/verify_otp.html')

@auth_pages_bp.route('/resend-otp', methods=['POST'])
def resend_otp():
    if 'pending_email' not in session:
        flash('No pending verification.', 'danger')
        return redirect(url_for('auth.register'))

    email = session['pending_email']
    # Invalidate previous OTPs
    OTP.query.filter_by(email=email, used=False).update({'used': True})
    db.session.commit()

    # Generate new OTP
    code = OTP.generate_code()
    otp = OTP(email=email, code=code)
    db.session.add(otp)
    db.session.commit()

    # Send email
    msg = Message('Your New Verification Code',
                  recipients=[email])
    msg.body = f'''Your new verification code is: {code}

This code will expire in 10 minutes.
'''
    try:
        mail.send(msg)
        flash('A new code has been sent.', 'info')
    except:
        flash('Error sending email. Try again later.', 'danger')
    return redirect(url_for('auth.verify_otp'))
