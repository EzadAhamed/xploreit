# Student Attendance Service Specification

#1. Objective
The Student Attendance Service acts as the business logic layer. It sits between the Routes (Controllers) and the Model.
Its responsibilities are to enforce business rules, validate data types, handle exceptions, and structure responses before they reach the routing layer.

#2. Service Responsibilities
The Student Attendance Service is responsible for:
-Converting data types (e.g., date strings to Date objects).
-Enforcing business rules (e.g., checking that date is not in the future, checking student's active status).
-Checking for consecutive absences (> 3 days) and triggering alerts.
-Handling empty or invalid inputs by raising 'ValueError'.
-Returning normalized responses.

The service must *never*:
-Execute raw SQL queries (delegated to the Model).
-Render HTML templates (delegated to the Routes).
-Directly parse 'request.form' or 'request.args' (delegated to the Routes).

#3. Method Specifications

#3.1 `mark_attendance(batch_id, date_str, attendance_records, created_by)`
-*Validation*:
  -date_str must validate as YYYY-MM-DD format and must not be in the future.
  -All student IDs in attendance_records must be actively assigned to batch_id.
  -Status must be one of 'Present', 'Absent', 'Late', 'Excused'.
-*Action*: Calls `StudentAttendanceModel.record_attendance()` for each student record. Checks for > 3 consecutive absences; if found, logs/triggers alert.
-*Returns*: `{"success": True, "message": "Attendance marked successfully."}`
-*Raises*: `ValueError` on validation failure.

#3.2 `get_marking_sheet(batch_id, date_str)`
-*Validation*: batch_id must cast to 'int' and be > 0.
-*Action*: Retrieves students assigned to the batch and merges their marked attendance status for the date.
-*Returns*: List of student records with their attendance status and remarks.
-*Raises*: `ValueError` if batch is invalid.

#3.3 `get_batch_report(batch_id)`
-*Validation*: batch_id must cast to 'int' and be > 0.
-*Action*: Compiles statistics (total sessions, student percentages, warning status).
-*Returns*: Dictionary containing analytics and lists of flagged students.
-*Raises*: `ValueError` if batch is invalid.

#4. Error Handling
All methods in the service layer should gracefully trap predictable errors and raise a standardized 'ValueError' with a user-friendly string message. The Route layer will catch this and display it to the user.
