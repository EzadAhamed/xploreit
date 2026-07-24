import csv
import io
import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from services.report_service import ReportService
from services.seed_report_data import seed_demo_report_data

report_bp = Blueprint("reports", __name__)
report_service = ReportService()

@report_bp.route("/reports", methods=["GET"])
def view_reports():
    # Default filters to current year and month
    today = datetime.date.today()
    # If today is e.g. 2026-07-24, default is 2026 and 7
    year = request.args.get("year", default=today.year, type=int)
    month = request.args.get("month", default=today.month, type=int)
    
    course_id = request.args.get("course_id", default=None, type=int)
    batch_id = request.args.get("batch_id", default=None, type=int)
    trainer_id = request.args.get("trainer_id", default=None, type=int)
    
    # Fetch filters options (lists of courses, batches, trainers)
    filter_options = report_service.get_filter_options()
    
    # Calculate all stats
    summary = report_service.get_monthly_summary(year, month, course_id, batch_id, trainer_id)
    batches = report_service.get_batch_summary(year, month, course_id, batch_id, trainer_id)
    trainers = report_service.get_trainer_summary(year, month, course_id, batch_id, trainer_id)
    students = report_service.get_student_summary(year, month, course_id, batch_id, trainer_id)
    attendance = report_service.get_attendance_summary(year, month, course_id, batch_id, trainer_id)
    assessments = report_service.get_assessment_summary(year, month, course_id, batch_id, trainer_id)
    schedule_changes = report_service.get_batch_schedule_changes(year, month, course_id, batch_id, trainer_id)
    
    # Fetch chart data
    attendance_trend = report_service.get_monthly_attendance_trend(year, month, course_id, batch_id, trainer_id)
    enrollment_trend = report_service.get_student_enrollment_trend(year, month, course_id, batch_id, trainer_id)
    
    # Check if there is no data at all for this month (indicated by classes_scheduled = 0 and no student register/assessments)
    has_data = (summary["classes_scheduled"] > 0 or 
                summary["new_student_enrollments"] > 0 or 
                assessments["total_assessments"] > 0)
    
    # Month list helper
    months_list = [
        (1, "January"), (2, "February"), (3, "March"), (4, "April"),
        (5, "May"), (6, "June"), (7, "July"), (8, "August"),
        (9, "September"), (10, "October"), (11, "November"), (12, "December")
    ]
    years_list = list(range(2025, today.year + 2))
    
    return render_template(
        "reports.html",
        selected_year=year,
        selected_month=month,
        selected_course_id=course_id,
        selected_batch_id=batch_id,
        selected_trainer_id=trainer_id,
        filter_options=filter_options,
        summary=summary,
        batches=batches,
        trainers=trainers,
        students=students,
        attendance=attendance,
        assessments=assessments,
        schedule_changes=schedule_changes,
        attendance_trend=attendance_trend,
        enrollment_trend=enrollment_trend,
        has_data=has_data,
        months_list=months_list,
        years_list=years_list
    )

@report_bp.route("/reports/seed", methods=["POST"])
def seed_data():
    try:
        seed_demo_report_data()
        flash("Demo report data seeded successfully for July 2026!", "success")
    except Exception as e:
        flash(f"Error seeding demo data: {e}", "error")
        
    return redirect(url_for("reports.view_reports", year=2026, month=7))

@report_bp.route("/reports/export/csv", methods=["GET"])
def export_csv():
    today = datetime.date.today()
    year = request.args.get("year", default=today.year, type=int)
    month = request.args.get("month", default=today.month, type=int)
    course_id = request.args.get("course_id", default=None, type=int)
    batch_id = request.args.get("batch_id", default=None, type=int)
    trainer_id = request.args.get("trainer_id", default=None, type=int)
    
    export_type = request.args.get("type", default="summary")
    
    dest = io.StringIO()
    writer = csv.writer(dest)
    
    filename = f"monthly_report_{export_type}_{year}_{month}.csv"
    
    if export_type == "summary":
        summary = report_service.get_monthly_summary(year, month, course_id, batch_id, trainer_id)
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Total Active Batches", summary["total_active_batches"]])
        writer.writerow(["Total Batches Completed", summary["total_batches_completed"]])
        writer.writerow(["Total Classes Scheduled", summary["classes_scheduled"]])
        writer.writerow(["Total Classes Conducted", summary["classes_conducted"]])
        writer.writerow(["Total Classes Cancelled", summary["classes_cancelled"]])
        writer.writerow(["Total Students Enrolled", summary["total_students_enrolled"]])
        writer.writerow(["New Student Enrollments", summary["new_student_enrollments"]])
        writer.writerow(["Total Trainers Assigned", summary["total_trainers_assigned"]])
        writer.writerow(["Trainer Leave Days", summary["trainer_leave_days"]])
        writer.writerow(["Substitute Trainer Sessions", summary["substitute_trainer_sessions"]])
        writer.writerow(["Student Attendance %", f"{summary['student_attendance_pct']:.1f}%"])
        writer.writerow(["Trainer Attendance %", f"{summary['trainer_attendance_pct']:.1f}%"])
        
    elif export_type == "batches":
        batches = report_service.get_batch_summary(year, month, course_id, batch_id, trainer_id)
        writer.writerow(["Batch Code", "Batch Name", "Course", "Trainer", "Start Date", "End Date", "Status", "Students Enrolled", "Scheduled Classes", "Completed Classes", "Cancelled Classes", "Attendance %", "Completion %"])
        for b in batches:
            writer.writerow([
                b["batch_code"], b["batch_name"], b["course_name"], b["trainer_name"] or "Unassigned",
                b["start_date"], b["end_date"], b["status"], b["enrolled_students"],
                b["scheduled_classes"], b["completed_classes"], b["cancelled_classes"],
                f"{b['attendance_pct']:.1f}%", f"{b['completion_pct']:.1f}%"
            ])
            
    elif export_type == "trainers":
        trainers = report_service.get_trainer_summary(year, month, course_id, batch_id, trainer_id)
        writer.writerow(["Trainer ID", "Full Name", "Status", "Courses Handled", "Active Batches", "Classes Conducted", "Leave Days", "Substitutes Handled", "Total Hours", "Utilization %"])
        for t in trainers:
            writer.writerow([
                t["trainer_id"], t["full_name"], t["status"], t["courses_handled"], t["active_batches"],
                t["classes_conducted"], t["leave_days"], t["substitute_classes_handled"],
                t["teaching_hours"], f"{t['utilization_pct']:.1f}%"
            ])
            
    elif export_type == "students":
        students = report_service.get_student_summary(year, month, course_id, batch_id, trainer_id)
        writer.writerow(["Category/Student Name", "Email/Metric Value", "Batch/Percentage"])
        writer.writerow(["Total Active Students", students["total_active_students"], ""])
        writer.writerow(["New Enrollments", students["new_enrollments"], ""])
        writer.writerow(["Overall Attendance %", f"{students['overall_attendance_pct']:.1f}%", ""])
        writer.writerow([])
        writer.writerow(["--- Students with Low Attendance (< 75%) ---"])
        writer.writerow(["Student Name", "Email", "Batch", "Attendance %"])
        for s in students["sub_threshold_students"]:
            writer.writerow([s["full_name"], s["email"], s["batch_name"], f"{s['attendance_pct']:.1f}%"])
            
    elif export_type == "attendance":
        attendance = report_service.get_attendance_summary(year, month, course_id, batch_id, trainer_id)
        writer.writerow(["Batch Code", "Batch Name", "Course", "Monthly Attendance %"])
        for b in attendance["batch_breakdown"]:
            writer.writerow([b["batch_code"], b["batch_name"], b["course_name"], f"{b['attendance_pct']:.1f}%"])
            
    elif export_type == "assessments":
        assessments = report_service.get_assessment_summary(year, month, course_id, batch_id, trainer_id)
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Total Assessments", assessments["total_assessments"]])
        writer.writerow(["Average Score", f"{assessments['avg_score']:.1f}"])
        writer.writerow(["Highest Score", f"{assessments['highest_score']:.1f}"])
        writer.writerow(["Lowest Score", f"{assessments['lowest_score']:.1f}"])
        writer.writerow(["Pass %", f"{assessments['pass_pct']:.1f}%"])
        writer.writerow([])
        writer.writerow(["--- Batch Performance Summary ---"])
        writer.writerow(["Batch Code", "Batch Name", "Course", "Average Score", "Highest Score", "Lowest Score", "Pass %"])
        for b in assessments["batch_performance"]:
            writer.writerow([
                b["batch_code"], b["batch_name"], b["course_name"],
                f"{b['avg_marks']:.1f}", f"{b['max_marks']:.1f}", f"{b['min_marks']:.1f}", f"{b['pass_pct']:.1f}%"
            ])
            
    response = Response(dest.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response

@report_bp.route("/reports/export/excel", methods=["GET"])
def export_excel():
    # Excel export can serve as a tab-separated or comma-separated CSV with content type for excel
    # We will invoke export_csv, but modify content type to 'application/vnd.ms-excel'
    response = export_csv()
    filename = response.headers["Content-Disposition"].split("filename=")[1].replace(".csv", "_excel.csv")
    response.headers["Content-type"] = "application/vnd.ms-excel"
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response
