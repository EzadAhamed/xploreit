# Assessments Database Specification

#Module Name
Assessments & Student Marks Management

#Purpose 
The Assessments module manages tests, assignments, and quizzes scheduled within batches, tracking individual student marks and compiling overall performance statistics.

#Database
-Engine: SQLite3
-Database File: batch_planner.db

#Table: assessment

#Fields
1.assessment_id
-Integer
-Primary Key
-Auto Increment
-Unique assessment identifier.

2.batch_id
-Integer
-Required
-References batch(batch_id) ON DELETE CASCADE.

3.title
-Text
-Required
-Title of the test or assignment.

4.description
-Text
-Optional
-Assessment syllabus or guidelines.

5.max_marks
-Integer
-Required
-Must be greater than 0.

6.assessment_date
-Text
-Required
-YYYY-MM-DD format.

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


#Table: student_mark

#Fields
1.mark_id
-Integer
-Primary Key
-Auto Increment
-Unique mark record identifier.

2.assessment_id
-Integer
-Required
-References assessment(assessment_id) ON DELETE CASCADE.

3.student_id
-Integer
-Required
-References student(student_id) ON DELETE CASCADE.

4.marks_obtained
-Real
-Required
-Must be greater than or equal to 0.0.

5.remarks
-Text
-Optional
-Grading notes or student feedback.

6.created_at
-DateTime
-Automatically generated using CURRENT_TIMESTAMP.

7.updated_at
-DateTime
-Automatically initialized using CURRENT_TIMESTAMP.
-Should be updated whenever the record is modified.

8.created_by
-Text
-Optional
-Stores creator information.

9.updated_by
-Text
-Optional
-Stores last modifier information.

#Indexes
#idx_assessment_batch
Optimizes looking up assessments for a specific batch.

#idx_student_mark_composite
Unique index on (assessment_id, student_id) to prevent duplicate score sheets.

#Business Rules
-Marks obtained cannot exceed max marks defined in the parent assessment.
-Students must be assigned to the batch matching batch_id to receive marks.
-Assessment date cannot be in the future.

#Relationships
-batch (Parent) -> assessment (Child) (1-to-many, cascade delete)
-assessment (Parent) -> student_mark (Child) (1-to-many, cascade delete)
-student (Parent) -> student_mark (Child) (1-to-many, cascade delete)
