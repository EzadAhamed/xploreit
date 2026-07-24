from flask import Blueprint, render_template, request, redirect, url_for, flash
from services.student_attendance_service import StudentAttendanceService
from services.batch_service import BatchService

student_attendance_bp = Blueprint("student_attendance_bp", __name__, url_prefix="/students/attendance")
attendance_service = StudentAttendanceService()
batch_service = BatchService()

@student_attendance_bp.route("/")
def dashboard():
    """
    Displays the student attendance dashboard.
    """
    batches = batch_service.get_all_batches()
    stats = attendance_service.get_dashboard_statistics()
    return render_template("attendance_dashboard.html", batches=batches, stats=stats)

@student_attendance_bp.route("/batch/<int:batch_id>/mark", methods=["GET", "POST"])
def mark_attendance(batch_id):
    """
    Mark student attendance for a batch on a given date.
    """
    date_str = request.args.get("date", "").strip()
    if not date_str:
        import datetime
        date_str = datetime.date.today().isoformat()

    if request.method == "POST":
        # Form posts values like status[123]=Present, remarks[123]=Sick
        # So we reconstruct the attendance_records dict
        attendance_records = {}
        for key, value in request.form.items():
            if key.startswith("status["):
                student_id = key.split("[")[1].split("]")[0]
                remarks = request.form.get(f"remarks[{student_id}]", "")
                attendance_records[student_id] = {
                    "status": value,
                    "remarks": remarks
                }

        try:
            res = attendance_service.mark_attendance(
                batch_id=batch_id,
                date_str=date_str,
                attendance_records=attendance_records,
                created_by="Admin"
            )
            flash(res["message"], "success")
            return redirect(url_for("student_attendance_bp.mark_attendance", batch_id=batch_id, date=date_str))
        except ValueError as e:
            flash(str(e), "error")
            # Fall through to re-render form with details

    try:
        marking_sheet = attendance_service.get_marking_sheet(batch_id, date_str)
        batch = batch_service.get_batch_by_id(batch_id)
        return render_template(
            "attendance_mark.html",
            batch=batch,
            date=date_str,
            marking_sheet=marking_sheet
        )
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("student_attendance_bp.dashboard"))

@student_attendance_bp.route("/report/batch/<int:batch_id>")
def batch_report(batch_id):
    """
    View student attendance reports for a batch.
    """
    try:
        report = attendance_service.get_batch_report(batch_id)
        return render_template("attendance_batch_report.html", report=report, batch_id=batch_id)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("student_attendance_bp.dashboard"))
