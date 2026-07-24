# Assessments Route Specification

#1. Objective
The Assessments Route module acts as the Controller layer. It intercepts HTTP requests from the browser, extracts parameters and form data, invokes the 'AssessmentService', manages flash messaging, and returns rendered HTML templates or redirects.

#2. Route Responsibilities
The Assessments Routes are responsible for:
-Registering a Flask Blueprint ('assessment_bp') with an 'assessments' URL prefix.
-Handling GET and POST requests.
-Reading user input from request.args (URL parameters) and request.form (POST bodies).
-Passing extracted data to the Service Layer.
-Catching ValueError exceptions raised by the Service layer and converting them into UI error messages via flash().
-Returning HTTP redirects or rendering specific Jinja2 templates.

The route must *never*:
-Execute SQL queries.
-Contain complex business logic.
-Directly access the Database Model.

#3. Endpoints

#3.1 GET /assessments/
-*Purpose*: Display the list of all assessments scheduled in a batch.
-Query Parameters:
  -batch_id (optional): Filter assessments by batch.
-*Action*: Calls `assessment_service.get_assessments_by_batch()`.
-*Response*: Renders `assessments.html` passing assessments.

#3.2 GET /assessments/create
-*Purpose*: Show the HTML form to schedule a new test/assignment.
-*Response*: Renders `assessment_form.html`.

#3.3 POST /assessments/create
-*Purpose*: Process the form submission to schedule a new assessment.
-Form Data: batch_id, title, description, max_marks, assessment_date.
-*Action*: Calls `assessment_service.create_assessment()`.
-*Response*: 
  -On Success: flash success message, redirect to assessments page.
  -On Error: flash error message, re-render `assessment_form.html`.

#3.4 GET /assessments/<int:assessment_id>/marks
-*Purpose*: Display the student grading sheet grid for a specific test.
-*Action*: Calls `assessment_service.get_marking_grid()`.
-*Response*: Renders `assessment_marks.html` passing students list and current marks.

#3.5 POST /assessments/<int:assessment_id>/marks
-*Purpose*: Submit student score records.
-Form Data:
  -marks: dictionary/list mapping student IDs to scores.
  -remarks: dictionary/list mapping student IDs to grading feedback.
-*Action*: Calls `assessment_service.save_student_marks()`.
-*Response*: 
  -On Success: flash success message, redirect to grading sheet.
  -On Error: flash error message, re-render `assessment_marks.html`.

#3.6 GET /assessments/report/batch/<int:batch_id>
-*Purpose*: View batch analytics and student percentile grades.
-*Action*: Calls `assessment_service.get_batch_performance_report()`.
-*Response*: Renders `assessment_batch_report.html` passing report stats.
