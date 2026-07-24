Student Reviews Model Specification

#1.Objective

The Review Model acts as the bridge between the application and the database.

Its responsibilities are limited to:

*Executing SQL queries
*Reading review records
*Writing review records
*Updating review records
*Deleting review records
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

The Review Model is responsible for:

#1.Create

*Insert a new review record into the database.

#2.Read

Retrieve:
*All reviews
*Reviews by batch_id and review_target
*Reviews about a specific student
*Reviews about a specific trainer
*Aggregate stats (average ratings)

#3.Update

Modify existing review information.
Update only:
*rating
*feedback
*updated_by
*updated_at

#4.Delete

Remove review records.

#5.Search

Search reviews by:
*feedback text
*reviewer_type

#3.Model Responsibilities Matrix

Operation       Responsibility 
Insert Review   Yes            
Update Review   Yes            
Delete Review   Yes            
Retrieve Review Yes            
Validation      No             
Business Rules  No             
HTML            No             
AI              No             
Reports         No             

#4. Required Database Operations

The model supports the following operations.
#Review CRUD
*Create Review
*Get Reviews by Batch and Target
*Get Reviews for Student
*Get Reviews for Trainer
*Get Review Statistics
*Update Review
*Delete Review

#5.Model Scope
##The Review Model SHALL
*Read data
*Write data
*Update data
*Delete data
*Execute SQL
*Return query results

##The Review Model SHALL NOT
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
Purpose:Insert a new review into the review table.

#Table Used
review

#Columns Inserted
*batch_id
*student_id
*trainer_id
*reviewer_type
*review_target
*rating
*feedback
*created_by

#Return
*New Review ID
*Database Error

#Read
Retrieve:
#Single record Using: review_id
#By Batch and Target Using: batch_id, review_target
#By Student Using: student_id
#By Trainer Using: trainer_id

#Update

Allow updating:
*rating
*feedback
*updated_at
*updated_by

Never update:
*review_id
*batch_id
*student_id
*trainer_id
*created_at
*created_by

#Delete
Delete record using: review_id Only database deletion.

#7. Data Mapping
Database Column Model Property 
review_id       review_id     
batch_id        batch_id      
student_id      student_id    
trainer_id      trainer_id    
reviewer_type   reviewer_type 
review_target   review_target 
rating          rating        
feedback        feedback      
created_at      created_at    
updated_at      updated_at    
created_by      created_by    
updated_by      updated_by    

#8. Input Requirements

The model expects validated data from the Service Layer.

#9. Output Specification

#On Success
Returns:
*Review ID
*Review Object
*List of Review Objects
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
The model should use indexes on batch_id and student_id/trainer_id to optimize query retrieval speeds.

#13.Dependencies
The Review Model depends on:
*SQLite3
*Database Connection Module
*review Table
It must not depend on Routes, Services, Templates, Frontend, or AI Modules.

#14.Request Flow
Browser -> Routes -> Service -> Model -> SQLite Database

#15.Deliverables
The Model provides:
*Database CRUD operations
*Review lookup operations
*Aggregate statistics queries
*Database error handling
*Secure SQL execution
