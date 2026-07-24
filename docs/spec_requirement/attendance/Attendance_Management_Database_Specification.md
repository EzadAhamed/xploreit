# Student Attendance Database Specification

#Module Name
Student Attendance Management

#Purpose 
The Student Attendance module tracks and manages daily attendance records for students registered in batches. It supports marking attendance, tracking historical records, and identifying persistent absenteeism.

#Database
-Engine: SQLite3
-Database File: batch_planner.db

#Table: student_attendance

#Fields
1.attendance_id
-Integer
-Primary Key
-Auto Increment
-Unique attendance identifier.

2.student_id
-Integer
-Required
-References student(student_id) ON DELETE CASCADE.

3.batch_id
-Integer
-Required
-References batch(batch_id) ON DELETE CASCADE.

4.date
-Text
-Required
-YYYY-MM-DD format.

5.status
-Text
-Required
-Allowed values: Present, Absent, Late, Excused.

6.remarks
-Text
-Optional
-Notes or reasons for leave.

7.created_at
-DateTime
-Automatically generated using CURRENT_TIMESTAMP.

8.updated_at
-DateTime
-Automatically initialized using CURRENT_TIMESTAMP.
-Should be updated whenever the record is modified.

9.created_by
-Text
-Optional
-Stores creator information.

10.updated_by
-Text
-Optional
-Stores last modifier information.

#Indexes
#idx_attendance_student_batch_date
Unique index on (student_id, batch_id, date) to prevent duplicate daily entries for a student.

#idx_attendance_batch_date
Optimizes retrieving attendance for a specific batch on a specific date.

#Business Rules
-A student must be assigned to the batch (student_register.status = 'assigned') to have attendance marked.
-The date of attendance cannot be in the future.
-If a student is marked Absent for more than 3 consecutive active batch days, the system triggers an automatic email alert (BR-Attendance-01).

#Relationships
-student (Parent) -> student_attendance (Child) (1-to-many, cascade delete)
-batch (Parent) -> student_attendance (Child) (1-to-many, cascade delete)
