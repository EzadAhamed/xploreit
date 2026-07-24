# Assessments UI/Frontend Specification

#1. Objective
The UI layer provides the visual interface for users to interact with the Assessments & Grades module. It relies on HTML templates rendered via Flask's Jinja2 engine, styled with CSS, and enhanced with Javascript.

#2. Template Structure
All UI files should reside in the templates/ directory and extend a common base.html layout that includes the site navigation header, footer, and flash message container.

#3. Required Pages

#3.1 assessments.html (Assessment List Dashboard)
-Purpose: Display scheduled assessments and basic batch statistics.
-Components:
  -Batch Selection: dropdown selection to filter tests.
  -Stats Cards: Total tests held, class average percentage.
  -Data Table: Title, Date, Max Marks, Actions.
  -Actions:
    -Create Assessment button linking to /assessments/create.
    -Enter Marks button linking to /assessments/<id>/marks.
    -Delete button (submitting POST to /assessments/<id>/delete).

#3.2 assessment_form.html (Create Assessment Form)
-Purpose: Form used to schedule a new test.
-Form Fields:
  -Select Batch: dropdown.
  -Assessment Title: text input, required.
  -Description: textarea.
  -Max Marks: number input, default 100, required.
  -Assessment Date: date input, required.
-Actions:
  -Submit Button
  -Cancel Button

#3.3 assessment_marks.html (Grading Sheet Grid)
-Purpose: Form used to enter student grades.
-Logic:
  -Pre-fills existing scores if already entered.
-Form Fields:
  -Grid list of enrolled students.
  -For each student: Marks Obtained number input (max validation constraint matching max_marks).
  -For each student: Remarks text input.
-Actions:
  -Submit Button
  -Cancel Button

#3.4 assessment_batch_report.html (Batch Analytics)
-Purpose: Display individual student performance analytics.
-Components:
  -Summary Stats: overall average, pass/fail counts, highest score.
  -Data Table: Student Name, Tests Attended, Cumulative Average, Relative Percentile, Performance Category (Excellent, Good, Pass, Fail).

#4. Flash Messages
-The UI must have a dedicated section that iterates over Flask's get_flashed_messages to display success or error banners.

#5. Javascript Interactions
-Score Validation: Client-side validation ensuring that Marks Obtained input values do not exceed Max Marks.
