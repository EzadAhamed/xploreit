# Student Reviews Database Specification

#Module Name
Student & Course Review Management

#Purpose 
The Reviews module stores ratings and feedback from students about courses and batches, and vice versa (trainer feedback on students). It facilitates quality reviews, batch feedback consolidation, and evaluation of course outcomes.

#Database
-Engine: SQLite3
-Database File: batch_planner.db

#Table: review

#Fields
1.review_id
-Integer
-Primary Key
-Auto Increment
-Unique review identifier.

2.batch_id
-Integer
-Required
-References batch(batch_id) ON DELETE CASCADE.

3.student_id
-Integer
-Optional
-References student(student_id) ON DELETE CASCADE.

4.trainer_id
-Integer
-Optional
-References trainer(trainer_id) ON DELETE SET NULL.

5.reviewer_type
-Text
-Required
-Allowed values: Student, Trainer, Admin.

6.review_target
-Text
-Required
-Allowed values: Student, Trainer, Batch.

7.rating
-Integer
-Required
-Must be between 1 and 5.

8.feedback
-Text
-Required
-Review comments and notes.

9.created_at
-DateTime
-Automatically generated using CURRENT_TIMESTAMP.

10.updated_at
-DateTime
-Automatically initialized using CURRENT_TIMESTAMP.
-Should be updated whenever the record is modified.

11.created_by
-Text
-Optional
-Stores creator information.

12.updated_by
-Text
-Optional
-Stores last modifier information.

#Indexes
#idx_review_batch_target
Optimizes querying reviews for a batch and target type.

#idx_review_student
Optimizes querying reviews related to a student.

#Business Rules
-Rating must be between 1 and 5.
-Feedback text is mandatory.
-A student can review a batch/course only if they are registered in that batch.
-A trainer can review a student only if they are assigned to the batch the student is enrolled in.

#Relationships
-batch (Parent) -> review (Child) (1-to-many, cascade delete)
-student (Parent) -> review (Child) (1-to-many, cascade delete)
-trainer (Parent) -> review (Child) (1-to-many, set null on delete)
