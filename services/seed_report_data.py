import sqlite3
import datetime
import random
from database.db import get_connection

def seed_demo_report_data():
    conn = get_connection()
    cursor = conn.cursor()
    
    print("Seeding demo report data...")
    
    # 1. Clean up existing demo data to prevent duplicates
    # We will delete demo records identified by emails, codes, and remarks
    cursor.execute("DELETE FROM student_attendance WHERE remarks = 'Seeded Demo'")
    cursor.execute("DELETE FROM student_mark WHERE remarks = 'Seeded Demo'")
    cursor.execute("DELETE FROM assessment WHERE description = 'Seeded Demo Assessment'")
    
    # Get and delete batch sessions of demo batches
    cursor.execute("SELECT batch_id FROM batch WHERE batch_code LIKE 'DEMO-%'")
    demo_batch_ids = [r[0] for r in cursor.fetchall()]
    if demo_batch_ids:
        placeholders = ",".join("?" for _ in demo_batch_ids)
        cursor.execute(f"DELETE FROM batch_session WHERE batch_id IN ({placeholders})", demo_batch_ids)
        cursor.execute(f"DELETE FROM student_register WHERE batch_id IN ({placeholders})", demo_batch_ids)
        cursor.execute(f"DELETE FROM batch WHERE batch_id IN ({placeholders})", demo_batch_ids)
        
    # Delete demo trainers and courses
    cursor.execute("DELETE FROM trainer_availablity WHERE description = 'Seeded Demo Leave'")
    cursor.execute("DELETE FROM trainer WHERE email LIKE 'demo_%'")
    cursor.execute("DELETE FROM student WHERE email LIKE 'demo_%'")
    cursor.execute("DELETE FROM Course WHERE description = 'Seeded Demo Course'")
    
    conn.commit()
    
    # 2. Seed Courses
    courses_data = [
        ("Python Full Stack", "Python, Flask, React, SQLite", 120, "Seeded Demo Course", "Active"),
        ("MEAN Stack", "MongoDB, Express, Angular, Node.js", 100, "Seeded Demo Course", "Active"),
        ("DevOps & Cloud", "Docker, Kubernetes, AWS, CI/CD", 80, "Seeded Demo Course", "Active")
    ]
    course_ids = {}
    for c_name, tech, duration, desc, status in courses_data:
        # Check if course already exists
        cursor.execute("SELECT id FROM Course WHERE course_name = ?", (c_name,))
        row = cursor.fetchone()
        if row:
            course_ids[c_name] = row[0]
        else:
            cursor.execute("""
                INSERT INTO Course (course_name, technology_stack, duration_hours, description, status)
                VALUES (?, ?, ?, ?, ?)
            """, (c_name, tech, duration, desc, status))
            course_ids[c_name] = cursor.lastrowid
            
    # 3. Seed Trainers
    trainers_data = [
        ("Trainer Arun", "demo_arun@test.com", "9876543210", "Python, React", "B.E. CSE", 5, "Active", "2025-01-01", 3.0),
        ("Trainer Nataraj", "demo_nataraj@test.com", "9876543211", "MEAN, Node.js", "MCA", 8, "Active", "2024-06-15", 5.0),
        ("Trainer Gopi", "demo_gopi@test.com", "9876543212", "DevOps, Cloud", "B.Tech", 6, "Active", "2025-03-01", 4.0),
        ("Substitute Trainer Maha", "demo_maha@test.com", "9876543213", "Python, DevOps", "M.Sc. IT", 4, "Active", "2025-05-10", 2.0)
    ]
    trainer_ids = {}
    for t_name, email, phone, skills, qual, exp, status, join_date, prev_exp in trainers_data:
        cursor.execute("SELECT trainer_id FROM trainer WHERE email = ?", (email,))
        row = cursor.fetchone()
        if row:
            trainer_ids[t_name] = row[0]
        else:
            cursor.execute("""
                INSERT INTO trainer (full_name, email, phone, skills, qualifications, experience, status, date_of_joining, previous_experience)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (t_name, email, phone, skills, qual, exp, status, join_date, prev_exp))
            trainer_ids[t_name] = cursor.lastrowid
            
    # 4. Seed Students
    students_data = [
        ("Student Alice", "demo_alice@example.com", "9000000001", "B.C.A."),
        ("Student Bob", "demo_bob@example.com", "9000000002", "B.Sc. CS"),
        ("Student Charlie", "demo_charlie@example.com", "9000000003", "B.E."),
        ("Student David", "demo_david@example.com", "9000000004", "MCA"),
        ("Student Emma", "demo_emma@example.com", "9000000005", "B.Tech"),
        ("Student Frank", "demo_frank@example.com", "9000000006", "B.Sc."),
        ("Student Grace", "demo_grace@example.com", "9000000007", "B.C.A."),
        ("Student Henry", "demo_henry@example.com", "9000000008", "M.Sc."),
        ("Student Ivy", "demo_ivy@example.com", "9000000009", "B.E. ECE"),
        ("Student Jack", "demo_jack@example.com", "9000000010", "B.C.A.")
    ]
    student_ids = []
    for s_name, email, phone, qual in students_data:
        cursor.execute("SELECT student_id FROM student WHERE email = ?", (email,))
        row = cursor.fetchone()
        if row:
            student_ids.append(row[0])
        else:
            cursor.execute("""
                INSERT INTO student (full_name, email, phone, qualification)
                VALUES (?, ?, ?, ?)
            """, (s_name, email, phone, qual))
            student_ids.append(cursor.lastrowid)

    # 5. Seed Batches
    # Let's create:
    # - Batch 1: Active in July 2026 (Starts 2026-07-01, Ends 2026-08-25)
    # - Batch 2: Completed in July 2026 (Starts 2026-06-01, Ends 2026-07-15)
    # - Batch 3: Upcoming (Starts 2026-08-01, Ends 2026-09-25)
    batches_data = [
        ("DEMO-PFS-2026", "Demo Python Active", course_ids["Python Full Stack"], trainer_ids["Trainer Arun"], "2026-07-01", "2026-08-25", "Weekday Morning (9:30 AM - 11:30 AM)", "In Progress", "Seeded Demo Batch"),
        ("DEMO-MEAN-2026", "Demo MEAN Completed", course_ids["MEAN Stack"], trainer_ids["Trainer Nataraj"], "2026-06-01", "2026-07-15", "Weekday Afternoon (2:45 PM - 4:45 PM)", "Completed", "Seeded Demo Batch"),
        ("DEMO-DEVOPS-2026", "Demo DevOps Upcoming", course_ids["DevOps & Cloud"], trainer_ids["Trainer Gopi"], "2026-08-01", "2026-09-25", "Weekend Full Day (10:00 AM - 4:00 PM)", "Upcoming", "Seeded Demo Batch")
    ]
    
    batch_ids = {}
    for code, name, c_id, t_id, start, end, slot, status, desc in batches_data:
        cursor.execute("""
            INSERT INTO batch (batch_code, batch_name, course_id, trainer_id, start_date, end_date, slot_type, status, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (code, name, c_id, t_id, start, end, slot, status, desc))
        batch_ids[code] = cursor.lastrowid
        
    # 6. Register Students to Batches
    # Split students: Alice to Emma in PFS, Frank to Jack in MEAN, and all in DevOps (upcoming)
    pfs_students = student_ids[:5]
    mean_students = student_ids[5:]
    devops_students = student_ids
    
    # Let's set enrolled count manually
    cursor.execute("UPDATE batch SET enrolled_count = ? WHERE batch_id = ?", (len(pfs_students), batch_ids["DEMO-PFS-2026"]))
    cursor.execute("UPDATE batch SET enrolled_count = ? WHERE batch_id = ?", (len(mean_students), batch_ids["DEMO-MEAN-2026"]))
    cursor.execute("UPDATE batch SET enrolled_count = ? WHERE batch_id = ?", (len(devops_students), batch_ids["DEMO-DEVOPS-2026"]))
    
    # Enroll in student_register
    # Some enrollments are new in July, others in June
    for idx, s_id in enumerate(student_ids):
        # PFS
        if s_id in pfs_students:
            # Seed enroll_date: 2026-07-02 for Charlie (new enrollment in July)
            enroll_date = "2026-07-02" if s_id == student_ids[2] else "2026-06-25"
            cursor.execute("""
                INSERT INTO student_register (student_id, course_id, batch_id, enrollment_date, status)
                VALUES (?, ?, ?, ?, 'assigned')
            """, (s_id, course_ids["Python Full Stack"], batch_ids["DEMO-PFS-2026"], enroll_date))
        # MEAN
        if s_id in mean_students:
            enroll_date = "2026-05-20"
            cursor.execute("""
                INSERT INTO student_register (student_id, course_id, batch_id, enrollment_date, status)
                VALUES (?, ?, ?, ?, 'completed')
            """, (s_id, course_ids["MEAN Stack"], batch_ids["DEMO-MEAN-2026"], enroll_date))
        # DevOps
        cursor.execute("""
            INSERT INTO student_register (student_id, course_id, batch_id, enrollment_date, status)
            VALUES (?, ?, ?, ?, 'assigned')
        """, (s_id, course_ids["DevOps & Cloud"], batch_ids["DEMO-DEVOPS-2026"], "2026-07-15")) # New enrollment in July
        
    # 7. Seed Batch Sessions & Student Attendance
    # Today is July 24, 2026.
    today = datetime.date(2026, 7, 24)
    
    # Helper to generate dates between start and end date (excluding weekends for weekdays slots)
    def generate_dates(start_str, end_str, is_weekend=False):
        start_d = datetime.date.fromisoformat(start_str)
        end_d = datetime.date.fromisoformat(end_str)
        curr_d = start_d
        res = []
        while curr_d <= end_d:
            wd = curr_d.weekday()
            if is_weekend:
                if wd in (5, 6):
                    res.append(curr_d)
            else:
                if wd < 5:
                    res.append(curr_d)
            curr_d += datetime.timedelta(days=1)
        return res
        
    # A. Seed Demo PFS Batch Sessions (Weekday slot)
    pfs_dates = generate_dates("2026-07-01", "2026-08-25")
    pfs_sessions = []
    
    # We will make trainer take leave on 2026-07-10 (Leave session) and 2026-07-17 (Substitute session)
    # Let's seed a Trainer Leave in availability table for Trainer Arun on 2026-07-10
    cursor.execute("""
        INSERT INTO trainer_availablity (trainer_id, date, status, availability_type, duration_type, description)
        VALUES (?, '2026-07-10', 0, 'Unavailable', 'Full Day', 'Seeded Demo Leave')
    """, (trainer_ids["Trainer Arun"],))
    cursor.execute("""
        INSERT INTO trainer_availablity (trainer_id, date, status, availability_type, duration_type, description)
        VALUES (?, '2026-07-17', 0, 'Unavailable', 'Full Day', 'Seeded Demo Leave')
    """, (trainer_ids["Trainer Arun"],))
    
    for d in pfs_dates:
        d_str = d.isoformat()
        slot = "Weekday Morning (9:30 AM - 11:30 AM)"
        trainer_id = trainer_ids["Trainer Arun"]
        orig_trainer_id = trainer_ids["Trainer Arun"]
        is_substitute = 0
        is_extended = 0
        
        # Determine status
        if d < today:
            if d_str == "2026-07-10":
                status = "Trainer Leave"
                is_extended = 1 # causes batch extension
            elif d_str == "2026-07-17":
                status = "Completed"
                trainer_id = trainer_ids["Substitute Trainer Maha"]
                is_substitute = 1
            elif d_str == "2026-07-14":
                status = "Cancelled"
                cancellation_reason = "Heavy Rains"
                is_extended = 1
            else:
                status = "Completed"
        else:
            status = "Scheduled"
            
        c_reason = "Heavy Rains" if d_str == "2026-07-14" else None
        
        cursor.execute("""
            INSERT INTO batch_session (batch_id, session_date, slot_type, trainer_id, original_trainer_id, is_substitute, status, cancellation_reason, is_extended, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Seeding')
        """, (batch_ids["DEMO-PFS-2026"], d_str, slot, trainer_id, orig_trainer_id, is_substitute, status, c_reason, is_extended))
        
        session_id = cursor.lastrowid
        pfs_sessions.append((session_id, d_str, status))
        
    # B. Seed Student Attendance for PFS Completed Sessions
    # Students: pfs_students
    # Let's give:
    # - Student Alice: 100% Present
    # - Student Bob: mostly Present, 1 Absent, 1 Late
    # - Student Charlie: Low attendance (3 Absents, 1 Late, 1 Excused out of completed sessions) to be < 75%
    # - Student David & Emma: high attendance
    for sess_id, d_str, status in pfs_sessions:
        if status != "Completed":
            continue
        for s_id in pfs_students:
            # Assign statuses randomly but with targeted percentages
            if s_id == pfs_students[0]: # Alice
                att_status = "Present"
            elif s_id == pfs_students[1]: # Bob
                att_status = "Present" if d_str not in ("2026-07-06", "2026-07-15") else ("Absent" if d_str == "2026-07-06" else "Late")
            elif s_id == pfs_students[2]: # Charlie (low attendance)
                if d_str in ("2026-07-03", "2026-07-07", "2026-07-13"):
                    att_status = "Absent"
                elif d_str == "2026-07-15":
                    att_status = "Late"
                elif d_str == "2026-07-21":
                    att_status = "Excused"
                else:
                    att_status = "Present"
            else:
                att_status = "Present" if random.random() > 0.08 else "Late"
                
            cursor.execute("""
                INSERT INTO student_attendance (student_id, batch_id, date, status, remarks)
                VALUES (?, ?, ?, ?, 'Seeded Demo')
            """, (s_id, batch_ids["DEMO-PFS-2026"], d_str, att_status))
            
    # C. Seed Demo MEAN Batch Sessions (Completed in July 2026)
    # Starts 2026-06-01, Ends 2026-07-15
    mean_dates = generate_dates("2026-06-01", "2026-07-15")
    mean_sessions = []
    
    for d in mean_dates:
        d_str = d.isoformat()
        slot = "Weekday Afternoon (2:45 PM - 4:45 PM)"
        trainer_id = trainer_ids["Trainer Nataraj"]
        orig_trainer_id = trainer_ids["Trainer Nataraj"]
        
        # All sessions are completed
        status = "Completed"
        cursor.execute("""
            INSERT INTO batch_session (batch_id, session_date, slot_type, trainer_id, original_trainer_id, is_substitute, status, created_by)
            VALUES (?, ?, ?, ?, ?, 0, ?, 'Seeding')
        """, (batch_ids["DEMO-MEAN-2026"], d_str, slot, trainer_id, orig_trainer_id, status))
        
        session_id = cursor.lastrowid
        mean_sessions.append((session_id, d_str))
        
    # D. Seed Student Attendance for MEAN Batch Sessions (all completed)
    # Students: mean_students
    # High attendance overall
    for sess_id, d_str in mean_sessions:
        # We only record attendance for dates in July 2026 to see in report or the whole range
        for s_id in mean_students:
            att_status = "Present" if random.random() > 0.1 else "Late"
            cursor.execute("""
                INSERT INTO student_attendance (student_id, batch_id, date, status, remarks)
                VALUES (?, ?, ?, ?, 'Seeded Demo')
            """, (s_id, batch_ids["DEMO-MEAN-2026"], d_str, att_status))
            
    # E. Seed Demo DevOps Batch Sessions (Upcoming, Starts 2026-08-01)
    devops_dates = generate_dates("2026-08-01", "2026-09-25", is_weekend=True)
    for d in devops_dates:
        d_str = d.isoformat()
        slot = "Weekend Full Day (10:00 AM - 4:00 PM)"
        cursor.execute("""
            INSERT INTO batch_session (batch_id, session_date, slot_type, trainer_id, original_trainer_id, is_substitute, status, created_by)
            VALUES (?, ?, ?, ?, ?, 0, 'Scheduled', 'Seeding')
        """, (batch_ids["DEMO-DEVOPS-2026"], d_str, slot, trainer_ids["Trainer Gopi"], trainer_ids["Trainer Gopi"]))

    # 8. Seed Assessments and Marks for July 2026
    # We will seed 2 assessments:
    # - Assessment 1: Python Quiz (Batch: PFS, Date: 2026-07-15)
    # - Assessment 2: JavaScript Basics (Batch: MEAN, Date: 2026-07-08)
    
    # PFS Assessment
    cursor.execute("""
        INSERT INTO assessment (batch_id, title, description, max_marks, assessment_date)
        VALUES (?, 'Python & Flask Quiz', 'Seeded Demo Assessment', 100, '2026-07-15')
    """, (batch_ids["DEMO-PFS-2026"],))
    pfs_assess_id = cursor.lastrowid
    
    # MEAN Assessment
    cursor.execute("""
        INSERT INTO assessment (batch_id, title, description, max_marks, assessment_date)
        VALUES (?, 'JavaScript Basics Quiz', 'Seeded Demo Assessment', 100, '2026-07-08')
    """, (batch_ids["DEMO-MEAN-2026"],))
    mean_assess_id = cursor.lastrowid
    
    # Seed marks for PFS students
    # Alice: 95, Bob: 82, Charlie: 45 (Fail), David: 70, Emma: 62
    pfs_marks = [(pfs_students[0], 95.0), (pfs_students[1], 82.0), (pfs_students[2], 45.0), (pfs_students[3], 70.0), (pfs_students[4], 62.0)]
    for s_id, score in pfs_marks:
        cursor.execute("""
            INSERT INTO student_mark (student_id, assessment_id, marks_obtained, remarks)
            VALUES (?, ?, ?, 'Seeded Demo')
        """, (s_id, pfs_assess_id, score))
        
    # Seed marks for MEAN students
    # Frank: 88, Grace: 90, Henry: 55, Ivy: 38 (Fail), Jack: 74
    mean_marks = [(mean_students[0], 88.0), (mean_students[1], 90.0), (mean_students[2], 55.0), (mean_students[3], 38.0), (mean_students[4], 74.0)]
    for s_id, score in mean_marks:
        cursor.execute("""
            INSERT INTO student_mark (student_id, assessment_id, marks_obtained, remarks)
            VALUES (?, ?, ?, 'Seeded Demo')
        """, (s_id, mean_assess_id, score))
        
    conn.commit()
    conn.close()
    print("Demo report data seeded successfully.")

if __name__ == "__main__":
    seed_demo_report_data()
