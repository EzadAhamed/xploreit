# Student Reviews Service Specification

#1. Objective
The Student Reviews Service acts as the business logic layer. It sits between the Routes (Controllers) and the Model.
Its responsibilities are to enforce business rules, validate data types, handle exceptions, and structure responses before they reach the routing layer.

#2. Service Responsibilities
The Student Reviews Service is responsible for:
-Validating input fields (ratings must cast to integer and be 1 to 5, feedback must be non-empty).
-Authorizing review actions based on registrations (e.g. check if student is in batch to review it).
-Calculating average ratings for course/batch/trainer scorecards.
-Handling empty or invalid inputs by raising 'ValueError'.
-Returning normalized response envelopes.

The service must *never*:
-Execute raw SQL queries (delegated to the Model).
-Render HTML templates (delegated to the Routes).
-Directly parse 'request.form' or 'request.args' (delegated to the Routes).

#3. Method Specifications

#3.1 `submit_review(batch_id, student_id, trainer_id, reviewer_type, review_target, rating, feedback, created_by)`
-*Validation*:
  -rating must be between 1 and 5.
  -feedback must be non-empty and at least 5 characters.
  -reviewer must have active registration (student in batch, or trainer leading batch).
-*Action*: Calls `ReviewModel.create_review()`.
-*Returns*: `{"success": True, "message": "Feedback submitted successfully."}`
-*Raises*: `ValueError` on validation failure.

#3.2 `get_batch_feedback_summary(batch_id)`
-*Validation*: batch_id must cast to 'int' and be > 0.
-*Action*: Compiles average rating, total count, and comment categories.
-*Returns*: Dictionary containing feedback aggregation.
-*Raises*: `ValueError` if batch is invalid.

#3.3 `get_trainer_rating(trainer_id)`
-*Validation*: trainer_id must cast to 'int' and be > 0.
-*Action*: Calls model to fetch all reviews with target 'Trainer' and trainer_id, and computes mean rating.
-*Returns*: Float (average rating).
-*Raises*: `ValueError` if trainer not found.

#4. Error Handling
All methods in the service layer should gracefully trap predictable errors and raise a standardized 'ValueError' with a user-friendly string message. The Route layer will catch this and display it to the user.
