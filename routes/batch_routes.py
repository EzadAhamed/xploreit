from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from services.batch_service import BatchService
from services.course_service import CourseService
from services.trainer_service import get_all_trainers
from services.student_service import StudentService
from services.ai_recommendation_service import AIRecommendationService

batch_bp = Blueprint("batch_bp", __name__)
batch_service = BatchService()
course_service = CourseService()
student_service = StudentService()
ai_recommendation_service = AIRecommendationService()


@batch_bp.route("/batches")
def list_batches():
    """
    Displays the batch management dashboard and filtered list of batches.
    """
    status = request.args.get("status")
    course_id = request.args.get("course_id")
    trainer_id = request.args.get("trainer_id")
    mode = request.args.get("mode")
    search = request.args.get("search")

    batches = batch_service.get_all_batches(
        status=status,
        course_id=course_id,
        trainer_id=trainer_id,
        mode=mode,
        search=search
    )
    stats = batch_service.get_statistics()
    courses = course_service.get_active_courses()
    trainers = [t for t in get_all_trainers() if t.get('status') == 'Active']

    return render_template(
        "batches.html",
        batches=batches,
        stats=stats,
        courses=courses,
        trainers=trainers,
        selected_status=status or "",
        selected_course=course_id or "",
        selected_trainer=trainer_id or "",
        selected_mode=mode or "",
        search_query=search or ""
    )


@batch_bp.route("/batches/create", methods=["GET", "POST"])
def create_batch():
    """
    Renders creation form and processes new batch registration.
    """
    if request.method == "POST":
        batch_code = request.form.get("batch_code", "").strip()
        batch_name = request.form.get("batch_name", "").strip()
        course_id = request.form.get("course_id")
        trainer_id = request.form.get("trainer_id")
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        slot_type = request.form.get("slot_type")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")
        mode = request.form.get("mode", "Offline")
        location = request.form.get("location")
        max_capacity = request.form.get("max_capacity", 30)
        enrolled_count = request.form.get("enrolled_count", 0)
        status = request.form.get("status", "Upcoming")
        description = request.form.get("description")
        student_ids = request.form.getlist("student_ids")

        try:
            res = batch_service.create_batch(
                batch_code=batch_code,
                batch_name=batch_name,
                course_id=course_id,
                trainer_id=trainer_id,
                start_date=start_date,
                end_date=end_date,
                slot_type=slot_type,
                start_time=start_time,
                end_time=end_time,
                mode=mode,
                location=location,
                max_capacity=max_capacity,
                enrolled_count=enrolled_count,
                status=status,
                description=description,
                created_by="Admin",
                student_ids=student_ids
            )
            flash(res["message"], "success")
            return redirect(url_for("batch_bp.list_batches"))
        except ValueError as e:
            flash(str(e), "error")
            courses = course_service.get_active_courses()
            trainers = [t for t in get_all_trainers() if t.get('status') == 'Active']
            return render_template(
                "batch_form.html",
                action="Create",
                batch=request.form,
                courses=courses,
                trainers=trainers,
                batch_student_ids=[int(sid) for sid in student_ids if sid.isdigit()]
            )

    # GET Request
    auto_code = batch_service.generate_batch_code()
    courses = course_service.get_active_courses()
    trainers = [t for t in get_all_trainers() if t.get('status') == 'Active']

    return render_template(
        "batch_form.html",
        action="Create",
        batch={"batch_code": auto_code, "max_capacity": 30, "enrolled_count": 0, "status": "Upcoming", "mode": "Offline"},
        courses=courses,
        trainers=trainers,
        batch_student_ids=[]
    )


@batch_bp.route("/batches/<int:batch_id>")
def view_batch_details(batch_id):
    """
    Renders details page for a specific batch.
    """
    try:
        batch = batch_service.get_batch_by_id(batch_id)
        students = student_service.get_students_by_batch(batch_id)
        # Fetch updated sessions (triggers auto-substitution/extensions)
        sessions = batch_service.get_batch_sessions_with_availability(batch_id)
        # Refresh batch details in case end date got extended
        batch = batch_service.get_batch_by_id(batch_id)
        return render_template("batch_details.html", batch=batch, students=students, sessions=sessions)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("batch_bp.list_batches"))


@batch_bp.route("/batches/<int:batch_id>/edit", methods=["GET", "POST"])
def edit_batch(batch_id):
    """
    Renders edit form and updates existing batch details.
    """
    if request.method == "POST":
        batch_name = request.form.get("batch_name", "").strip()
        course_id = request.form.get("course_id")
        trainer_id = request.form.get("trainer_id")
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        slot_type = request.form.get("slot_type")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")
        mode = request.form.get("mode", "Offline")
        location = request.form.get("location")
        max_capacity = request.form.get("max_capacity", 30)
        status = request.form.get("status", "Upcoming")
        description = request.form.get("description")
        student_ids = request.form.getlist("student_ids")

        try:
            res = batch_service.update_batch(
                batch_id=batch_id,
                batch_name=batch_name,
                course_id=course_id,
                trainer_id=trainer_id,
                start_date=start_date,
                end_date=end_date,
                slot_type=slot_type,
                start_time=start_time,
                end_time=end_time,
                mode=mode,
                location=location,
                max_capacity=max_capacity,
                status=status,
                description=description,
                updated_by="Admin",
                student_ids=student_ids
            )
            flash(res["message"], "success")
            return redirect(url_for("batch_bp.view_batch_details", batch_id=batch_id))
        except ValueError as e:
            flash(str(e), "error")
            courses = course_service.get_active_courses()
            trainers = [t for t in get_all_trainers() if t.get('status') == 'Active']
            existing_batch = batch_service.get_batch_by_id(batch_id)
            form_data = dict(existing_batch) if existing_batch else {}
            form_data.update(request.form)
            return render_template(
                "batch_form.html",
                action="Edit",
                batch=form_data,
                courses=courses,
                trainers=trainers,
                batch_student_ids=[int(sid) for sid in student_ids if sid.isdigit()]
            )

    # GET Request
    try:
        batch = batch_service.get_batch_by_id(batch_id)
        courses = course_service.get_active_courses()
        trainers = [t for t in get_all_trainers() if t.get('status') == 'Active']
        # Fetch current student IDs in this batch
        batch_students = batch_service.batch_model.get_students_by_batch(batch_id)
        batch_student_ids = [s["student_id"] for s in batch_students]

        return render_template(
            "batch_form.html",
            action="Edit",
            batch=batch,
            courses=courses,
            trainers=trainers,
            batch_student_ids=batch_student_ids
        )
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("batch_bp.list_batches"))


@batch_bp.route("/batches/<int:batch_id>/status", methods=["POST"])
def update_batch_status(batch_id):
    """
    Updates status of a batch directly (e.g. from dropdown or quick button).
    """
    status = request.form.get("status")
    try:
        res = batch_service.update_status(batch_id, status, updated_by="Admin")
        flash(res["message"], "success")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(request.referrer or url_for("batch_bp.list_batches"))


@batch_bp.route("/batches/<int:batch_id>/delete", methods=["POST"])
def delete_batch(batch_id):
    """
    Deletes a batch record if validation permits.
    """
    try:
        res = batch_service.delete_batch(batch_id)
        flash(res["message"], "success")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("batch_bp.list_batches"))


@batch_bp.route("/api/suggest-start-date")
def api_suggest_start_date():
    """
    AJAX endpoint to suggest a Monday start date for a batch.
    """
    course_id = request.args.get("course_id")
    if not course_id:
        return jsonify({"success": False, "error": "Missing course_id"}), 400

    try:
        suggested = batch_service.suggest_start_date(course_id)
        return jsonify({"success": True, "suggested_start_date": suggested})
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@batch_bp.route("/api/calculate-end-date")
def api_calculate_end_date():
    """
    AJAX endpoint for automatic end date estimation.
    """
    course_id = request.args.get("course_id")
    start_date = request.args.get("start_date")
    slot_type = request.args.get("slot_type")

    if not course_id or not start_date or not slot_type:
        return jsonify({"success": False, "error": "Missing parameters"}), 400

    try:
        res = batch_service.calculate_end_date(course_id, start_date, slot_type)
        if isinstance(res, dict):
            return jsonify({"success": True, "end_date": res.get("end_date")})
        return jsonify({"success": True, "end_date": res})
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@batch_bp.route("/api/recommendations/course/<int:course_id>")
def api_recommend_by_course(course_id):
    """
    AJAX endpoint for course-based hybrid AI recommendation.
    """
    try:
        data = ai_recommendation_service.get_course_recommendations(course_id)
        return jsonify({"success": True, **data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@batch_bp.route("/api/recommendations/trainer/<int:trainer_id>")
def api_recommend_by_trainer(trainer_id):
    """
    AJAX endpoint for trainer-based hybrid AI recommendation.
    """
    try:
        data = ai_recommendation_service.get_trainer_recommendations(trainer_id)
        return jsonify({"success": True, **data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@batch_bp.route("/api/courses/<int:course_id>/trainers")
def api_get_course_trainers(course_id):
    try:
        slot_type = request.args.get("slot_type")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        exclude_batch_id = request.args.get("exclude_batch_id")
        if exclude_batch_id:
            try:
                exclude_batch_id = int(exclude_batch_id)
            except ValueError:
                exclude_batch_id = None
        trainers = batch_service.get_trainers_for_course(
            course_id, slot_type, start_date, end_date, exclude_batch_id
        )
        return jsonify({"success": True, "trainers": trainers})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@batch_bp.route("/api/courses/<int:course_id>/students")
def api_get_course_students(course_id):
    try:
        slot_type = request.args.get("slot_type")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        exclude_batch_id = request.args.get("exclude_batch_id")
        if exclude_batch_id:
            try:
                exclude_batch_id = int(exclude_batch_id)
            except ValueError:
                exclude_batch_id = None
        students = batch_service.get_students_for_course(
            course_id, slot_type, start_date, end_date, exclude_batch_id
        )
        return jsonify({"success": True, "students": students})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@batch_bp.route("/api/batches/<int:batch_id>/sessions/<int:session_id>/substitutes")
def api_get_eligible_substitutes(batch_id, session_id):
    try:
        sessions = batch_service.batch_model.get_batch_sessions(batch_id)
        target_session = next((s for s in sessions if s["session_id"] == session_id), None)
        if not target_session:
            return jsonify({"success": False, "error": "Session not found."}), 404
            
        substitutes = batch_service.get_eligible_substitutes(
            batch_id=batch_id,
            session_date=target_session["session_date"],
            slot_type=target_session["slot_type"]
        )
        return jsonify({"success": True, "substitutes": substitutes})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@batch_bp.route("/batches/<int:batch_id>/sessions/<int:session_id>/manage", methods=["POST"])
def manage_session(batch_id, session_id):
    action = request.form.get("action")
    trainer_id = request.form.get("trainer_id")
    reason = request.form.get("cancellation_reason")
    
    try:
        res = batch_service.manual_manage_session(
            batch_id=batch_id,
            session_id=session_id,
            action=action,
            trainer_id=trainer_id,
            reason=reason,
            updated_by="Admin"
        )
        flash(res["message"], "success")
    except ValueError as e:
        flash(str(e), "error")
        
    return redirect(url_for("batch_bp.view_batch_details", batch_id=batch_id))


