from flask import Blueprint, render_template, session, redirect, url_for, flash, request
from app import db
from app.models import DutyRoster, Staff

duty_roster_bp = Blueprint('duty_roster', __name__)

def is_admin():
    return session.get('user_role') in ['admin', 'principal', 'proprietor']

@duty_roster_bp.route('/duty_roster')
def list_roster():
    if 'access_token' not in session or not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    rosters = DutyRoster.query.order_by(DutyRoster.week_number).all()
    return render_template('duty_roster/list.html', rosters=rosters)

@duty_roster_bp.route('/duty_roster/create', methods=['GET', 'POST'])
def create_roster():
    if 'access_token' not in session or not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        week_number = request.form.get('week_number')
        staff_ids = request.form.getlist('staff_ids')
        if not week_number:
            flash('Week number required.', 'danger')
            return redirect(url_for('duty_roster.create_roster'))
        if DutyRoster.query.filter_by(week_number=week_number).first():
            flash(f'Week {week_number} already exists.', 'danger')
            return redirect(url_for('duty_roster.list_roster'))
        roster = DutyRoster(week_number=week_number)
        for sid in staff_ids:
            staff = Staff.query.get(sid)
            if staff:
                roster.staff.append(staff)
        db.session.add(roster)
        db.session.commit()
        flash('Roster created.', 'success')
        return redirect(url_for('duty_roster.list_roster'))
    staff_list = Staff.query.all()
    return render_template('duty_roster/form.html', title='Create Duty Roster', roster=None, staff=staff_list)

@duty_roster_bp.route('/duty_roster/<int:roster_id>/edit', methods=['GET', 'POST'])
def edit_roster(roster_id):
    if 'access_token' not in session or not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    roster = DutyRoster.query.get_or_404(roster_id)
    if request.method == 'POST':
        week_number = request.form.get('week_number')
        staff_ids = request.form.getlist('staff_ids')
        if not week_number:
            flash('Week number required.', 'danger')
            return redirect(url_for('duty_roster.edit_roster', roster_id=roster_id))
        if DutyRoster.query.filter(DutyRoster.week_number == week_number, DutyRoster.id != roster_id).first():
            flash(f'Week {week_number} already exists.', 'danger')
            return redirect(url_for('duty_roster.edit_roster', roster_id=roster_id))
        roster.week_number = week_number
        roster.staff = []
        for sid in staff_ids:
            staff = Staff.query.get(sid)
            if staff:
                roster.staff.append(staff)
        db.session.commit()
        flash('Roster updated.', 'success')
        return redirect(url_for('duty_roster.list_roster'))
    staff_list = Staff.query.all()
    return render_template('duty_roster/form.html', title='Edit Duty Roster', roster=roster, staff=staff_list)

@duty_roster_bp.route('/duty_roster/<int:roster_id>/delete', methods=['POST'])
def delete_roster(roster_id):
    if 'access_token' not in session or not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    roster = DutyRoster.query.get_or_404(roster_id)
    db.session.delete(roster)
    db.session.commit()
    flash('Roster deleted.', 'success')
    return redirect(url_for('duty_roster.list_roster'))
