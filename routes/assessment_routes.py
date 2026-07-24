from flask import Blueprint, render_template, request, redirect, url_for, flash
from services.assessment_service import AssessmentService
from services.batch_service import BatchService

assessment_bp = Blueprint("assessment_bp", __name__, url_prefix="/assessments")
assessment_service = AssessmentService()
batch_service = BatchService()

@assessment_bp.route("/")
def list_assessments():
    """
    Displays scheduled assessments and basic batch statistics.
    """
    batch_id_str = request.args.get("batch_id", "").strip()
    batches = batch_service.get_all_batches()

    assessments = []
    selected_batch_id = None

    if batch_id_str:
        try:
            selected_batch_id = int(batch_id_str)
            assessments = assessment_service.get_assessments_by_batch(selected_batch_id)
        except ValueError:
            pass
    elif batches:
        # Default to first batch if available
        selected_batch_id = batches[0]["batch_id"]
        assessments = assessment_service.get_assessments_by_batch(selected_batch_id)

    return render_template(
        "assessments.html",
        assessments=assessments,
        batches=batches,
        selected_batch_id=selected_batch_id
    )

@assessment_bp.route("/create", methods=["GET", "POST"])
def create_assessment():
    """
    Form to schedule a new test.
    """
    batches = batch_service.get_all_batches()

    if request.method == "POST":
        batch_id = request.form.get("batch_id")
        title = request.form.get("title")
        description = request.form.get("description")
        max_marks = request.form.get("max_marks")
        assessment_date = request.form.get("assessment_date")

        try:
            res = assessment_service.create_assessment(
                batch_id=batch_id,
                title=title,
                max_marks=max_marks,
                assessment_date=assessment_date,
                description=description,
                created_by="Admin"
            )
            flash(res["message"], "success")
            return redirect(url_for("assessment_bp.list_assessments", batch_id=batch_id))
        except ValueError as e:
            flash(str(e), "error")
            return render_template(
                "assessment_form.html",
                batches=batches,
                assessment=request.form
            )

    return render_template(
        "assessment_form.html",
        batches=batches,
        assessment=None
    )

@assessment_bp.route("/<int:assessment_id>/marks", methods=["GET", "POST"])
def enter_marks(assessment_id):
    """
    Display grading sheet grid and submit scores.
    """
    if request.method == "POST":
        # Form posts values like marks[123]=85.5, remarks[123]=Good work
        marks_dict = {}
        remarks_dict = {}
        for key, value in request.form.items():
            if key.startswith("marks["):
                student_id = key.split("[")[1].split("]")[0]
                marks_dict[student_id] = value
                remarks_dict[student_id] = request.form.get(f"remarks[{student_id}]", "")

        try:
            res = assessment_service.save_student_marks(
                assessment_id=assessment_id,
                marks_dict=marks_dict,
                remarks_dict=remarks_dict,
                created_by="Admin"
            )
            flash(res["message"], "success")
            # Redirect to assessments list with matching batch selection
            assessment = assessment_service.get_assessment_by_id(assessment_id)
            return redirect(url_for("assessment_bp.list_assessments", batch_id=assessment["batch_id"]))
        except ValueError as e:
            flash(str(e), "error")
            # Fall through to re-render

    try:
        assessment = assessment_service.get_assessment_by_id(assessment_id)
        marking_grid = assessment_service.get_marking_grid(assessment_id)
        return render_template(
            "assessment_marks.html",
            assessment=assessment,
            marking_grid=marking_grid
        )
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("assessment_bp.list_assessments"))

@assessment_bp.route("/<int:assessment_id>/delete", methods=["POST"])
def delete_assessment(assessment_id):
    """
    Deletes assessment and associated scores.
    """
    try:
        assessment = assessment_service.get_assessment_by_id(assessment_id)
        batch_id = assessment["batch_id"]
        res = assessment_service.delete_assessment(assessment_id)
        flash(res["message"], "success")
        return redirect(url_for("assessment_bp.list_assessments", batch_id=batch_id))
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("assessment_bp.list_assessments"))

@assessment_bp.route("/report/batch/<int:batch_id>")
def batch_report(batch_id):
    """
    Batch performance report and analytics.
    """
    try:
        report = assessment_service.get_batch_performance_report(batch_id)
        return render_template("assessment_batch_report.html", report=report, batch_id=batch_id)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("assessment_bp.list_assessments"))
