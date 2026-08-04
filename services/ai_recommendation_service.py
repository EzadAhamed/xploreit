import datetime
from services.batch_service import BatchService
from services.course_service import CourseService
from services.trainer_service import get_all_trainers, get_trainer_by_id
from services.groq_service import GroqService

STANDARD_SLOTS = [
    {"id": "slot_1", "name": "Slot 1", "slot_type": "Weekday Morning (9:30 AM - 11:30 AM)", "time": "09:30 AM – 11:30 AM"},
    {"id": "slot_2", "name": "Slot 2", "slot_type": "Weekday Midday (11:45 AM - 1:45 PM)", "time": "11:45 AM – 01:45 PM"},
    {"id": "slot_3", "name": "Slot 3", "slot_type": "Weekday Afternoon (2:45 PM - 4:45 PM)", "time": "02:45 PM – 04:45 PM"},
    {"id": "slot_4", "name": "Slot 4", "slot_type": "Weekday Evening (5:00 PM - 7:00 PM)", "time": "05:00 PM – 07:00 PM"},
]

def get_next_or_current_monday(from_date=None):
    """Returns current date if it is a Monday, otherwise the next upcoming Monday."""
    if from_date is None:
        from_date = datetime.date.today()
    days_ahead = (0 - from_date.weekday()) % 7
    return from_date + datetime.timedelta(days=days_ahead)

class AIRecommendationService:
    def __init__(self):
        self.batch_service = BatchService()
        self.course_service = CourseService()
        self.groq_service = GroqService()

    def get_course_recommendations(self, course_id):
        """
        Calculates rule-based recommendations for a selected course across all 4 slots.
        Returns structured data and Groq formatted text.
        """
        course = self.course_service.get_course_by_id(course_id)
        if not course:
            raise ValueError("Course not found.")

        course_name = course.get("course_name")
        all_trainers = [t for t in get_all_trainers() if t.get("status") == "Active"]
        
        # Filter trainers whose skills align with course
        qualified_trainers = [
            t for t in all_trainers
            if self.batch_service._check_trainer_skill_alignment(t.get("skills"), course_name)
        ]

        if not qualified_trainers:
            structured_data = {
                "type": "course",
                "course_id": course_id,
                "course_name": course_name,
                "error": f"No active trainers available with skills matching '{course_name}'.",
                "slots": []
            }
            rec_text = f"**AI Recommendation:**\n\nNo active trainers are currently qualified/available for {course_name}."
            return {"structured_data": structured_data, "recommendation_text": rec_text}

        base_monday = get_next_or_current_monday()
        slots_recommendations = []

        for slot_info in STANDARD_SLOTS:
            slot_type = slot_info["slot_type"]
            slot_name = slot_info["name"]
            slot_time = slot_info["time"]

            # Search up to 52 weeks ahead for earliest available Monday
            found_slot = False
            for week in range(52):
                test_start_date = base_monday + datetime.timedelta(weeks=week)
                start_date_str = test_start_date.strftime("%Y-%m-%d")

                try:
                    calc_res = self.batch_service.calculate_end_date(course_id, start_date_str, slot_type)
                    end_date_str = calc_res["end_date"] if isinstance(calc_res, dict) else calc_res
                except Exception:
                    break

                # Find trainers free during this timeframe for this slot
                available_trainers = []
                for trainer in qualified_trainers:
                    conflict = self.batch_service.batch_model.check_trainer_schedule_conflict(
                        trainer["trainer_id"], slot_type, start_date_str, end_date_str
                    )
                    if not conflict:
                        available_trainers.append(trainer["full_name"])

                if available_trainers:
                    slots_recommendations.append({
                        "slot_id": slot_info["id"],
                        "slot_name": slot_name,
                        "slot_type": slot_type,
                        "slot_time": slot_time,
                        "feasible": True,
                        "earliest_start": start_date_str,
                        "end_date": end_date_str,
                        "available_trainers": available_trainers
                    })
                    found_slot = True
                    break

            if not found_slot:
                slots_recommendations.append({
                    "slot_id": slot_info["id"],
                    "slot_name": slot_name,
                    "slot_type": slot_type,
                    "slot_time": slot_time,
                    "feasible": False,
                    "reason": "No trainer available in this slot within the next 52 weeks."
                })

        structured_data = {
            "type": "course",
            "course_id": course_id,
            "course_name": course_name,
            "duration_days": course.get("duration_days"),
            "slots": slots_recommendations
        }

        prompt_context = f"Generate a concise, professional AI recommendation for scheduling the course '{course_name}'."
        rec_text = self.groq_service.generate_recommendation(prompt_context, structured_data)

        return {
            "structured_data": structured_data,
            "recommendation_text": rec_text
        }

    def get_trainer_recommendations(self, trainer_id):
        """
        Calculates rule-based recommendations for a selected trainer across all 4 slots and matched courses.
        Returns structured data and Groq formatted text.
        """
        t_row = get_trainer_by_id(trainer_id)
        if not t_row:
            raise ValueError("Trainer not found.")

        trainer = dict(t_row)
        trainer_name = trainer.get("full_name")
        skills = trainer.get("skills", "")

        active_courses = self.course_service.get_active_courses()
        matched_courses = [
            c for c in active_courses
            if self.batch_service._check_trainer_skill_alignment(skills, c.get("course_name"))
        ]

        if not matched_courses:
            structured_data = {
                "type": "trainer",
                "trainer_id": trainer_id,
                "trainer_name": trainer_name,
                "skills": skills,
                "error": f"Trainer {trainer_name} does not match any active courses.",
                "slots": []
            }
            rec_text = f"**AI Recommendation:**\n\nTrainer {trainer_name} (Skills: {skills}) does not match any active courses."
            return {"structured_data": structured_data, "recommendation_text": rec_text}

        base_monday = get_next_or_current_monday()
        slots_recommendations = []

        for slot_info in STANDARD_SLOTS:
            slot_type = slot_info["slot_type"]
            slot_name = slot_info["name"]
            slot_time = slot_info["time"]

            course_feasibilities = []

            for course in matched_courses:
                c_id = course["id"]
                c_name = course["course_name"]

                found_course_slot = False
                for week in range(52):
                    test_start_date = base_monday + datetime.timedelta(weeks=week)
                    start_date_str = test_start_date.strftime("%Y-%m-%d")

                    try:
                        calc_res = self.batch_service.calculate_end_date(c_id, start_date_str, slot_type)
                        end_date_str = calc_res["end_date"] if isinstance(calc_res, dict) else calc_res
                    except Exception:
                        break

                    # Check if trainer is free
                    conflict = self.batch_service.batch_model.check_trainer_schedule_conflict(
                        trainer_id, slot_type, start_date_str, end_date_str
                    )

                    if not conflict:
                        course_feasibilities.append({
                            "course_id": c_id,
                            "course_name": c_name,
                            "feasible": True,
                            "earliest_start": start_date_str,
                            "end_date": end_date_str
                        })
                        found_course_slot = True
                        break

                if not found_course_slot:
                    course_feasibilities.append({
                        "course_id": c_id,
                        "course_name": c_name,
                        "feasible": False,
                        "reason": "Trainer unavailable in this slot for 52 weeks."
                    })

            slots_recommendations.append({
                "slot_id": slot_info["id"],
                "slot_name": slot_name,
                "slot_type": slot_type,
                "slot_time": slot_time,
                "courses": course_feasibilities
            })

        structured_data = {
            "type": "trainer",
            "trainer_id": trainer_id,
            "trainer_name": trainer_name,
            "skills": skills,
            "matched_courses": [c["course_name"] for c in matched_courses],
            "slots": slots_recommendations
        }

        prompt_context = f"Generate a concise, professional AI recommendation for trainer '{trainer_name}'."
        rec_text = self.groq_service.generate_recommendation(prompt_context, structured_data)

        return {
            "structured_data": structured_data,
            "recommendation_text": rec_text
        }
