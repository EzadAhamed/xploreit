import datetime
import math
import re
from models.batch import BatchModel
from models.course import CourseModel
from models.trainer import get_trainer_by_id, get_all_calendar_events


class BatchService:

    def __init__(self):
        self.batch_model = BatchModel()
        self.course_model = CourseModel()

    def generate_batch_code(self):
        """
        Generates a unique default batch code in format BATCH-YYYY-XXX.
        """
        year = datetime.datetime.now().year
        batches = self.batch_model.get_all_batches()
        count = len(batches) + 1
        code = f"BATCH-{year}-{count:03d}"
        
        # Ensure uniqueness
        while self.batch_model.batch_code_exists(code):
            count += 1
            code = f"BATCH-{year}-{count:03d}"
            
        return code

    def _check_trainer_skill_alignment(self, trainer_skills, course_name, technology_stack=None):
        """
        Checks if trainer skills match the course name or technology stack.
        """
        if not trainer_skills or not course_name:
            return True

        skills_list = [s.strip().lower() for s in trainer_skills.split(',')]
        cn_lower = course_name.strip().lower()
        if any(skill in cn_lower for skill in skills_list):
            return True

        if not technology_stack:
            course = self.course_model.get_course_by_name(course_name)
            if course:
                technology_stack = course.get("technology_stack")

        if technology_stack:
            ts_lower = technology_stack.strip().lower()
            if any(skill in ts_lower for skill in skills_list):
                return True

        return False

    def calculate_end_date(self, course_id, start_date_str, slot_type):
        """
        Calculates estimated end date and project submission date based on Course duration,
        Slot Type, skipping weekends and calendar_event public holidays.
        """
        if not course_id or not start_date_str or not slot_type:
            return None

        try:
            start_date = datetime.datetime.strptime(start_date_str, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Invalid start date format. Expected YYYY-MM-DD.")

        course = self.course_model.get_course_by_id(course_id)
        if not course:
            raise ValueError("Course not found.")

        duration_days = course.get("duration_days", 40)

        # Retrieve public holidays
        holidays = set()
        try:
            events = get_all_calendar_events()
            for ev in events:
                if dict(ev).get("event_type") == "Public Holiday":
                    holidays.add(dict(ev).get("date"))
        except Exception:
            holidays = set()

        # Determine active days
        if "Weekend" in slot_type:
            is_weekend_slot = True
        else:
            is_weekend_slot = False

        total_sessions = duration_days + 5
        current_date = start_date
        sessions_counted = 0

        max_days = 365 * 2
        days_iterated = 0

        while sessions_counted < total_sessions and days_iterated < max_days:
            weekday = current_date.weekday()  # 0: Mon ... 5: Sat, 6: Sun
            date_str = current_date.strftime("%Y-%m-%d")
            is_holiday = date_str in holidays

            if is_weekend_slot:
                if weekday in (5, 6) and not is_holiday:
                    sessions_counted += 1
            else:
                if weekday < 5 and not is_holiday:
                    sessions_counted += 1

            if sessions_counted < total_sessions:
                current_date += datetime.timedelta(days=1)

            days_iterated += 1

        end_date_str = current_date.strftime("%Y-%m-%d")

        # Project submission buffer: 5 working days after end_date
        proj_date = current_date + datetime.timedelta(days=1)
        working_days = 0
        p_days_iterated = 0

        while working_days < 5 and p_days_iterated < max_days:
            p_weekday = proj_date.weekday()
            p_date_str = proj_date.strftime("%Y-%m-%d")
            p_is_holiday = p_date_str in holidays

            if p_weekday < 5 and not p_is_holiday:
                working_days += 1

            if working_days < 5:
                proj_date += datetime.timedelta(days=1)

            p_days_iterated += 1

        project_date_str = proj_date.strftime("%Y-%m-%d")

        return {
            "end_date": end_date_str,
            "project_date": project_date_str
        }

    def suggest_start_date(self, course_id):
        """
        Suggests the next available Monday for a batch start date.
        If a previous batch exists, starts from latest_end_date + 1 day.
        Otherwise starts from today.
        """
        try:
            course_id = int(course_id)
        except (ValueError, TypeError):
            raise ValueError("Valid Course must be selected.")
            
        batches = self.batch_model.get_all_batches(course_id=course_id)
        valid_batches = [b for b in batches if b.get("end_date")]
        
        if valid_batches:
            latest_batch = max(valid_batches, key=lambda b: b["end_date"])
            latest_end_date_str = latest_batch["end_date"]
            try:
                latest_end_date = datetime.datetime.strptime(latest_end_date_str, "%Y-%m-%d").date()
                search_start = latest_end_date + datetime.timedelta(days=1)
            except ValueError:
                search_start = datetime.date.today()
        else:
            search_start = datetime.date.today()
            
        # Find next Monday (inclusive of search_start)
        days_ahead = (0 - search_start.weekday()) % 7
        suggested_date = search_start + datetime.timedelta(days=days_ahead)
        return suggested_date.strftime("%Y-%m-%d")

    def get_trainers_for_course(self, course_id, slot_type=None, start_date=None, end_date=None, exclude_batch_id=None):
        course = self.course_model.get_course_by_id(course_id)
        if not course:
            return []
        from services.trainer_service import get_all_trainers
        all_trainers = get_all_trainers()
        active_trainers = [t for t in all_trainers if t.get('status') == 'Active']
        
        matched_trainers = []
        for t in active_trainers:
            if self._check_trainer_skill_alignment(t.get('skills'), course.get('course_name')):
                trainer_data = dict(t)
                trainer_data['has_conflict'] = False
                trainer_data['conflict_batch_name'] = None
                
                if slot_type and start_date and end_date:
                    conflict = self.batch_model.check_trainer_schedule_conflict(
                        t['trainer_id'], slot_type, start_date, end_date, exclude_batch_id
                    )
                    if conflict:
                        trainer_data['has_conflict'] = True
                        trainer_data['conflict_batch_name'] = conflict['batch_name']
                
                matched_trainers.append(trainer_data)
        return matched_trainers

    def get_students_for_course(self, course_id, slot_type=None, start_date=None, end_date=None, exclude_batch_id=None):
        students = self.batch_model.get_students_by_course(course_id)
        
        valid_students = []
        for s in students:
            s['has_conflict'] = False
            s['conflict_batch_name'] = None
            s['conflict_slot'] = None
            
            if s.get("batch_id") and str(s.get("batch_id")) != str(exclude_batch_id):
                s['has_conflict'] = True
                s['conflict_batch_name'] = s.get('batch_name') or "Another Batch"
                s['conflict_slot'] = s.get('slot_type') or "Assigned"
            elif slot_type and start_date and end_date:
                conflict = self.batch_model.check_student_schedule_conflict(
                    s['student_id'], slot_type, start_date, end_date, exclude_batch_id
                )
                if conflict:
                    s['has_conflict'] = True
                    s['conflict_batch_name'] = conflict['batch_name']
                    s['conflict_slot'] = conflict['slot_type']
                    
            valid_students.append(s)
            
        return valid_students

    def create_batch(
        self,
        batch_code,
        batch_name,
        course_id,
        trainer_id,
        start_date,
        end_date,
        slot_type,
        start_time=None,
        end_time=None,
        mode="Offline",
        location=None,
        max_capacity=30,
        enrolled_count=0,
        status="Upcoming",
        description=None,
        created_by=None,
        student_ids=None
    ):
        """
        Validates input and creates a new batch.
        """
        if not batch_name or not batch_name.strip():
            raise ValueError("Batch Name is required.")

        if not batch_code or not batch_code.strip():
            batch_code = self.generate_batch_code()
        else:
            batch_code = batch_code.strip()

        if self.batch_model.batch_code_exists(batch_code):
            raise ValueError(f"Batch code '{batch_code}' already exists.")

        try:
            course_id = int(course_id)
        except (ValueError, TypeError):
            raise ValueError("Valid Course must be selected.")

        course = self.course_model.get_course_by_id(course_id)
        if not course:
            raise ValueError("Selected course does not exist.")

        if course.get("status") != "Active":
            raise ValueError("Selected course is not active.")

        # Optional Trainer Validation & Conflict Check
        clean_trainer_id = None
        trainer = None
        if trainer_id and str(trainer_id).strip():
            try:
                clean_trainer_id = int(trainer_id)
                t_row = get_trainer_by_id(clean_trainer_id)
                if not t_row:
                    raise ValueError("Selected trainer does not exist.")
                trainer = dict(t_row)
            except (ValueError, TypeError):
                raise ValueError("Invalid trainer ID.")

        if clean_trainer_id and trainer:
            if trainer.get("status") != "Active":
                raise ValueError(f"Assigned trainer '{trainer.get('full_name')}' is Inactive.")

            if not self._check_trainer_skill_alignment(trainer.get("skills"), course.get("course_name")):
                raise ValueError(
                    f"Trainer skills ({trainer.get('skills')}) do not align with course ({course.get('course_name')})."
                )

        # Validate Course trainer assignment
        if clean_trainer_id and trainer:
            # Enforce that the selected trainer is assigned/aligned to the selected course
            if not self._check_trainer_skill_alignment(trainer.get("skills"), course.get("course_name")):
                raise ValueError(f"Selected trainer is not assigned to the selected course.")

        if not start_date or not end_date:
            raise ValueError("Start date and End date are required.")

        try:
            s_date = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
            e_date = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Invalid date format. Expected YYYY-MM-DD.")

        if s_date.weekday() != 0:
            raise ValueError("Batch start date must be a Monday.")

        if s_date > e_date:
            raise ValueError("Start date cannot be after End date.")

        VALID_SLOTS = [
            'Weekday Morning (9:30 AM - 11:30 AM)',
            'Weekday Midday (11:45 AM - 1:45 PM)',
            'Weekday Afternoon (2:45 PM - 4:45 PM)',
            'Weekday Evening (5:00 PM - 7:00 PM)',
            'Weekend Full Day (10:00 AM - 4:00 PM)',
            'Custom'
        ]
        if slot_type not in VALID_SLOTS:
            raise ValueError("Invalid slot type.")

        if mode not in ('Online', 'Offline', 'Hybrid'):
            raise ValueError("Invalid delivery mode.")

        try:
            max_capacity = int(max_capacity)
            if max_capacity <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            raise ValueError("Max capacity must be a positive number.")

        # Process and Validate selected student_ids
        parsed_student_ids = []
        if student_ids:
            try:
                parsed_student_ids = list(set(int(sid) for sid in student_ids))
            except (ValueError, TypeError):
                raise ValueError("Invalid student selection list.")
            
            for s_id in parsed_student_ids:
                student = self.batch_model.get_student_by_id(s_id)
                if not student:
                    raise ValueError(f"Selected student with ID {s_id} does not exist.")
                if not self.batch_model.check_student_course_enrollment(s_id, course_id):
                    raise ValueError(f"Student '{student['full_name']}' is not enrolled in the selected course '{course['course_name']}'.")
                
                s_conflict = self.batch_model.check_student_schedule_conflict(s_id, slot_type, start_date, end_date)
                if s_conflict:
                    raise ValueError(f"Student '{student['full_name']}' is already enrolled in '{s_conflict['batch_name']}' during that time.")
            
            if len(parsed_student_ids) > max_capacity:
                raise ValueError(f"Number of selected students ({len(parsed_student_ids)}) exceeds the batch's max capacity ({max_capacity}).")

        enrolled_count = len(parsed_student_ids)

        # Determine status automatically according to dates
        today = datetime.date.today()
        if s_date > today:
            status = 'Upcoming'
        elif s_date <= today <= e_date:
            status = 'In Progress'
        else:
            status = 'Completed'

        # BR-03 & BR-08: In Progress status requires an assigned trainer
        if status == 'In Progress' and not clean_trainer_id:
            raise ValueError("Trainer assignment is mandatory before setting batch status to 'In Progress'.")

        # Check Trainer Schedule Conflict
        if clean_trainer_id:
            conflict = self.batch_model.check_trainer_schedule_conflict(
                clean_trainer_id, slot_type, start_date, end_date
            )
            if conflict:
                raise ValueError(
                    f"Trainer scheduling conflict: Assigned trainer is already booked for "
                    f"batch '{conflict['batch_name']}' ({conflict['batch_code']}) in slot '{slot_type}' "
                    f"between {conflict['start_date']} and {conflict['end_date']}."
                )

        new_id = self.batch_model.create_batch(
            batch_code=batch_code,
            batch_name=batch_name.strip(),
            course_id=course_id,
            trainer_id=clean_trainer_id,
            start_date=start_date,
            end_date=end_date,
            slot_type=slot_type,
            start_time=start_time,
            end_time=end_time,
            mode=mode,
            location=location.strip() if location else None,
            max_capacity=max_capacity,
            enrolled_count=enrolled_count,
            status=status,
            description=description.strip() if description else None,
            created_by=created_by
        )

        # Generate and save batch sessions
        try:
            start_date_obj = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Invalid start date format. Expected YYYY-MM-DD.")

        # Determine weekend flag
        if "Weekend" in slot_type:
            is_weekend_slot = True
        else:
            is_weekend_slot = False

        total_sessions = course.get("duration_days", 40) + 5
        
        # Fetch public holidays to skip
        holidays = set()
        try:
            events = get_all_calendar_events()
            for ev in events:
                if dict(ev).get("event_type") == "Public Holiday":
                    holidays.add(dict(ev).get("date"))
        except Exception:
            pass

        current_date = start_date_obj
        sessions_counted = 0
        max_days = 365 * 2
        days_iterated = 0

        while sessions_counted < total_sessions and days_iterated < max_days:
            weekday = current_date.weekday()
            date_str = current_date.strftime("%Y-%m-%d")
            is_holiday = date_str in holidays

            is_class_day = False
            if is_weekend_slot:
                if weekday in (5, 6) and not is_holiday:
                    is_class_day = True
            else:
                if weekday < 5 and not is_holiday:
                    is_class_day = True

            if is_class_day:
                today_str = datetime.date.today().isoformat()
                session_status = "Completed" if date_str < today_str else "Scheduled"
                self.batch_model.create_batch_session(
                    batch_id=new_id,
                    session_date=date_str,
                    slot_type=slot_type,
                    trainer_id=clean_trainer_id,
                    original_trainer_id=clean_trainer_id,
                    is_substitute=0,
                    status=session_status,
                    cancellation_reason=None,
                    is_extended=0,
                    created_by=created_by or "Admin"
                )
                sessions_counted += 1

            if sessions_counted < total_sessions:
                current_date += datetime.timedelta(days=1)
            days_iterated += 1

        # The end_date might need adjusting based on actual last session date
        calculated_end_date = current_date.strftime("%Y-%m-%d")
        if calculated_end_date != end_date:
            # Update database record with the correct end_date
            self.batch_model.update_batch(
                batch_id=new_id,
                batch_name=batch_name.strip(),
                course_id=course_id,
                trainer_id=clean_trainer_id,
                start_date=start_date,
                end_date=calculated_end_date,
                slot_type=slot_type,
                start_time=start_time,
                end_time=end_time,
                mode=mode,
                location=location.strip() if location else None,
                max_capacity=max_capacity,
                status=status,
                description=description.strip() if description else None,
                updated_by=created_by
            )

        if parsed_student_ids:
            self.batch_model.assign_students_to_batch(new_id, parsed_student_ids, course_id)

        return {
            "success": True,
            "message": "Batch created successfully.",
            "batch_id": new_id,
            "batch_code": batch_code
        }

    def get_all_batches(self, status=None, course_id=None, trainer_id=None, mode=None, search=None):
        """
        Fetches filtered batch lists.
        """
        return self.batch_model.get_all_batches(
            status=status,
            course_id=course_id,
            trainer_id=trainer_id,
            mode=mode,
            search=search
        )

    def get_batch_by_id(self, batch_id):
        """
        Retrieves a single batch by ID.
        """
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid Batch ID format.")

        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            raise ValueError(f"Batch with ID {batch_id} not found.")

        return batch

    def update_batch(
        self,
        batch_id,
        batch_name,
        course_id,
        trainer_id,
        start_date,
        end_date,
        slot_type,
        start_time=None,
        end_time=None,
        mode="Offline",
        location=None,
        max_capacity=30,
        status="Upcoming",
        description=None,
        updated_by=None,
        student_ids=None
    ):
        """
        Validates and updates batch details.
        """
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid Batch ID format.")

        existing = self.batch_model.get_batch_by_id(batch_id)
        if not existing:
            raise ValueError("Batch not found.")

        if not batch_name or not batch_name.strip():
            raise ValueError("Batch Name is required.")

        try:
            course_id = int(course_id)
        except (ValueError, TypeError):
            raise ValueError("Valid Course must be selected.")

        course = self.course_model.get_course_by_id(course_id)
        if not course:
            raise ValueError("Selected course does not exist.")

        clean_trainer_id = None
        trainer = None
        if trainer_id and str(trainer_id).strip():
            try:
                clean_trainer_id = int(trainer_id)
                t_row = get_trainer_by_id(clean_trainer_id)
                if not t_row:
                    raise ValueError("Selected trainer does not exist.")
                trainer = dict(t_row)
            except (ValueError, TypeError):
                raise ValueError("Invalid trainer ID.")

        if clean_trainer_id and trainer:
            if trainer.get("status") != "Active":
                raise ValueError(f"Assigned trainer '{trainer.get('full_name')}' is Inactive.")

            if not self._check_trainer_skill_alignment(trainer.get("skills"), course.get("course_name")):
                raise ValueError(
                    f"Trainer skills ({trainer.get('skills')}) do not align with course ({course.get('course_name')})."
                )

        # Validate Course trainer assignment
        if clean_trainer_id and trainer:
            # Enforce that the selected trainer is assigned/aligned to the selected course
            if not self._check_trainer_skill_alignment(trainer.get("skills"), course.get("course_name")):
                raise ValueError(f"Selected trainer is not assigned to the selected course.")

        if not start_date or not end_date:
            raise ValueError("Start date and End date are required.")

        try:
            s_date = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
            e_date = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Invalid date format. Expected YYYY-MM-DD.")

        if s_date.weekday() != 0:
            raise ValueError("Batch start date must be a Monday.")

        if s_date > e_date:
            raise ValueError("Start date cannot be after End date.")

        try:
            max_capacity = int(max_capacity)
            if max_capacity <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            raise ValueError("Max capacity must be a positive number.")

        # Process and Validate selected student_ids
        parsed_student_ids = []
        if student_ids:
            try:
                parsed_student_ids = list(set(int(sid) for sid in student_ids))
            except (ValueError, TypeError):
                raise ValueError("Invalid student selection list.")
            
            for s_id in parsed_student_ids:
                student = self.batch_model.get_student_by_id(s_id)
                if not student:
                    raise ValueError(f"Selected student with ID {s_id} does not exist.")
                if not self.batch_model.check_student_course_enrollment(s_id, course_id):
                    raise ValueError(f"Student '{student['full_name']}' is not enrolled in the selected course '{course['course_name']}'.")
                
                s_conflict = self.batch_model.check_student_schedule_conflict(s_id, slot_type, start_date, end_date, exclude_batch_id=batch_id)
                if s_conflict:
                    raise ValueError(f"Student '{student['full_name']}' is already enrolled in '{s_conflict['batch_name']}' during that time.")
            
            if len(parsed_student_ids) > max_capacity:
                raise ValueError(f"Number of selected students ({len(parsed_student_ids)}) exceeds the batch's max capacity ({max_capacity}).")

        # Determine status automatically according to dates
        today = datetime.date.today()
        if s_date > today:
            status = 'Upcoming'
        elif s_date <= today <= e_date:
            status = 'In Progress'
        else:
            status = 'Completed'

        # BR-03 & BR-08: In Progress status requires an assigned trainer
        if status == 'In Progress' and not clean_trainer_id:
            raise ValueError("Trainer assignment is mandatory before setting batch status to 'In Progress'.")

        # Check Trainer Schedule Conflict (excluding current batch)
        if clean_trainer_id:
            conflict = self.batch_model.check_trainer_schedule_conflict(
                clean_trainer_id, slot_type, start_date, end_date, exclude_batch_id=batch_id
            )
            if conflict:
                raise ValueError(
                    f"Trainer scheduling conflict: Assigned trainer is already booked for "
                    f"batch '{conflict['batch_name']}' ({conflict['batch_code']}) in slot '{slot_type}' "
                    f"between {conflict['start_date']} and {conflict['end_date']}."
                )

        success = self.batch_model.update_batch(
            batch_id=batch_id,
            batch_name=batch_name.strip(),
            course_id=course_id,
            trainer_id=clean_trainer_id,
            start_date=start_date,
            end_date=end_date,
            slot_type=slot_type,
            start_time=start_time,
            end_time=end_time,
            mode=mode,
            location=location.strip() if location else None,
            max_capacity=max_capacity,
            status=status,
            description=description.strip() if description else None,
            updated_by=updated_by
        )

        if not success:
            raise ValueError("Failed to update batch details.")

        # Regenerate scheduled sessions if start_date, slot_type, course_id, or trainer_id changed
        if (existing.get("start_date") != start_date or 
            existing.get("slot_type") != slot_type or 
            existing.get("course_id") != course_id or 
            existing.get("trainer_id") != clean_trainer_id):
            
            # Fetch all existing sessions
            all_sessions = self.batch_model.get_batch_sessions(batch_id)
            
            # Keep historical/non-Scheduled sessions
            past_sessions = [s for s in all_sessions if s["status"] != "Scheduled"]
            past_count = len(past_sessions)
            
            # Delete all Scheduled sessions
            self.batch_model.delete_future_scheduled_sessions(batch_id, "1970-01-01")
            
            # Determine weekend flag
            if "Weekend" in slot_type:
                is_weekend_slot = True
            else:
                is_weekend_slot = False

            total_sessions = course.get("duration_days", 40) + 5
            remaining_sessions = max(0, total_sessions - past_count)
            
            # Fetch public holidays to skip
            holidays = set()
            try:
                events = get_all_calendar_events()
                for ev in events:
                    if dict(ev).get("event_type") == "Public Holiday":
                        holidays.add(dict(ev).get("date"))
            except Exception:
                pass
                
            # Determine where to start scheduling the remaining sessions
            latest_past_date = None
            if past_sessions:
                try:
                    latest_past_date = max(datetime.datetime.strptime(s["session_date"], "%Y-%m-%d").date() for s in past_sessions)
                except Exception:
                    pass
            
            sched_start = s_date
            if latest_past_date and latest_past_date >= sched_start:
                sched_start = latest_past_date + datetime.timedelta(days=1)
                
            current_date = sched_start
            sessions_counted = 0
            max_days = 365 * 2
            days_iterated = 0
            
            last_date_str = end_date
            
            while sessions_counted < remaining_sessions and days_iterated < max_days:
                weekday = current_date.weekday()
                date_str = current_date.strftime("%Y-%m-%d")
                is_holiday = date_str in holidays

                is_class_day = False
                if is_weekend_slot:
                    if weekday in (5, 6) and not is_holiday:
                        is_class_day = True
                else:
                    if weekday < 5 and not is_holiday:
                        is_class_day = True

                if is_class_day:
                    today_str = datetime.date.today().isoformat()
                    session_status = "Completed" if date_str < today_str else "Scheduled"
                    self.batch_model.create_batch_session(
                        batch_id=batch_id,
                        session_date=date_str,
                        slot_type=slot_type,
                        trainer_id=clean_trainer_id,
                        original_trainer_id=clean_trainer_id,
                        is_substitute=0,
                        status=session_status,
                        cancellation_reason=None,
                        is_extended=0,
                        created_by=updated_by or "Admin"
                    )
                    sessions_counted += 1
                    last_date_str = date_str

                if sessions_counted < remaining_sessions:
                    current_date += datetime.timedelta(days=1)
                days_iterated += 1
                
            if not remaining_sessions and past_sessions:
                last_date_str = latest_past_date.strftime("%Y-%m-%d")
                
            # Update the batch table end_date
            self.batch_model.update_batch(
                batch_id=batch_id,
                batch_name=batch_name.strip(),
                course_id=course_id,
                trainer_id=clean_trainer_id,
                start_date=start_date,
                end_date=last_date_str,
                slot_type=slot_type,
                start_time=start_time,
                end_time=end_time,
                mode=mode,
                location=location.strip() if location else None,
                max_capacity=max_capacity,
                status=status,
                description=description.strip() if description else None,
                updated_by=updated_by
            )

        # Sync Student associations
        self.batch_model.clear_batch_association(batch_id, exclude_student_ids=parsed_student_ids)
        if parsed_student_ids:
            self.batch_model.assign_students_to_batch(batch_id, parsed_student_ids, course_id)
        
        # Update batch table enrolled_count column
        self.batch_model.update_enrolled_count(batch_id, len(parsed_student_ids))

        return {
            "success": True,
            "message": "Batch updated successfully."
        }

    def update_status(self, batch_id, status, updated_by=None):
        """
        Updates batch status with lifecycle validation.
        """
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid Batch ID format.")

        VALID_STATUSES = ('Upcoming', 'In Progress', 'Completed', 'On Hold', 'Cancelled')
        if status not in VALID_STATUSES:
            raise ValueError("Invalid batch status.")

        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            raise ValueError("Batch not found.")

        # BR-03 & BR-08: In Progress status validation
        if status == 'In Progress' and not batch.get('trainer_id'):
            raise ValueError("Trainer assignment is mandatory before setting batch status to 'In Progress'.")

        success = self.batch_model.update_status(batch_id, status, updated_by)
        if not success:
            raise ValueError("Batch status could not be updated.")

        return {
            "success": True,
            "message": f"Batch status updated to '{status}' successfully."
        }

    def delete_batch(self, batch_id):
        """
        Deletes a batch.
        """
        try:
            batch_id = int(batch_id)
        except (ValueError, TypeError):
            raise ValueError("Invalid Batch ID format.")

        existing = self.batch_model.get_batch_by_id(batch_id)
        if not existing:
            raise ValueError("Batch not found.")

        if existing.get("enrolled_count", 0) > 0:
            raise ValueError("Cannot delete a batch with enrolled students.")

        success = self.batch_model.delete_batch(batch_id)
        if not success:
            raise ValueError("Failed to delete batch.")

        return {
            "success": True,
            "message": "Batch deleted successfully."
        }

    def get_statistics(self):
        """
        Returns calculated batch operational metrics.
        """
        return self.batch_model.get_statistics()

    def check_and_update_batch_schedules(self, batch_id):
        """
        Verify the assigned trainer's availability for all Scheduled sessions of the batch.
        If unavailable, attempt auto-substitution. If no substitute is available, cancel
        the session and extend the batch end date by one working day.
        """
        from services.trainer_service import determine_trainer_availability, get_all_trainers
        
        batch = self.get_batch_by_id(batch_id)
        if not batch:
            return
            
        course_id = batch["course_id"]
        course = self.course_model.get_course_by_id(course_id)
        course_stack = course.get("technology_stack", "") if course else ""
        
        # We loop until all scheduled sessions are processed.
        # Note: Cancellations will append new sessions, which are checked sequentially.
        processed_session_dates = set()
        
        # Loop limit to prevent infinite loops in edge cases
        max_iterations = 100
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            sessions = self.batch_model.get_batch_sessions(batch_id)
            scheduled_sessions = [s for s in sessions if s["status"] == "Scheduled"]
            
            # Find the first scheduled session that hasn't been checked in this loop execution
            target_session = None
            for s in scheduled_sessions:
                if s["session_date"] not in processed_session_dates:
                    target_session = s
                    break
                    
            if not target_session:
                break
                
            session_date = target_session["session_date"]
            processed_session_dates.add(session_date)
            
            # Use original trainer as default to re-verify availability
            trainer_id_to_check = target_session["original_trainer_id"]
            
            # 1. Verify availability of the original trainer
            status_val, avail_type, desc, _, _, _, _ = determine_trainer_availability(trainer_id_to_check, session_date)
            
            if status_val == 1:
                # Original trainer is available!
                # If they were substituted, reset them back to the original trainer
                if target_session["is_substitute"] == 1:
                    self.batch_model.update_batch_session(
                        session_id=target_session["session_id"],
                        trainer_id=trainer_id_to_check,
                        is_substitute=0,
                        status="Scheduled",
                        cancellation_reason=None,
                        updated_by="SystemAuto"
                    )
                continue
                
            # Original trainer is unavailable (on leave or holiday/weekend override)!
            # Let's search for a substitute trainer
            eligible_subs = self.get_eligible_substitutes(batch_id, session_date, target_session["slot_type"])
            
            if eligible_subs:
                # Sort eligible substitutes:
                # 1. Least workload (number of active batches)
                # 2. Most experience (descending)
                eligible_subs.sort(key=lambda t: (
                    self.batch_model.get_active_batches_count_for_trainer(t["trainer_id"]),
                    -t.get("experience", 0)
                ))
                
                best_sub = eligible_subs[0]
                self.batch_model.update_batch_session(
                    session_id=target_session["session_id"],
                    trainer_id=best_sub["trainer_id"],
                    is_substitute=1,
                    status="Scheduled",
                    cancellation_reason=None,
                    updated_by="SystemAuto"
                )
            else:
                # No substitute available! Mark as cancelled / Trainer Leave
                self.batch_model.update_batch_session(
                    session_id=target_session["session_id"],
                    trainer_id=None,
                    is_substitute=0,
                    status="Trainer Leave",
                    cancellation_reason=f"Primary trainer on leave ({avail_type}: {desc}) and no eligible substitute found.",
                    updated_by="SystemAuto"
                )
                # Proactively extend the batch
                self.extend_batch_by_one_day(batch_id)

    def get_eligible_substitutes(self, batch_id, session_date, slot_type):
        """
        Returns a list of active trainers qualified to teach the course of the batch,
        who are available on the session_date and slot_type, and have no conflicts.
        """
        from services.trainer_service import determine_trainer_availability, get_all_trainers
        
        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            return []
            
        course_id = batch["course_id"]
        course = self.course_model.get_course_by_id(course_id)
        if not course:
            return []
            
        course_stack = course.get("technology_stack", "")
        all_trainers = get_all_trainers()
        
        eligible_subs = []
        for t in all_trainers:
            # 1. Must be Active
            if t.get("status") != "Active":
                continue
                
            # 2. Must not be the original trainer of the batch
            if t["trainer_id"] == batch["trainer_id"]:
                continue
                
            # 3. Must be qualified (skills align with course tech stack)
            if not self._check_trainer_skill_alignment(t.get("skills"), course.get("course_name")):
                continue
                
            # 4. Must be available on that day (availability_status == 1)
            t_status_val, _, _, _, _, _, _ = determine_trainer_availability(t["trainer_id"], session_date)
            if t_status_val != 1:
                continue
                
            # 5. Must not have conflicting sessions (no session scheduled in the same slot on the same day)
            conflict = self.batch_model.check_trainer_session_conflict(t["trainer_id"], session_date, slot_type, exclude_batch_id=batch_id)
            if conflict:
                continue
                
            eligible_subs.append(dict(t))
            
        return eligible_subs

    def extend_batch_by_one_day(self, batch_id):
        """
        Extend the batch by one class day. Finds the next working day after
        the current last session date and inserts a new Scheduled session.
        """
        batch = self.batch_model.get_batch_by_id(batch_id)
        if not batch:
            return
            
        sessions = self.batch_model.get_batch_sessions(batch_id)
        if not sessions:
            return
            
        # Find the latest session date
        max_date = max(datetime.datetime.strptime(s["session_date"], "%Y-%m-%d").date() for s in sessions)
        
        # Retrieve public holidays
        holidays = set()
        try:
            events = get_all_calendar_events()
            for ev in events:
                if dict(ev).get("event_type") == "Public Holiday":
                    holidays.add(dict(ev).get("date"))
        except Exception:
            pass
            
        slot_type = batch["slot_type"]
        if "Weekend" in slot_type:
            is_weekend_slot = True
        else:
            is_weekend_slot = False
            
        # Search for the next available class day
        next_date = max_date + datetime.timedelta(days=1)
        found = False
        max_search_days = 365
        search_days = 0
        
        while not found and search_days < max_search_days:
            weekday = next_date.weekday()
            date_str = next_date.strftime("%Y-%m-%d")
            is_holiday = date_str in holidays
            
            is_class_day = False
            if is_weekend_slot:
                if weekday in (5, 6) and not is_holiday:
                    is_class_day = True
            else:
                if weekday < 5 and not is_holiday:
                    is_class_day = True
                    
            if is_class_day:
                found = True
            else:
                next_date += datetime.timedelta(days=1)
            search_days += 1
            
        if found:
            new_date_str = next_date.strftime("%Y-%m-%d")
            # Create extended session
            self.batch_model.create_batch_session(
                batch_id=batch_id,
                session_date=new_date_str,
                slot_type=slot_type,
                trainer_id=batch["trainer_id"],
                original_trainer_id=batch["trainer_id"],
                is_substitute=0,
                status="Scheduled",
                cancellation_reason=None,
                is_extended=1,
                created_by="SystemAuto"
            )
            
            # Recalculate end date in batch table
            # Fetch sessions again to find the latest
            all_sessions = self.batch_model.get_batch_sessions(batch_id)
            latest_date_str = max(s["session_date"] for s in all_sessions)
            
            self.batch_model.update_batch(
                batch_id=batch_id,
                batch_name=batch["batch_name"],
                course_id=batch["course_id"],
                trainer_id=batch["trainer_id"],
                start_date=batch["start_date"],
                end_date=latest_date_str,
                slot_type=slot_type,
                start_time=batch["start_time"],
                end_time=batch["end_time"],
                mode=batch["mode"],
                location=batch["location"],
                max_capacity=batch["max_capacity"],
                status=batch["status"],
                description=batch["description"],
                updated_by="SystemAuto"
            )

    def manual_manage_session(self, batch_id, session_id, action, trainer_id=None, reason=None, updated_by="Admin"):
        """
        Manually adjust a specific batch session.
        Actions:
          - 'assign_substitute': Force assign trainer_id as a substitute.
          - 'cancel_session': Cancel the session (triggers batch extension).
          - 'reset_original': Reset the session back to the original trainer.
        """
        sessions = self.batch_model.get_batch_sessions(batch_id)
        target_session = next((s for s in sessions if s["session_id"] == session_id), None)
        if not target_session:
            raise ValueError("Session not found.")
            
        if target_session["status"] == "Completed":
            raise ValueError("Completed sessions cannot be modified.")
            
        original_trainer = target_session["original_trainer_id"]
        
        if action == "assign_substitute":
            if not trainer_id:
                raise ValueError("Trainer ID is required for substitution.")
            trainer_id = int(trainer_id)
            if trainer_id == original_trainer:
                # If they select the original trainer, it's a reset
                action = "reset_original"
            else:
                from services.trainer_service import get_trainer_by_id
                t_row = get_trainer_by_id(trainer_id)
                if not t_row:
                    raise ValueError("Trainer does not exist.")
                t_dict = dict(t_row)
                if t_dict.get("status") != "Active":
                    raise ValueError("Substitute trainer must be Active.")
                
                # Check skill alignment
                batch = self.batch_model.get_batch_by_id(batch_id)
                course = self.course_model.get_course_by_id(batch["course_id"])
                if not self._check_trainer_skill_alignment(t_dict.get("skills"), course.get("course_name")):
                    raise ValueError("Trainer skills do not align with this course.")
                
                # Verify no session conflict for that trainer
                conflict = self.batch_model.check_trainer_session_conflict(trainer_id, target_session["session_date"], target_session["slot_type"], exclude_batch_id=batch_id)
                if conflict:
                    raise ValueError(f"Trainer is already assigned to batch '{conflict['batch_name']}' in this slot.")
                    
                self.batch_model.update_batch_session(
                    session_id=session_id,
                    trainer_id=trainer_id,
                    is_substitute=1,
                    status="Scheduled",
                    cancellation_reason=None,
                    updated_by=updated_by
                )
                
        if action == "reset_original":
            self.batch_model.update_batch_session(
                session_id=session_id,
                trainer_id=original_trainer,
                is_substitute=0,
                status="Scheduled",
                cancellation_reason=None,
                updated_by=updated_by
            )
            
        elif action == "cancel_session":
            self.batch_model.update_batch_session(
                session_id=session_id,
                trainer_id=None,
                is_substitute=0,
                status="Trainer Leave",
                cancellation_reason=reason or "Manually cancelled by Admin.",
                updated_by=updated_by
            )
            # Extend batch
            self.extend_batch_by_one_day(batch_id)
            
        return {"success": True, "message": f"Session updated successfully via '{action}'."}

    def get_batch_sessions_with_availability(self, batch_id):
        """
        Runs check_and_update_batch_schedules and returns all sessions.
        """
        self.check_and_update_batch_schedules(batch_id)
        return self.batch_model.get_batch_sessions(batch_id)

    def get_ai_recommendations(self, course_id=None, trainer_id=None):
        import datetime
        from services.trainer_service import get_all_trainers
        
        # 4 weekday slots
        slots = [
            'Weekday Morning (9:30 AM - 11:30 AM)',
            'Weekday Midday (11:45 AM - 1:45 PM)',
            'Weekday Afternoon (2:45 PM - 4:45 PM)',
            'Weekday Evening (5:00 PM - 7:00 PM)'
        ]
        
        today = datetime.date.today()
        recommendations = []
        
        if course_id:
            # 1. Course Recommendation
            try:
                course_id = int(course_id)
            except (ValueError, TypeError):
                return []
                
            course = self.course_model.get_course_by_id(course_id)
            if not course:
                return []
                
            # Get all active trainers
            all_trainers = get_all_trainers()
            active_trainers = [t for t in all_trainers if t.get('status') == 'Active']
            # Find trainers qualified for this course
            qualified_trainers = [t for t in active_trainers if self._check_trainer_skill_alignment(t.get('skills'), course.get('course_name'), course.get('technology_stack'))]
            
            # Fetch all batches for this course
            batches = self.batch_model.get_all_batches(course_id=course_id)
            
            for slot in slots:
                # Find the latest end date among batches of this course in this specific slot
                slot_batches = [b for b in batches if b.get("slot_type") == slot and b.get("end_date") and b.get("status") in ("Upcoming", "In Progress", "Completed")]
                if slot_batches:
                    latest_batch = max(slot_batches, key=lambda b: b["end_date"])
                    try:
                        latest_end_date = datetime.datetime.strptime(latest_batch["end_date"], "%Y-%m-%d").date()
                        search_start = max(today, latest_end_date + datetime.timedelta(days=1))
                    except ValueError:
                        search_start = today
                else:
                    search_start = today
                    
                # Find next Monday
                days_ahead = (0 - search_start.weekday()) % 7
                start_date = search_start + datetime.timedelta(days=days_ahead)
                
                # We need to find the earliest Monday where at least one qualified trainer is available
                # Loop limit: 52 weeks
                found_start_date = start_date
                available_trainers = []
                end_date_str = ""
                for _ in range(52):
                    start_date_str = found_start_date.strftime("%Y-%m-%d")
                    # Calculate end date
                    end_date_res = self.calculate_end_date(course_id, start_date_str, slot)
                    if isinstance(end_date_res, dict):
                        end_date_str = end_date_res["end_date"]
                    else:
                        end_date_str = end_date_res
                        
                    # Find available qualified trainers
                    available_trainers = []
                    for t in qualified_trainers:
                        conflict = self.batch_model.check_trainer_schedule_conflict(
                            t['trainer_id'], slot, start_date_str, end_date_str, None
                        )
                        if not conflict:
                            available_trainers.append(t['full_name'])
                            
                    if available_trainers or not qualified_trainers:
                        break
                    else:
                        found_start_date += datetime.timedelta(days=7)
                        
                recommendations.append({
                    "slot": slot,
                    "start_date": found_start_date.strftime("%Y-%m-%d"),
                    "end_date": end_date_str if available_trainers or not qualified_trainers else "",
                    "trainers": ", ".join(available_trainers) if available_trainers else "No trainer available" if qualified_trainers else "No qualified trainers in system"
                })
                
            # Order from earliest start date to latest
            recommendations.sort(key=lambda r: r["start_date"])
            
        elif trainer_id:
            # 2. Trainer Recommendation
            try:
                trainer_id = int(trainer_id)
            except (ValueError, TypeError):
                return []
                
            from services.trainer_service import get_trainer_by_id as get_trainer
            trainer = get_trainer(trainer_id)
            if not trainer:
                return []
                
            # Find all active courses the trainer is qualified to teach
            all_courses = self.course_model.get_active_courses()
            qualified_courses = [c for c in all_courses if self._check_trainer_skill_alignment(trainer.get('skills'), c.get('course_name'), c.get('technology_stack'))]
            
            # Fetch all batches this trainer is assigned to
            batches = self.batch_model.get_all_batches(trainer_id=trainer_id)
            
            for slot in slots:
                # Find the latest end date among batches taught by this trainer in this specific slot
                slot_batches = [b for b in batches if b.get("slot_type") == slot and b.get("end_date") and b.get("status") in ("Upcoming", "In Progress", "Completed")]
                if slot_batches:
                    latest_batch = max(slot_batches, key=lambda b: b["end_date"])
                    try:
                        latest_end_date = datetime.datetime.strptime(latest_batch["end_date"], "%Y-%m-%d").date()
                        search_start = max(today, latest_end_date + datetime.timedelta(days=1))
                    except ValueError:
                        search_start = today
                else:
                    search_start = today
                    
                # Find next Monday
                days_ahead = (0 - search_start.weekday()) % 7
                start_date = search_start + datetime.timedelta(days=days_ahead)
                
                # Compute end dates for all qualified courses starting on this start_date in this slot
                courses_info = []
                for c in qualified_courses:
                    end_date_res = self.calculate_end_date(c["id"], start_date.strftime("%Y-%m-%d"), slot)
                    if isinstance(end_date_res, dict):
                        end_date_str = end_date_res["end_date"]
                    else:
                        end_date_str = end_date_res
                    courses_info.append({
                        "course_name": c["course_name"],
                        "course_id": c["id"],
                        "end_date": end_date_str
                    })
                    
                recommendations.append({
                    "slot": slot,
                    "start_date": start_date.strftime("%Y-%m-%d"),
                    "courses": courses_info
                })
                
            # Order from earliest start date to latest
            recommendations.sort(key=lambda r: r["start_date"])
            
        return recommendations


