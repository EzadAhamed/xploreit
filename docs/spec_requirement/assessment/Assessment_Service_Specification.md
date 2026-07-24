# Assessments Service Specification

#1. Objective
The Assessments Service acts as the business logic layer. It sits between the Routes (Controllers) and the Model.
Its responsibilities are to enforce business rules, validate data types, handle exceptions, and structure responses before they reach the routing layer.

#2. Service Responsibilities
The Assessments Service is responsible for:
-Validating input fields (title must not be empty, max_marks must cast to positive integer, date must validate).
-Enforcing grading constraints (marks obtained must not exceed max marks, student must be assigned to batch).
-Compiling statistics (class average, median, pass rate, highest and lowest scores, percentile ranks).
-Handling empty or invalid inputs by raising 'ValueError'.
-Returning structured dictionary envelopes.

The service must *never*:
-Execute raw SQL queries (delegated to the Model).
-Render HTML templates (delegated to the Routes).
-Directly parse 'request.form' or 'request.args' (delegated to the Routes).

#3. Method Specifications

#3.1 `create_assessment(batch_id, title, max_marks, assessment_date, description, created_by)`
-*Validation*:
  -title must be non-empty.
  -max_marks must cast to positive integer.
  -assessment_date must validate as ISO date and not be in the future.
-*Action*: Calls `AssessmentModel.create_assessment()`.
-*Returns*: `{"success": True, "message": "Assessment scheduled successfully.", "assessment_id": new_id}`
-*Raises*: `ValueError` on validation failure.

#3.2 `save_student_marks(assessment_id, marks_dict, remarks_dict, created_by)`
-*Validation*:
  -assessment_id must exist.
  -For each student: score must be positive and less than or equal to max_marks.
  -Student must be active in the batch.
-*Action*: Calls `StudentMarkModel.record_student_mark()` for each student.
-*Returns*: `{"success": True, "message": "Marks recorded successfully."}`
-*Raises*: `ValueError` on validation failure.

#3.3 `get_batch_performance_report(batch_id)`
-*Validation*: batch_id must cast to 'int' and be > 0.
-*Action*: Aggregates all test scores across the batch to calculate averages and relative student percentiles.
-*Returns*: Dictionary containing batch report details.
-*Raises*: `ValueError` if batch is invalid.

#4. Error Handling
All methods in the service layer should gracefully trap predictable errors and raise a standardized 'ValueError' with a user-friendly string message. The Route layer will catch this and display it to the user.
