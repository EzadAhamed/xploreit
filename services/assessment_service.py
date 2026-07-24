from models.assessment import AssessmentModel
from models.batch import BatchModel
import datetime

class AssessmentService:
    def __init__(self):
        self.model = AssessmentModel()
        self.batch_model = BatchModel()

    def create_assessment(self, batch_id, title, max_marks, assessment_date, description=None, created_by="Admin"):
        if not title or not title.strip():
            raise ValueError("Assessment title cannot be empty.")

        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")

        try:
            max_marks = int(max_marks)
            if max_marks <= 0:
                raise ValueError("Maximum marks must be greater than zero.")
        except (ValueError, TypeError):
            raise ValueError("Maximum marks must be a positive integer.")

        if not assessment_date:
            raise ValueError("Assessment date is required.")
        try:
            date_obj = datetime.date.fromisoformat(assessment_date)
            # Typically assessments are set for dates in the batch run-time, we can check date ranges or not.
            # But let's check it's not a future date if it's already held. Usually assessments can be scheduled in future.
        except ValueError:
            raise ValueError("Invalid date format. Expected YYYY-MM-DD.")

        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            raise ValueError("Batch not found.")

        new_id = self.model.create_assessment(
            batch_id=batch_id,
            title=title.strip(),
            description=description.strip() if description else None,
            max_marks=max_marks,
            assessment_date=assessment_date,
            created_by=created_by
        )

        return {"success": True, "message": "Assessment scheduled successfully.", "assessment_id": new_id}

    def get_assessment_by_id(self, assessment_id):
        try:
            assessment_id = int(assessment_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid assessment ID.")
        assessment = self.model.get_assessment_by_id(assessment_id)
        if not assessment:
            raise ValueError("Assessment not found.")
        return assessment

    def get_assessments_by_batch(self, batch_id):
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")
        return self.model.get_assessments_by_batch(batch_id)

    def update_assessment(self, assessment_id, title, description, max_marks, assessment_date, updated_by="Admin"):
        try:
            assessment_id = int(assessment_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid assessment ID.")

        # Ensure exists
        self.get_assessment_by_id(assessment_id)

        if not title or not title.strip():
            raise ValueError("Assessment title cannot be empty.")

        try:
            max_marks = int(max_marks)
            if max_marks <= 0:
                raise ValueError("Maximum marks must be greater than zero.")
        except (ValueError, TypeError):
            raise ValueError("Maximum marks must be a positive integer.")

        if not assessment_date:
            raise ValueError("Assessment date is required.")
        try:
            datetime.date.fromisoformat(assessment_date)
        except ValueError:
            raise ValueError("Invalid date format. Expected YYYY-MM-DD.")

        success = self.model.update_assessment(
            assessment_id=assessment_id,
            title=title.strip(),
            description=description.strip() if description else None,
            max_marks=max_marks,
            assessment_date=assessment_date,
            updated_by=updated_by
        )

        if not success:
            raise ValueError("Failed to update assessment.")

        return {"success": True, "message": "Assessment updated successfully."}

    def delete_assessment(self, assessment_id):
        try:
            assessment_id = int(assessment_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid assessment ID.")
        self.get_assessment_by_id(assessment_id)
        success = self.model.delete_assessment(assessment_id)
        if not success:
            raise ValueError("Failed to delete assessment.")
        return {"success": True, "message": "Assessment deleted successfully."}

    def save_student_marks(self, assessment_id, marks_dict, remarks_dict, created_by="Admin"):
        assessment = self.get_assessment_by_id(assessment_id)
        max_marks = assessment["max_marks"]

        # Validate all marks first before writing
        validated_records = []
        for student_id_str, mark_val in marks_dict.items():
            try:
                student_id = int(student_id_str)
            except ValueError:
                continue

            try:
                score = float(mark_val)
                if score < 0.0:
                    raise ValueError("Marks obtained cannot be negative.")
                if score > max_marks:
                    raise ValueError(f"Marks obtained ({score}) cannot exceed maximum marks ({max_marks}) for student ID {student_id}.")
            except (ValueError, TypeError):
                raise ValueError(f"Invalid marks value '{mark_val}' for student ID {student_id}. Must be a non-negative number.")

            remarks = remarks_dict.get(student_id_str, "")
            validated_records.append((student_id, score, remarks))

        # Perform the updates
        for student_id, score, remarks in validated_records:
            self.model.record_student_mark(
                assessment_id=assessment_id,
                student_id=student_id,
                marks_obtained=score,
                remarks=remarks,
                created_by=created_by
            )

        return {"success": True, "message": "Marks recorded successfully."}

    def get_marking_grid(self, assessment_id):
        assessment = self.get_assessment_by_id(assessment_id)
        students = self.batch_model.get_students_by_batch(assessment["batch_id"])

        existing_marks = self.model.get_marks_by_assessment(assessment_id)
        existing_map = {m["student_id"]: m for m in existing_marks}

        grid = []
        for s in students:
            m = existing_map.get(s["student_id"], {})
            grid.append({
                "student_id": s["student_id"],
                "student_name": s["full_name"],
                "marks_obtained": m.get("marks_obtained", ""),
                "remarks": m.get("remarks", "")
            })
        return grid

    def get_batch_performance_report(self, batch_id):
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")

        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            raise ValueError("Batch not found.")

        assessments = self.model.get_assessments_by_batch(batch_id)
        students = self.batch_model.get_students_by_batch(batch_id)

        # Build cross-tab performance report
        # We need cumulative scores per student
        student_performance = []
        for s in students:
            student_id = s["student_id"]
            marks = self.model.get_marks_by_student(student_id)
            # Filter marks only belonging to this batch
            batch_marks = [m for m in marks if m["batch_name"] == batch["batch_name"]]
            
            total_max = sum(m["max_marks"] for m in batch_marks)
            total_obtained = sum(m["marks_obtained"] for m in batch_marks)
            
            percentage = 0.0
            grade = "N/A"
            if total_max > 0:
                percentage = round((total_obtained / total_max * 100), 2)
                if percentage >= 85:
                    grade = "Excellent"
                elif percentage >= 70:
                    grade = "Good"
                elif percentage >= 50:
                    grade = "Pass"
                else:
                    grade = "Fail"

            student_performance.append({
                "student_id": student_id,
                "student_name": s["full_name"],
                "tests_attended": len(batch_marks),
                "total_max": total_max,
                "total_obtained": total_obtained,
                "percentage": percentage,
                "grade": grade
            })

        # Sort students by percentage descending to calculate percentiles
        student_performance.sort(key=lambda x: x["percentage"], reverse=True)
        total_students = len(student_performance)
        for rank, s in enumerate(student_performance):
            percentile = 100.0
            if total_students > 1:
                percentile = round(((total_students - (rank + 1)) / (total_students - 1) * 100), 1)
            s["percentile"] = percentile
            s["rank"] = rank + 1

        # Class stats
        all_percentages = [s["percentage"] for s in student_performance if s["tests_attended"] > 0]
        class_average = round(sum(all_percentages) / len(all_percentages), 2) if all_percentages else 0.0
        pass_count = sum(1 for s in student_performance if s["grade"] in ["Excellent", "Good", "Pass"])
        pass_rate = round((pass_count / total_students * 100), 2) if total_students > 0 else 0.0

        return {
            "batch_name": batch["batch_name"],
            "batch_code": batch["batch_code"],
            "total_assessments": len(assessments),
            "class_average": class_average,
            "pass_rate": pass_rate,
            "students": student_performance
        }
