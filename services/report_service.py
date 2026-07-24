import sqlite3
import datetime
from database.db import get_connection

class ReportService:
    def _get_filter_clause(self, course_id=None, batch_id=None, trainer_id=None, prefix="bs"):
        """
        Helper to construct SQL filters for queries joining batch_session.
        """
        clauses = []
        params = []
        
        if course_id:
            clauses.append("b.course_id = ?")
            params.append(course_id)
        if batch_id:
            clauses.append(f"{prefix}.batch_id = ?")
            params.append(batch_id)
        if trainer_id:
            # Check if trainer was the original or assigned trainer for the session
            clauses.append(f"({prefix}.trainer_id = ? OR {prefix}.original_trainer_id = ?)")
            params.extend([trainer_id, trainer_id])
            
        return " AND ".join(clauses) if clauses else "", params

    def get_filter_options(self):
        """
        Fetch all courses, batches, and trainers to populate the filter selectors.
        """
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # Fetch active/all courses
            cursor.execute("SELECT id, course_name FROM Course ORDER BY course_name")
            courses = [dict(row) for row in cursor.fetchall()]
            
            # Fetch active/all batches
            cursor.execute("SELECT batch_id, batch_code, batch_name FROM batch ORDER BY batch_code")
            batches = [dict(row) for row in cursor.fetchall()]
            
            # Fetch active/all trainers
            cursor.execute("SELECT trainer_id, full_name FROM trainer ORDER BY full_name")
            trainers = [dict(row) for row in cursor.fetchall()]
            
            return {
                "courses": courses,
                "batches": batches,
                "trainers": trainers
            }
        finally:
            conn.close()

    def get_monthly_summary(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Calculate metrics for the dashboard summary cards.
        """
        month_str = f"{year:04d}-{month:02d}"
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # Build filters
            filter_sql, filter_params = self._get_filter_clause(course_id, batch_id, trainer_id, "bs")
            
            # 1. Total active batches (distinct batches with scheduled/conducted/leave sessions in the month)
            active_batches_query = """
                SELECT COUNT(DISTINCT bs.batch_id) 
                FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.status IN ('Scheduled', 'Completed', 'Trainer Leave')
            """
            if filter_sql:
                active_batches_query += f" AND {filter_sql}"
            cursor.execute(active_batches_query, [f"{month_str}%"] + filter_params)
            total_active_batches = cursor.fetchone()[0] or 0
            
            # 2. Total batches completed in the month (end_date matches month and status is Completed)
            completed_batches_query = """
                SELECT COUNT(*) FROM batch b
                WHERE b.end_date LIKE ? AND b.status = 'Completed'
            """
            comp_params = [f"{month_str}%"]
            if course_id:
                completed_batches_query += " AND b.course_id = ?"
                comp_params.append(course_id)
            if batch_id:
                completed_batches_query += " AND b.batch_id = ?"
                comp_params.append(batch_id)
            if trainer_id:
                completed_batches_query += " AND b.trainer_id = ?"
                comp_params.append(trainer_id)
            cursor.execute(completed_batches_query, comp_params)
            total_batches_completed = cursor.fetchone()[0] or 0
            
            # 3. Total classes scheduled (status in Scheduled, Completed, Trainer Leave)
            scheduled_query = """
                SELECT COUNT(*) FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.status IN ('Scheduled', 'Completed', 'Trainer Leave')
            """
            if filter_sql:
                scheduled_query += f" AND {filter_sql}"
            cursor.execute(scheduled_query, [f"{month_str}%"] + filter_params)
            classes_scheduled = cursor.fetchone()[0] or 0
            
            # 4. Total classes conducted (status is Completed)
            conducted_query = """
                SELECT COUNT(*) FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.status = 'Completed'
            """
            if filter_sql:
                conducted_query += f" AND {filter_sql}"
            cursor.execute(conducted_query, [f"{month_str}%"] + filter_params)
            classes_conducted = cursor.fetchone()[0] or 0
            
            # 5. Total classes cancelled (status is Cancelled)
            cancelled_query = """
                SELECT COUNT(*) FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.status = 'Cancelled'
            """
            if filter_sql:
                cancelled_query += f" AND {filter_sql}"
            cursor.execute(cancelled_query, [f"{month_str}%"] + filter_params)
            classes_cancelled = cursor.fetchone()[0] or 0
            
            # 6. Total students enrolled (unique students in batches that have sessions in the month)
            enrolled_query = f"""
                SELECT COUNT(DISTINCT sr.student_id)
                FROM student_register sr
                JOIN batch b ON sr.batch_id = b.batch_id
                WHERE sr.status IN ('assigned', 'completed')
                AND sr.batch_id IN (
                    SELECT DISTINCT bs.batch_id FROM batch_session bs
                    JOIN batch b2 ON bs.batch_id = b2.batch_id
                    WHERE bs.session_date LIKE ? AND bs.status IN ('Scheduled', 'Completed', 'Trainer Leave')
                    {" AND " + filter_sql.replace("b.", "b2.") if filter_sql else ""}
                )
            """
            # Adjust parameters for subquery
            sub_params = [f"{month_str}%"] + filter_params
            cursor.execute(enrolled_query, sub_params)
            total_students_enrolled = cursor.fetchone()[0] or 0
            
            # 7. New student enrollments (student registrations in this month)
            new_enrollments_query = """
                SELECT COUNT(*) FROM student_register sr
                JOIN batch b ON sr.batch_id = b.batch_id
                WHERE sr.enrollment_date LIKE ?
            """
            new_params = [f"{month_str}%"]
            if course_id:
                new_enrollments_query += " AND b.course_id = ?"
                new_params.append(course_id)
            if batch_id:
                new_enrollments_query += " AND sr.batch_id = ?"
                new_params.append(batch_id)
            if trainer_id:
                new_enrollments_query += " AND b.trainer_id = ?"
                new_params.append(trainer_id)
            cursor.execute(new_enrollments_query, new_params)
            new_student_enrollments = cursor.fetchone()[0] or 0
            
            # 8. Total trainers assigned (distinct trainers assigned to sessions conducted/scheduled)
            trainers_query = """
                SELECT COUNT(DISTINCT bs.trainer_id) FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.trainer_id IS NOT NULL AND bs.status IN ('Scheduled', 'Completed', 'Trainer Leave')
            """
            if filter_sql:
                trainers_query += f" AND {filter_sql}"
            cursor.execute(trainers_query, [f"{month_str}%"] + filter_params)
            total_trainers_assigned = cursor.fetchone()[0] or 0
            
            # 9. Trainer leave days (sessions in the month with status 'Trainer Leave')
            leave_days_query = """
                SELECT COUNT(*) FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.status = 'Trainer Leave'
            """
            if filter_sql:
                leave_days_query += f" AND {filter_sql}"
            cursor.execute(leave_days_query, [f"{month_str}%"] + filter_params)
            trainer_leave_days = cursor.fetchone()[0] or 0
            
            # 10. Substitute trainer sessions (Completed sessions where is_substitute = 1)
            substitute_query = """
                SELECT COUNT(*) FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.is_substitute = 1 AND bs.status = 'Completed'
            """
            if filter_sql:
                substitute_query += f" AND {filter_sql}"
            cursor.execute(substitute_query, [f"{month_str}%"] + filter_params)
            substitute_trainer_sessions = cursor.fetchone()[0] or 0
            
            # 11. Student Attendance Percentage
            attendance_query = """
                SELECT 
                    SUM(CASE WHEN sa.status IN ('Present', 'Late') THEN 1 ELSE 0 END) as presents,
                    COUNT(sa.attendance_id) as total
                FROM student_attendance sa
                JOIN batch b ON sa.batch_id = b.batch_id
                WHERE sa.date LIKE ?
            """
            att_params = [f"{month_str}%"]
            if course_id:
                attendance_query += " AND b.course_id = ?"
                att_params.append(course_id)
            if batch_id:
                attendance_query += " AND sa.batch_id = ?"
                att_params.append(batch_id)
            if trainer_id:
                attendance_query += " AND b.trainer_id = ?"
                att_params.append(trainer_id)
            cursor.execute(attendance_query, att_params)
            att_row = cursor.fetchone()
            presents = att_row[0] or 0
            total_records = att_row[1] or 0
            student_attendance_pct = (presents / total_records * 100.0) if total_records > 0 else 100.0
            
            # 12. Trainer Attendance Percentage
            # conducted / (conducted + trainer leave days) * 100
            trainer_attendance_pct = 100.0
            if (classes_conducted + trainer_leave_days) > 0:
                trainer_attendance_pct = (classes_conducted / (classes_conducted + trainer_leave_days)) * 100.0
                
            return {
                "total_active_batches": total_active_batches,
                "total_batches_completed": total_batches_completed,
                "classes_scheduled": classes_scheduled,
                "classes_conducted": classes_conducted,
                "classes_cancelled": classes_cancelled,
                "total_students_enrolled": total_students_enrolled,
                "new_student_enrollments": new_student_enrollments,
                "total_trainers_assigned": total_trainers_assigned,
                "trainer_leave_days": trainer_leave_days,
                "substitute_trainer_sessions": substitute_trainer_sessions,
                "student_attendance_pct": student_attendance_pct,
                "trainer_attendance_pct": trainer_attendance_pct
            }
        finally:
            conn.close()

    def get_batch_summary(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Calculate metrics for each batch active in the selected month.
        """
        month_str = f"{year:04d}-{month:02d}"
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # Find distinct batch IDs active in the month
            filter_sql, filter_params = self._get_filter_clause(course_id, batch_id, trainer_id, "bs")
            query = """
                SELECT DISTINCT bs.batch_id
                FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.status IN ('Scheduled', 'Completed', 'Trainer Leave')
            """
            if filter_sql:
                query += f" AND {filter_sql}"
                
            cursor.execute(query, [f"{month_str}%"] + filter_params)
            active_ids = [r[0] for r in cursor.fetchall()]
            
            batches_summary = []
            
            for b_id in active_ids:
                # Fetch batch profile details
                cursor.execute("""
                    SELECT b.batch_id, b.batch_code, b.batch_name, b.start_date, b.end_date, b.status,
                           c.course_name, t.full_name as trainer_name
                    FROM batch b
                    JOIN Course c ON b.course_id = c.id
                    LEFT JOIN trainer t ON b.trainer_id = t.trainer_id
                    WHERE b.batch_id = ?
                """, (b_id,))
                b_details = dict(cursor.fetchone())
                
                # Enrolled students count
                cursor.execute("""
                    SELECT COUNT(*) FROM student_register 
                    WHERE batch_id = ? AND status IN ('assigned', 'completed')
                """, (b_id,))
                student_count = cursor.fetchone()[0] or 0
                b_details["enrolled_students"] = student_count
                
                # Sessions stats in the month
                cursor.execute("""
                    SELECT 
                        COUNT(CASE WHEN status IN ('Scheduled', 'Completed', 'Trainer Leave') THEN 1 END) as scheduled,
                        COUNT(CASE WHEN status = 'Completed' THEN 1 END) as completed,
                        COUNT(CASE WHEN status = 'Cancelled' THEN 1 END) as cancelled
                    FROM batch_session
                    WHERE batch_id = ? AND session_date LIKE ?
                """, (b_id, f"{month_str}%"))
                sess_stats = cursor.fetchone()
                b_details["scheduled_classes"] = sess_stats[0] or 0
                b_details["completed_classes"] = sess_stats[1] or 0
                b_details["cancelled_classes"] = sess_stats[2] or 0
                
                # Student attendance in the month
                cursor.execute("""
                    SELECT 
                        SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) as presents,
                        COUNT(*) as total
                    FROM student_attendance
                    WHERE batch_id = ? AND date LIKE ?
                """, (b_id, f"{month_str}%"))
                att_stats = cursor.fetchone()
                presents = att_stats[0] or 0
                total_att = att_stats[1] or 0
                b_details["attendance_pct"] = (presents / total_att * 100.0) if total_att > 0 else 100.0
                
                # Overall Batch Completion Percentage (total completed sessions / total sessions)
                cursor.execute("""
                    SELECT 
                        COUNT(CASE WHEN status = 'Completed' THEN 1 END) as completed,
                        COUNT(*) as total
                    FROM batch_session
                    WHERE batch_id = ?
                """, (b_id,))
                total_comp_stats = cursor.fetchone()
                completed_total = total_comp_stats[0] or 0
                sessions_total = total_comp_stats[1] or 0
                b_details["completion_pct"] = (completed_total / sessions_total * 100.0) if sessions_total > 0 else 0.0
                
                batches_summary.append(b_details)
                
            return batches_summary
        finally:
            conn.close()

    def get_trainer_summary(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Calculate metrics for each trainer handles classes in the selected month.
        """
        month_str = f"{year:04d}-{month:02d}"
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # Find distinct trainer IDs who had sessions scheduled in this month
            filter_sql, filter_params = self._get_filter_clause(course_id, batch_id, trainer_id, "bs")
            query = """
                SELECT DISTINCT bs.trainer_id
                FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                WHERE bs.session_date LIKE ? AND bs.trainer_id IS NOT NULL AND bs.status IN ('Scheduled', 'Completed', 'Trainer Leave')
            """
            if filter_sql:
                query += f" AND {filter_sql}"
                
            cursor.execute(query, [f"{month_str}%"] + filter_params)
            active_trainer_ids = [r[0] for r in cursor.fetchall()]
            
            trainers_summary = []
            
            for t_id in active_trainer_ids:
                # Trainer info
                cursor.execute("SELECT trainer_id, full_name, status FROM trainer WHERE trainer_id = ?", (t_id,))
                t_info = dict(cursor.fetchone())
                
                # Active batches count in the month
                cursor.execute("""
                    SELECT COUNT(DISTINCT bs.batch_id)
                    FROM batch_session bs
                    JOIN batch b ON bs.batch_id = b.batch_id
                    WHERE bs.trainer_id = ? AND bs.session_date LIKE ? AND bs.status IN ('Scheduled', 'Completed', 'Trainer Leave')
                """, (t_id, f"{month_str}%"))
                active_batches = cursor.fetchone()[0] or 0
                t_info["active_batches"] = active_batches
                
                # Courses handled in this month
                cursor.execute("""
                    SELECT DISTINCT c.course_name
                    FROM batch_session bs
                    JOIN batch b ON bs.batch_id = b.batch_id
                    JOIN Course c ON b.course_id = c.id
                    WHERE bs.trainer_id = ? AND bs.session_date LIKE ?
                """, (t_id, f"{month_str}%"))
                courses = [r[0] for r in cursor.fetchall()]
                t_info["courses_handled"] = ", ".join(courses) if courses else "N/A"
                
                # Classes conducted (Completed)
                cursor.execute("""
                    SELECT COUNT(*) FROM batch_session
                    WHERE trainer_id = ? AND session_date LIKE ? AND status = 'Completed'
                """, (t_id, f"{month_str}%"))
                classes_conducted = cursor.fetchone()[0] or 0
                t_info["classes_conducted"] = classes_conducted
                
                # Leave days (Trainer Leave where original_trainer_id matches)
                cursor.execute("""
                    SELECT COUNT(*) FROM batch_session
                    WHERE original_trainer_id = ? AND session_date LIKE ? AND status = 'Trainer Leave'
                """, (t_id, f"{month_str}%"))
                leave_days = cursor.fetchone()[0] or 0
                t_info["leave_days"] = leave_days
                
                # Substitute classes handled (is_substitute = 1 and status = Completed)
                cursor.execute("""
                    SELECT COUNT(*) FROM batch_session
                    WHERE trainer_id = ? AND session_date LIKE ? AND status = 'Completed' AND is_substitute = 1
                """, (t_id, f"{month_str}%"))
                sub_handled = cursor.fetchone()[0] or 0
                t_info["substitute_classes_handled"] = sub_handled
                
                # Total teaching hours & utilization calculation
                # We fetch all completed sessions for this trainer in the month to compute hours based on slot
                cursor.execute("""
                    SELECT slot_type FROM batch_session
                    WHERE trainer_id = ? AND session_date LIKE ? AND status = 'Completed'
                """, (t_id, f"{month_str}%"))
                slots = cursor.fetchall()
                
                teaching_hours = 0.0
                for s in slots:
                    slot = s[0]
                    if "Weekend" in slot:
                        teaching_hours += 6.0
                    else:
                        teaching_hours += 2.0
                        
                t_info["teaching_hours"] = teaching_hours
                
                # Utilization percentage: (teaching hours / 80 hours) * 100
                target_hours = 80.0
                t_info["utilization_pct"] = (teaching_hours / target_hours * 100.0)
                
                trainers_summary.append(t_info)
                
            return trainers_summary
        finally:
            conn.close()

    def get_student_summary(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Calculate metrics for student enrollment, completion, and attendance.
        """
        month_str = f"{year:04d}-{month:02d}"
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # Fetch summary stats
            summary_stats = self.get_monthly_summary(year, month, course_id, batch_id, trainer_id)
            
            # Find students with attendance below threshold (75%)
            # We query student registers active in the selected month
            filter_sql, filter_params = self._get_filter_clause(course_id, batch_id, trainer_id, "bs")
            query = """
                SELECT DISTINCT sr.student_id, s.full_name, s.email, b.batch_name
                FROM student_register sr
                JOIN student s ON sr.student_id = s.student_id
                JOIN batch b ON sr.batch_id = b.batch_id
                JOIN batch_session bs ON b.batch_id = bs.batch_id
                WHERE bs.session_date LIKE ? AND bs.status IN ('Scheduled', 'Completed', 'Trainer Leave')
            """
            if filter_sql:
                query += f" AND {filter_sql}"
            cursor.execute(query, [f"{month_str}%"] + filter_params)
            students = [dict(row) for row in cursor.fetchall()]
            
            sub_threshold_students = []
            for student in students:
                s_id = student["student_id"]
                # Get attendance for this student in this month
                cursor.execute("""
                    SELECT 
                        SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) as presents,
                        COUNT(*) as total
                    FROM student_attendance
                    WHERE student_id = ? AND date LIKE ?
                """, (s_id, f"{month_str}%"))
                att_stats = cursor.fetchone()
                presents = att_stats[0] or 0
                total_att = att_stats[1] or 0
                
                if total_att > 0:
                    pct = (presents / total_att * 100.0)
                    if pct < 75.0:
                        student["attendance_pct"] = pct
                        student["total_classes"] = total_att
                        student["presents"] = presents
                        sub_threshold_students.append(student)
            
            # Students who completed their batches during the month
            # Batches with end_date in month and status Completed
            cursor.execute("""
                SELECT s.student_id, s.full_name, s.email, b.batch_name, b.end_date
                FROM student_register sr
                JOIN student s ON sr.student_id = s.student_id
                JOIN batch b ON sr.batch_id = b.batch_id
                WHERE b.end_date LIKE ? AND b.status = 'Completed'
            """, (f"{month_str}%",))
            completions = [dict(row) for row in cursor.fetchall()]
            
            return {
                "total_active_students": summary_stats["total_students_enrolled"],
                "new_enrollments": summary_stats["new_student_enrollments"],
                "overall_attendance_pct": summary_stats["student_attendance_pct"],
                "sub_threshold_students": sub_threshold_students,
                "completions": completions
            }
        finally:
            conn.close()

    def get_attendance_summary(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Attendance summary stats and batch-wise attendance breakdown.
        """
        summary_stats = self.get_monthly_summary(year, month, course_id, batch_id, trainer_id)
        batch_summary = self.get_batch_summary(year, month, course_id, batch_id, trainer_id)
        
        # Format batch-wise breakdown
        breakdown = []
        for b in batch_summary:
            breakdown.append({
                "batch_code": b["batch_code"],
                "batch_name": b["batch_name"],
                "course_name": b["course_name"],
                "attendance_pct": b["attendance_pct"],
                "scheduled_classes": b["scheduled_classes"]
            })
            
        return {
            "classes_conducted": summary_stats["classes_conducted"],
            "total_attendance_records": summary_stats["classes_conducted"] * summary_stats["total_students_enrolled"], # theoretical max or sum of actuals
            "student_attendance_pct": summary_stats["student_attendance_pct"],
            "trainer_attendance_pct": summary_stats["trainer_attendance_pct"],
            "batch_breakdown": breakdown
        }

    def get_assessment_summary(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Aggregate assessment metrics (conducted, pass percentages, high/low/average).
        """
        month_str = f"{year:04d}-{month:02d}"
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # Fetch assessments conducted in the month
            query_assess = """
                SELECT a.assessment_id, a.title, a.max_marks, a.assessment_date, b.batch_name, b.batch_code, c.course_name
                FROM assessment a
                JOIN batch b ON a.batch_id = b.batch_id
                JOIN Course c ON b.course_id = c.id
                WHERE a.assessment_date LIKE ?
            """
            params_assess = [f"{month_str}%"]
            if course_id:
                query_assess += " AND b.course_id = ?"
                params_assess.append(course_id)
            if batch_id:
                query_assess += " AND a.batch_id = ?"
                params_assess.append(batch_id)
            if trainer_id:
                query_assess += " AND b.trainer_id = ?"
                params_assess.append(trainer_id)
                
            cursor.execute(query_assess, params_assess)
            assessments = [dict(row) for row in cursor.fetchall()]
            
            total_assessments = len(assessments)
            
            if total_assessments == 0:
                return {
                    "total_assessments": 0,
                    "avg_score": 0.0,
                    "highest_score": 0.0,
                    "lowest_score": 0.0,
                    "pass_pct": 100.0,
                    "batch_performance": []
                }
                
            # Collect marks for these assessment IDs
            assess_ids = [a["assessment_id"] for a in assessments]
            placeholders = ",".join("?" for _ in assess_ids)
            
            cursor.execute(f"""
                SELECT marks_obtained FROM student_mark
                WHERE assessment_id IN ({placeholders})
            """, assess_ids)
            all_marks = [r[0] for r in cursor.fetchall()]
            
            if not all_marks:
                return {
                    "total_assessments": total_assessments,
                    "avg_score": 0.0,
                    "highest_score": 0.0,
                    "lowest_score": 0.0,
                    "pass_pct": 100.0,
                    "batch_performance": []
                }
                
            avg_score = sum(all_marks) / len(all_marks)
            highest_score = max(all_marks)
            lowest_score = min(all_marks)
            
            # Pass marks default to 50
            pass_count = sum(1 for m in all_marks if m >= 50.0)
            pass_pct = (pass_count / len(all_marks) * 100.0)
            
            # Batch-wise performance breakdown
            batch_performance = []
            # Group assessments by batch_id
            cursor.execute(f"""
                SELECT 
                    a.batch_id, b.batch_code, b.batch_name, c.course_name,
                    AVG(sm.marks_obtained) as avg_marks,
                    MAX(sm.marks_obtained) as max_marks,
                    MIN(sm.marks_obtained) as min_marks,
                    SUM(CASE WHEN sm.marks_obtained >= 50.0 THEN 1 ELSE 0 END) as passed,
                    COUNT(sm.mark_id) as total
                FROM student_mark sm
                JOIN assessment a ON sm.assessment_id = a.assessment_id
                JOIN batch b ON a.batch_id = b.batch_id
                JOIN Course c ON b.course_id = c.id
                WHERE a.assessment_id IN ({placeholders})
                GROUP BY a.batch_id
            """, assess_ids)
            
            for row in cursor.fetchall():
                row_dict = dict(row)
                row_dict["pass_pct"] = (row_dict["passed"] / row_dict["total"] * 100.0) if row_dict["total"] > 0 else 100.0
                batch_performance.append(row_dict)
                
            return {
                "total_assessments": total_assessments,
                "avg_score": avg_score,
                "highest_score": highest_score,
                "lowest_score": lowest_score,
                "pass_pct": pass_pct,
                "batch_performance": batch_performance
            }
        finally:
            conn.close()

    def get_batch_schedule_changes(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Track and display session cancellations, trainer substitutions, and batch extensions.
        """
        month_str = f"{year:04d}-{month:02d}"
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            filter_sql, filter_params = self._get_filter_clause(course_id, batch_id, trainer_id, "bs")
            
            # 1. Cancelled sessions
            cancelled_query = f"""
                SELECT bs.session_date, bs.slot_type, bs.cancellation_reason, b.batch_code, b.batch_name, c.course_name
                FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                JOIN Course c ON b.course_id = c.id
                WHERE bs.session_date LIKE ? AND bs.status = 'Cancelled'
                {" AND " + filter_sql if filter_sql else ""}
            """
            cursor.execute(cancelled_query, [f"{month_str}%"] + filter_params)
            cancelled_sessions = [dict(row) for row in cursor.fetchall()]
            
            # 2. Trainer substitutions
            sub_query = f"""
                SELECT bs.session_date, bs.slot_type, b.batch_code, b.batch_name, 
                       t1.full_name as original_trainer, t2.full_name as substitute_trainer
                FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                LEFT JOIN trainer t1 ON bs.original_trainer_id = t1.trainer_id
                LEFT JOIN trainer t2 ON bs.trainer_id = t2.trainer_id
                WHERE bs.session_date LIKE ? AND bs.is_substitute = 1 AND bs.status = 'Completed'
                {" AND " + filter_sql if filter_sql else ""}
            """
            cursor.execute(sub_query, [f"{month_str}%"] + filter_params)
            substitutions = [dict(row) for row in cursor.fetchall()]
            
            # 3. Batch extensions caused by cancelled sessions or trainer leaves
            extensions_query = f"""
                SELECT DISTINCT b.batch_id, b.batch_code, b.batch_name, b.start_date, b.end_date, 
                                c.course_name, COUNT(bs.session_id) as extension_days
                FROM batch_session bs
                JOIN batch b ON bs.batch_id = b.batch_id
                JOIN Course c ON b.course_id = c.id
                WHERE bs.session_date LIKE ? AND bs.is_extended = 1
                {" AND " + filter_sql if filter_sql else ""}
                GROUP BY b.batch_id
            """
            cursor.execute(extensions_query, [f"{month_str}%"] + filter_params)
            extensions = [dict(row) for row in cursor.fetchall()]
            
            return {
                "cancelled_sessions": cancelled_sessions,
                "substitutions": substitutions,
                "extensions": extensions
            }
        finally:
            conn.close()
            
    def get_monthly_attendance_trend(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Get daily attendance percentages in the month for trend visualization.
        """
        month_str = f"{year:04d}-{month:02d}"
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            query = """
                SELECT 
                    sa.date,
                    SUM(CASE WHEN sa.status IN ('Present', 'Late') THEN 1 ELSE 0 END) as presents,
                    COUNT(*) as total
                FROM student_attendance sa
                JOIN batch b ON sa.batch_id = b.batch_id
                WHERE sa.date LIKE ?
            """
            params = [f"{month_str}%"]
            if course_id:
                query += " AND b.course_id = ?"
                params.append(course_id)
            if batch_id:
                query += " AND sa.batch_id = ?"
                params.append(batch_id)
            if trainer_id:
                query += " AND b.trainer_id = ?"
                params.append(trainer_id)
                
            query += " GROUP BY sa.date ORDER BY sa.date"
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            labels = []
            data = []
            for r in rows:
                # Format date as e.g. "Jul 15"
                dt = datetime.date.fromisoformat(r[0])
                labels.append(dt.strftime("%b %d"))
                pct = (r[1] / r[2] * 100.0) if r[2] > 0 else 100.0
                data.append(round(pct, 1))
                
            return {"labels": labels, "data": data}
        finally:
            conn.close()

    def get_student_enrollment_trend(self, year, month, course_id=None, batch_id=None, trainer_id=None):
        """
        Get enrollment counts over time for trend visualization.
        """
        month_str = f"{year:04d}-{month:02d}"
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            query = """
                SELECT 
                    sr.enrollment_date,
                    COUNT(*) as count
                FROM student_register sr
                JOIN batch b ON sr.batch_id = b.batch_id
                WHERE sr.enrollment_date LIKE ?
            """
            params = [f"{month_str}%"]
            if course_id:
                query += " AND b.course_id = ?"
                params.append(course_id)
            if batch_id:
                query += " AND sr.batch_id = ?"
                params.append(batch_id)
            if trainer_id:
                query += " AND b.trainer_id = ?"
                params.append(trainer_id)
                
            query += " GROUP BY sr.enrollment_date ORDER BY sr.enrollment_date"
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            labels = []
            data = []
            
            # Fill in all days of the month to make a nice chart
            days_in_month = 31 # default
            try:
                # Determine how many days in the month
                if month in (4, 6, 9, 11):
                    days_in_month = 30
                elif month == 2:
                    is_leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
                    days_in_month = 29 if is_leap else 28
            except:
                pass
                
            daily_counts = {r[0]: r[1] for r in rows}
            
            # Let's group by week or show daily if there are active days.
            # Showing actual active dates is cleaner
            for r in rows:
                dt = datetime.date.fromisoformat(r[0])
                labels.append(dt.strftime("%b %d"))
                data.append(r[1])
                
            return {"labels": labels, "data": data}
        finally:
            conn.close()
