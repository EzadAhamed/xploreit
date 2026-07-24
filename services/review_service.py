from models.review import ReviewModel
from models.batch import BatchModel

class ReviewService:
    def __init__(self):
        self.model = ReviewModel()
        self.batch_model = BatchModel()

    def submit_review(self, batch_id, student_id, trainer_id, reviewer_type, review_target, rating, feedback, created_by="Admin"):
        # Validate rating
        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                raise ValueError("Rating must be an integer between 1 and 5.")
        except (ValueError, TypeError):
            raise ValueError("Rating must be an integer between 1 and 5.")

        # Validate feedback
        if not feedback or not feedback.strip():
            raise ValueError("Feedback comments cannot be empty.")
        if len(feedback.strip()) < 5:
            raise ValueError("Feedback comments must be at least 5 characters long.")

        # Validate batch exists
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")

        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            raise ValueError("Batch not found.")

        # Cast entities
        clean_student_id = None
        if student_id:
            try:
                clean_student_id = int(student_id)
            except ValueError:
                raise ValueError("Invalid student ID.")

        clean_trainer_id = None
        if trainer_id:
            try:
                clean_trainer_id = int(trainer_id)
            except ValueError:
                raise ValueError("Invalid trainer ID.")

        # Authorize/validate review context
        if reviewer_type == 'Student':
            # Check student enrollment in batch
            if not clean_student_id:
                raise ValueError("Student ID is required for student reviews.")
            is_enrolled = self.batch_model.check_student_course_enrollment(clean_student_id, batch['course_id'])
            # Alternatively check if in this specific batch
            students_in_batch = self.batch_model.get_students_by_batch(batch_id)
            is_in_batch = any(s['student_id'] == clean_student_id for s in students_in_batch)
            if not is_in_batch:
                raise ValueError("Student is not registered in this batch.")

        elif reviewer_type == 'Trainer':
            # Check trainer assignment in batch
            if not clean_trainer_id:
                raise ValueError("Trainer ID is required for trainer reviews.")
            if batch['trainer_id'] != clean_trainer_id:
                raise ValueError("Trainer is not assigned to this batch.")

        # Insert review
        new_id = self.model.create_review(
            batch_id=batch_id,
            student_id=clean_student_id,
            trainer_id=clean_trainer_id,
            reviewer_type=reviewer_type,
            review_target=review_target,
            rating=rating,
            feedback=feedback.strip(),
            created_by=created_by
        )

        return {"success": True, "message": "Feedback submitted successfully.", "review_id": new_id}

    def get_all_reviews(self):
        return self.model.get_all_reviews()

    def get_reviews_by_batch(self, batch_id, review_target=None):
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")
        return self.model.get_reviews_by_batch(batch_id, review_target)

    def get_reviews_about_student(self, student_id):
        try:
            student_id = int(student_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid student ID.")
        return self.model.get_reviews_about_student(student_id)

    def get_reviews_about_trainer(self, trainer_id):
        try:
            trainer_id = int(trainer_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid trainer ID.")
        return self.model.get_reviews_about_trainer(trainer_id)

    def get_batch_feedback_summary(self, batch_id):
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")
        return self.model.get_review_statistics(batch_id=batch_id)

    def get_trainer_rating(self, trainer_id):
        try:
            trainer_id = int(trainer_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid trainer ID.")
        stats = self.model.get_review_statistics(trainer_id=trainer_id)
        return stats["average_rating"]

    def delete_review(self, review_id):
        try:
            review_id = int(review_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid review ID.")
        success = self.model.delete_review(review_id)
        if not success:
            raise ValueError("Failed to delete review.")
        return {"success": True, "message": "Review deleted successfully."}
