# Student Attendance Route Specification

#1. Objective
The Student Attendance Route module acts as the Controller layer. It intercepts HTTP requests from the browser, extracts parameters and form data, invokes the 'StudentAttendanceService', manages flash messaging, and returns rendered HTML templates or redirects.

#2. Route Responsibilities
The Student Attendance Routes are responsible for:
-Registering a Flask Blueprint ('attendance_student_bp') with a 'students/attendance' URL prefix.
-Handling GET and POST requests.
-Reading user input from request.args (URL parameters) and request.form (POST bodies).
-Passing extracted data to the Service Layer.
-Catching ValueError exceptions raised by the Service layer and converting them into UI error messages via flash().
-Returning HTTP redirects or rendering specific Jinja2 templates.

The route must *never*:
-Execute SQL queries.
-Contain complex business logic (e.g., verifying date format).
-Directly access the Database Model.

#3. Endpoints

#3.1 GET /attendance/students
-*Purpose*: Display the attendance dashboard with batch selection and global stats.
-*Action*: Calls `student_attendance_service.get_dashboard_statistics()`.
-*Response*: Renders `attendance_dashboard.html`.

#3.2 GET /attendance/students/batch/<int:batch_id>/mark
-*Purpose*: Display the marking sheet for the selected batch on a given date.
-Query Parameters:
  -date (optional): The date to mark attendance for (YYYY-MM-DD).
-*Action*: Calls `student_attendance_service.get_marking_sheet()`.
-*Response*: Renders `attendance_mark.html` passing students and existing marks.

#3.3 POST /attendance/students/batch/<int:batch_id>/mark
-*Purpose*: Process the form submission for marking attendance.
-Form Data:
  -date: The attendance date.
  -status: A dictionary or list of statuses per student.
  -remarks: A dictionary or list of remarks per student.
-*Action*: Calls `student_attendance_service.mark_attendance()`.
-*Response*: 
  -On Success: flash success message, redirect to dashboard or marking sheet.
  -On Error: flash error message, re-render `attendance_mark.html`.

#3.4 GET /attendance/students/report/batch/<int:batch_id>
-*Purpose*: Show attendance analytics and consecutive absences warnings for a batch.
-*Action*: Calls `student_attendance_service.get_batch_report()`.
-*Response*: Renders `attendance_batch_report.html` passing stats and student records.
