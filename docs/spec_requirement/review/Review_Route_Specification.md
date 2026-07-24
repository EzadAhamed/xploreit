# Student Reviews Route Specification

#1. Objective
The Student Reviews Route module acts as the Controller layer. It intercepts HTTP requests from the browser, extracts parameters and form data, invokes the 'ReviewService', manages flash messaging, and returns rendered HTML templates or redirects.

#2. Route Responsibilities
The Student Reviews Routes are responsible for:
-Registering a Flask Blueprint ('review_bp') with a 'reviews' URL prefix.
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

#3.1 GET /reviews/
-*Purpose*: Display the feedback dashboard, aggregate review stats, and list reviews.
-Query Parameters:
  -target (optional): "Student", "Trainer", "Batch", or "Course".
  -batch_id (optional): Filter by batch.
-*Action*: Calls `review_service.get_all_reviews()` or filtered variations.
-*Response*: Renders `reviews.html` passing reviews list and aggregate rating stats.

#3.2 GET /reviews/create
-*Purpose*: Show the HTML form to write a new review.
-Query Parameters:
  -batch_id: The batch context.
  -review_target: Target of the review.
-*Response*: Renders `review_form.html`.

#3.3 POST /reviews/create
-*Purpose*: Process the feedback form submission.
-Form Data: batch_id, student_id, trainer_id, reviewer_type, review_target, rating, feedback.
-*Action*: Calls `review_service.submit_review()`.
-*Response*: 
  -On Success: flash success message, redirect to reviews.
  -On Error: flash error message, re-render `review_form.html`.

#3.4 POST /reviews/<int:review_id>/delete
-*Purpose*: Delete a review entry.
-*Action*: Calls `review_service.delete_review()`.
-*Response*: Redirect to reviews page with success/error flash message.
