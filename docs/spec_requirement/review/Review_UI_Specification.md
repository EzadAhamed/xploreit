# Student Reviews UI/Frontend Specification

#1. Objective
The UI layer provides the visual interface for users to interact with the Student & Course Reviews module. It relies on HTML templates rendered via Flask's Jinja2 engine, styled with CSS, and enhanced with Javascript.

#2. Template Structure
All UI files should reside in the templates/ directory and extend a common base.html layout that includes the site navigation header, footer, and flash message container.

#3. Required Pages

#3.1 reviews.html (Reviews Feed Dashboard)
-Purpose: Display the consolidated list of reviews and aggregate scores.
-Components:
  -Filter Panel: dropdown selectors to filter by Review Target, Batch, and Rating.
  -Stats Widget: Shows overall class rating score in stars.
  -Review List: A grid displaying cards with reviewer type, date, star icons, and text feedback.
  -Delete Actions: accessible to Admins to remove flag reviews.

#3.2 review_form.html (Add Feedback Form)
-Purpose: A form used to write a new review for a batch, trainer, or student.
-Logic:
  -Jinja2 logic configures fields depending on the target type.
-Form Fields:
  -Select Batch: dropdown.
  -Review Target: read-only text or select list.
  -Rating: interactive star rating component (1-5), required.
  -Feedback Text: textarea, required.
-Actions:
  -Submit Button
  -Cancel Button

#4. Flash Messages
-The UI must have a dedicated section that iterates over Flask's get_flashed_messages to display success or error banners.

#5. Javascript Interactions
-Star Selector: Interactive visual selector that updates the hidden input field value (1-5) on click.
-Validation: Ensure comment textarea is not blank before sending request.
