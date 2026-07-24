from flask import Blueprint, render_template, request, redirect, url_for, flash
from services.review_service import ReviewService
from services.batch_service import BatchService
from services.student_service import StudentService
from services.trainer_service import get_all_trainers

review_bp = Blueprint("review_bp", __name__, url_prefix="/reviews")
review_service = ReviewService()
batch_service = BatchService()
student_service = StudentService()

@review_bp.route("/")
def list_reviews():
    """
    Displays feedback dashboard with filtered list of reviews.
    """
    target = request.args.get("target", "").strip()
    batch_id_str = request.args.get("batch_id", "").strip()

    reviews = []
    if batch_id_str:
        try:
            batch_id = int(batch_id_str)
            reviews = review_service.get_reviews_by_batch(batch_id, target or None)
        except ValueError:
            reviews = review_service.get_all_reviews()
    else:
        reviews = review_service.get_all_reviews()

    if target:
        reviews = [r for r in reviews if r["review_target"] == target]

    batches = batch_service.get_all_batches()
    stats = {
        "average_rating": round(sum(r["rating"] for r in reviews) / len(reviews), 2) if reviews else 0.0,
        "total_reviews": len(reviews)
    }

    return render_template(
        "reviews.html",
        reviews=reviews,
        batches=batches,
        stats=stats,
        selected_target=target,
        selected_batch=batch_id_str
    )

@review_bp.route("/create", methods=["GET", "POST"])
def create_review():
    """
    Form to add feedback and process submission.
    """
    batches = batch_service.get_all_batches()
    students = student_service.get_all_students()
    trainers = get_all_trainers()

    if request.method == "POST":
        batch_id = request.form.get("batch_id")
        student_id = request.form.get("student_id") or None
        trainer_id = request.form.get("trainer_id") or None
        reviewer_type = request.form.get("reviewer_type")
        review_target = request.form.get("review_target")
        rating = request.form.get("rating")
        feedback = request.form.get("feedback")

        try:
            res = review_service.submit_review(
                batch_id=batch_id,
                student_id=student_id,
                trainer_id=trainer_id,
                reviewer_type=reviewer_type,
                review_target=review_target,
                rating=rating,
                feedback=feedback,
                created_by="Admin"
            )
            flash(res["message"], "success")
            return redirect(url_for("review_bp.list_reviews"))
        except ValueError as e:
            flash(str(e), "error")
            return render_template(
                "review_form.html",
                batches=batches,
                students=students,
                trainers=trainers,
                review=request.form
            )

    return render_template(
        "review_form.html",
        batches=batches,
        students=students,
        trainers=trainers,
        review=None
    )

@review_bp.route("/<int:review_id>/delete", methods=["POST"])
def delete_review(review_id):
    """
    Deletes feedback record.
    """
    try:
        res = review_service.delete_review(review_id)
        flash(res["message"], "success")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("review_bp.list_reviews"))
