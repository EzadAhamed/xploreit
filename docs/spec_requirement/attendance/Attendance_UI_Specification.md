# Student Attendance UI/Frontend Specification

#1. Objective
The UI layer provides the visual interface for users to interact with the Student Attendance module. It relies on HTML templates rendered via Flask's Jinja2 engine, styled with CSS, and enhanced with Javascript.

#2. Template Structure
All UI files should reside in the templates/ directory and extend a common base.html layout that includes the site navigation header, footer, and flash message container.

#3. Required Pages

#3.1 attendance_dashboard.html (Attendance Dashboard)
-Purpose: Display batch selection dropdown and global attendance alerts.
-Components:
  -Batch & Date Selection Form: Form submitting GET requests to marking grid route.
  -Stats Cards: Global attendance rate, active warnings count.
  -Alerts Pane: List of students currently flagged for > 3 consecutive absences.

#3.2 attendance_mark.html (Marking Grid Form)
-Purpose: Form used to record daily attendance status for a batch.
-Logic:
  -Pre-selects existing statuses if already recorded for the given date.
-Form Fields:
  -Date: date input (read-only or selectable).
  -Grid list of students showing Name.
  -For each student: Radio buttons for Present, Absent, Late, Excused.
  -For each student: Text input for Remarks.
-Actions:
  -Submit Button
  -Cancel Button

#3.3 attendance_batch_report.html (Batch Analytics)
-Purpose: Display individual student attendance metrics for a batch.
-Components:
  -Summary Stats: total sessions held, class average percentage.
  -Data Table: Student Name, Total Attended, Total Absent, Attendance Rate (%), Warnings.
  -Warning Indicators: Red highlight/badge for students < 75% or with consecutive absences.

#4. Flash Messages
-The UI must have a dedicated section that iterates over Flask's get_flashed_messages to display success or error banners.

#5. Javascript Interactions
-Ensure date selected is not in the future.
-Auto-update attendance status color/styles when changed by user (e.g. green for Present, red for Absent).
