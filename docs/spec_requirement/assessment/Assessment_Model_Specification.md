Assessments Model Specification

#1.Objective

The Assessments Model acts as the bridge between the application and the database.

Its responsibilities are limited to:

*Executing SQL queries
*Reading assessment and mark records
*Writing assessment and mark records
*Updating assessment and mark records
*Deleting assessment and mark records
*Returning query results
*Managing database connections

The model must never:

*Validate user input
*Check business rules
*Generate HTML
*Handle HTTP requests
*Perform authentication
*Perform authorization
*Call AI modules
*Generate reports


#2.Model Responsibilities

The Assessment & StudentMark Models are responsible for:

#1.Create

*Insert a new assessment into the database.
*Insert or replace student scores.

#2.Read

Retrieve:
*All assessments in a batch
*Single assessment details
*All grades/marks for an assessment
*Grade history for a student
*Aggregated performance stats (average, highest, lowest scores)

#3.Update

Modify existing assessment or score details.
Update only:
*title, description, max_marks, assessment_date (for assessment)
*marks_obtained, remarks (for student_mark)
*updated_by
*updated_at

#4.Delete

Remove assessments or score entries from the database.

#3.Model Responsibilities Matrix

Operation           Responsibility 
Insert Assessment   Yes            
Insert Marks        Yes            
Update Assessment   Yes            
Update Marks        Yes            
Delete Assessment   Yes            
Delete Marks        Yes            
Validation          No             
Business Rules      No             
HTML                No             
AI                  No             
Reports             No             

#4. Required Database Operations

The model supports the following operations.
#Assessment CRUD
*Create Assessment
*Get Assessment by ID
*Get Assessments by Batch
*Update Assessment
*Delete Assessment

#Student Mark CRUD
*Create/Record Student Mark
*Get Marks by Assessment
*Get Marks by Student
*Update Student Mark
*Delete Student Mark

#5.Model Scope
##The Assessment Model SHALL
*Read data
*Write data
*Update data
*Delete data
*Execute SQL
*Return query results

##The Assessment Model SHALL NOT
*Validate form input
*Check business rules
*Generate HTML
*Handle HTTP requests
*Perform authentication
*Perform authorization
*Call AI modules
*Generate reports

#6.CRUD Responsibilities
#Create
Purpose:Insert a new test or student mark into the database.

#Tables Used
assessment, student_mark

#Columns Inserted
*batch_id, title, description, max_marks, assessment_date, created_by (assessment)
*assessment_id, student_id, marks_obtained, remarks, created_by (student_mark)

#Return
*New ID
*Database Error

#Read
Retrieve:
#Single record Using: assessment_id / mark_id
#By Batch Using: batch_id
#By Assessment Using: assessment_id
#By Student Using: student_id

#Update

Allow updating:
*title, description, max_marks, assessment_date
*marks_obtained, remarks
*updated_at
*updated_by

Never update IDs or created audit columns.

#Delete
Delete record using: ID Only database deletion.

#7. Data Mapping
Database Column Model Property 
assessment_id   assessment_id 
batch_id        batch_id      
title           title         
description     description   
max_marks       max_marks     
assessment_date assessment_date
mark_id         mark_id       
student_id      student_id    
marks_obtained  marks_obtained
remarks         remarks       
created_at      created_at    
updated_at      updated_at    
created_by      created_by    
updated_by      updated_by    

#8. Input Requirements

The model expects validated data from the Service Layer.

#9. Output Specification

#On Success
Returns:
*ID
*Object Details
*List of Score Cards
*Success Status

#On Failure
Returns:
*None
*False
*Empty List

#10. Error Handling
The model reports database connection failures, SQL syntax errors, constraint violations, and transaction failures to the Service Layer without converting them into user-friendly messages.

#11. Security Requirements
The Model must use parameterized SQL queries, prevent SQL injection, and use centralized database connections.

#12. Performance Requirements
The model should use indexes on batch_id and student_id/assessment_id to optimize query retrieval speeds.

#13.Dependencies
The Assessments Model depends on:
*SQLite3
*Database Connection Module
*assessment, student_mark Tables
It must not depend on Routes, Services, Templates, Frontend, or AI Modules.

#14.Request Flow
Browser -> Routes -> Service -> Model -> SQLite Database

#15.Deliverables
The Model provides:
*Database CRUD operations
*Score sheets mapping
*Aggregate performance queries
*Database error handling
*Secure SQL execution
