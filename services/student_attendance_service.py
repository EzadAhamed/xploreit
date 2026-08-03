import datetime
import threading
from models.student_attendance import StudentAttendanceModel
from models.batch import BatchModel

class StudentAttendanceService:
    def __init__(self):
        self.model = StudentAttendanceModel()
        self.batch_model = BatchModel()

    def mark_attendance(self, batch_id, date_str, attendance_records, created_by="Admin"):
        """
        Record attendance for students in a batch on a given date.
        attendance_records: dict of student_id -> {'status': status, 'remarks': remarks}
        """
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")

        # Validate date
        if not date_str:
            raise ValueError("Date is required.")
        try:
            date_obj = datetime.date.fromisoformat(date_str)
            if date_obj > datetime.date.today():
                raise ValueError("Attendance date cannot be in the future.")
        except ValueError:
            raise ValueError("Invalid date format. Expected YYYY-MM-DD.")

        # Fetch batch to ensure it exists
        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            raise ValueError("Batch not found.")

        # Fetch active students in the batch
        students = self.batch_model.get_students_by_batch(batch_id)
        student_ids = {s['student_id'] for s in students}

        # Mark attendance
        records_to_insert = []
        for student_id_str, record in attendance_records.items():
            try:
                student_id = int(student_id_str)
            except ValueError:
                continue

            if student_id not in student_ids:
                raise ValueError(f"Student ID {student_id} is not registered in this batch.")

            status = record.get('status')
            if status not in ['Present', 'Absent', 'Late', 'Excused']:
                raise ValueError(f"Invalid status '{status}' for student ID {student_id}.")

            remarks = record.get('remarks', '')

            records_to_insert.append((
                student_id,
                batch_id,
                date_str,
                status,
                remarks,
                created_by,
                created_by
            ))

        self.model.record_attendance_bulk(records_to_insert)

        # Check for consecutive absences (> 3 days) in a background thread
        def check_absences_and_alert(batch_id, batch_name):
            consecutive_absent = self.model.get_consecutive_absences(batch_id, threshold=4) # >3 means 4 or more
            for student in consecutive_absent:
                # Simulate automatic email trigger
                print(f"[ALERT] Student {student['student_name']} ({student['email']}) has been absent for 4 or more consecutive days in batch {batch_name}.")
                
        threading.Thread(target=check_absences_and_alert, args=(batch_id, batch['batch_name']), daemon=True).start()

        return {"success": True, "message": "Attendance marked successfully."}

    def get_marking_sheet(self, batch_id, date_str):
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")

        if not date_str:
            date_str = datetime.date.today().isoformat()

        # Check batch
        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            raise ValueError("Batch not found.")

        # Get all students registered in this batch
        students = self.batch_model.get_students_by_batch(batch_id)
        if not students:
            return []

        # Get existing attendance records for this date
        existing_records = self.model.get_attendance_by_batch_and_date(batch_id, date_str)
        existing_map = {r['student_id']: r for r in existing_records}

        # Merge student list with existing attendance status
        marking_sheet = []
        for s in students:
            record = existing_map.get(s['student_id'], {})
            marking_sheet.append({
                "student_id": s['student_id'],
                "student_name": s['full_name'],
                "status": record.get('status', 'Present'), # Default to Present
                "remarks": record.get('remarks', '')
            })

        return marking_sheet

    def get_batch_report(self, batch_id):
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid batch ID.")

        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            raise ValueError("Batch not found.")

        stats = self.model.get_attendance_stats_by_batch(batch_id)
        total_sessions = stats["total_sessions"]

        flagged_students = self.model.get_consecutive_absences(batch_id, threshold=4)
        flagged_ids = {s['student_id'] for s in flagged_students}

        student_reports = []
        for s in stats["students"]:
            present = s["present_count"]
            absent = s["absent_count"]
            late = s["late_count"]
            excused = s["excused_count"]
            total_student_sessions = present + absent + late + excused

            attendance_rate = 100.0
            if total_student_sessions > 0:
                # Late and Excused might count as present or not, typically Present/Late count as attended
                attended = present + late
                attendance_rate = round((attended / total_student_sessions * 100), 2)

            student_reports.append({
                "student_id": s["student_id"],
                "student_name": s["student_name"],
                "present_count": present,
                "absent_count": absent,
                "late_count": late,
                "excused_count": excused,
                "total_sessions": total_student_sessions,
                "attendance_rate": attendance_rate,
                "warning": attendance_rate < 75.0 or s["student_id"] in flagged_ids,
                "consecutive_absent_flag": s["student_id"] in flagged_ids
            })

        return {
            "batch_name": batch["batch_name"],
            "batch_code": batch["batch_code"],
            "total_sessions": total_sessions,
            "students": student_reports
        }

    def get_dashboard_statistics(self):
        # Returns simple global warnings summary
        batches = self.batch_model.get_all_batches()
        all_warnings = []
        for b in batches:
            if b['status'] in ['Upcoming', 'Completed', 'Cancelled']:
                continue
            flagged = self.model.get_consecutive_absences(b['batch_id'], threshold=4)
            for f in flagged:
                all_warnings.append({
                    "student_name": f["student_name"],
                    "email": f["email"],
                    "phone": f["phone"],
                    "batch_name": b["batch_name"],
                    "batch_code": b["batch_code"],
                    "batch_id": b["batch_id"]
                })
        return {
            "active_warnings": all_warnings,
            "total_warnings": len(all_warnings)
        }
