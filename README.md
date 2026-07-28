
# 🤖 AI Batch Planner

> **AI-powered Training Institute Management Platform**

AI Batch Planner is a full-stack Training Institute Management System built with **Flask**, **SQLite3**, **HTML**, **CSS**, **JavaScript**, and **OpenAI API**. It helps training institutes manage trainers, students, courses, batches, attendance, assessments, reviews, scheduling, reporting, and AI-assisted planning.

---

# Table of Contents

1. Overview
2. Features
3. Technology Stack
4. Architecture
5. Project Structure
6. Folder Responsibilities
7. Request Flow
8. Getting Started
9. Roadmap
10. Future Enhancements
11. Contributing
12. License

---

# Features

## ✅ Administration
- Dashboard with live statistics (trainers, students, courses, batches)
- Recent activity panels (recently added trainers, courses, batches)
- Authentication (Planned)
- Role-based Access (Planned)

---

## ✅ Trainer Management
- Add / Edit / Delete Trainer
- Skills (multi-select from standardized list)
- Qualifications & Experience
- Date of Joining
- Trainer Status (Active / Inactive)
- Trainer Detail Page
- Trainer Search & Filter (by keyword, status)
- Trainer Statistics (total, active, inactive, avg experience)
- **Trainer Availability Management**
  - Mark trainer availability per date (Available / Leave / Training)
  - View all availability records
  - Edit / Delete availability records
- **Calendar Events (Public Holidays)**
  - Create / Delete calendar holiday events
  - Used to skip holidays during batch scheduling
- **Audit Logging**
  - All create/update/delete trainer actions logged to `trainer_audit.log`

---

## ✅ Course Management
- Course CRUD (Create, Read, Update, Delete)
- Course Name, Duration (hours/days), Technology Stack
- Course Status (Active / Inactive)
- Batch Mapping
- Course Statistics (total, active, inactive)
- Filter Active Courses for batch assignment

---

## ✅ Student Management
- Student CRUD (Create, Read, Update, Delete)
- Fields: Full Name, Email, Phone, Qualification
- Student Search (by keyword)
- Student list view

---

## ✅ Student Registration (Course Enrollment)
- Register a student to a course with optional batch assignment
- Enrollment Date, Status tracking
- **Status Auto-Management**:
  - `registered` → `assigned` when batch allocated
  - `hold` when student is already assigned to another batch
- Edit / Delete registration records
- Search registrations
- Batch enrolled count auto-incremented / decremented on changes
- Supported Statuses: `registered`, `assigned`, `discontinued`, `break`, `completed`, `hold`

---

## ✅ Batch Management
- Create / Edit / Delete Batch
- Assign Course and Trainer
- Auto-generate unique Batch Code (`BATCH-YYYY-XXX`)
- Schedule Start Date / End Date
- Slot Type: Morning / Afternoon / Evening / Weekend
- Batch Mode: Online / Offline / Hybrid
- Max Capacity & Enrolled Count tracking
- Batch Status: Upcoming / Active / Completed / Cancelled
- **Smart End Date Calculator**
  - Automatically calculates end date based on course duration + slot type
  - Skips weekends and public holidays (from calendar events)
  - Also calculates project submission date
- **Trainer Skill Alignment Check**
  - Validates that trainer skills match course technology stack before batch creation
- **Batch Details Page**
  - Full batch info, enrolled students list
  - Trainer workload check
  - Batch session schedule (daily session log)
- **Session Scheduling (Batch Sessions)**
  - Auto-generate daily batch sessions on save
  - Session statuses: Scheduled / Completed / Trainer Leave / Cancelled
  - Reschedule batch sessions
  - Mark sessions with substitute trainers
  - Bulk reschedule support
- **Batch Filtering**
  - Filter by status, course, trainer, mode, keyword search

---

## ✅ Trainer Attendance (Batch Sessions)
- View daily batch session calendar / attendance
- Mark session status: Conducted / Leave / Cancelled
- Assign substitute trainer on leave
- Monthly attendance report per batch
- Attendance dashboard

---

## ✅ Student Attendance
- Student Attendance Dashboard
- Mark student attendance for a batch on a date
  - Statuses: Present / Absent / Late
  - Add remarks per student
- View batch-wise student attendance report
- Prevents marking future-date attendance

---

## ✅ Assessments
- Create Assessments for a batch (title, max marks, date, description)
- View all assessments
- **Enter Marks per student**
  - Marks entry form
  - Marks validation against max marks
- View assessment marks report per batch
- Search / filter assessments

---

## ✅ Reviews
- Add student/trainer/batch reviews
- View all reviews
- Filter by batch / reviewer type
- Edit / Delete reviews

---

## ✅ Reports (Analytics Dashboard)
- Comprehensive monthly report dashboard with filters:
  - Filter by Year, Month, Course, Batch, Trainer
- **Summary Cards**:
  - Active batches, Classes scheduled, Completion rate
  - New student enrollments, Average attendance %
- **Batch Summary Table**
  - Per-batch: sessions scheduled, conducted, leave, trainer leave %, attendance %
- **Trainer Summary Table**
  - Per-trainer: sessions, leave days, attendance rate
- **Student Summary Table**
  - Per-student: classes attended, absent, attendance rate
- **Attendance Summary**
  - Present / Absent / Late counts
- **Assessment Summary**
  - Total assessments, avg marks, top/bottom performers
- **Batch Schedule Changes**
  - Track rescheduled sessions, substitute trainers
- **Charts**:
  - Monthly attendance trend (bar/line chart)
  - Student enrollment trend (bar chart)
- **CSV Export**
  - Export full report as CSV file

---

## ⚙️ AI (Planned)
- Trainer Recommendation
- Batch Planning
- Availability Prediction
- Natural Language Queries
- AI Schedule Explanation

---

# Technology Stack

| Layer | Technology |
|---|---|
| Backend | Flask (Python) |
| Database | SQLite3 |
| Frontend | HTML + CSS + JavaScript |
| AI | OpenAI API (Planned) |
| Version Control | Git |

---

# Architecture

```
Browser
    │
HTML/CSS/JavaScript
    │
Routes (Controllers)
    │
Services (Business Logic)
    ├──────────────┐
    ▼              ▼
Models         AI Modules
    │              │
SQLite       OpenAI API
```

---

# Project Structure

```text
ai-batch-planner/
│
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── .env
├── .gitignore
├── trainer_audit.log
│
├── database/
│   ├── batch_planner.db
│   ├── db.py
│   └── schema.sql
│
├── models/
│   ├── trainer.py
│   ├── course.py
│   ├── student.py
│   ├── student_register.py            ← NEW
│   ├── batch.py
│   ├── student_attendance.py          ← NEW
│   ├── assessment.py
│   └── review.py
│
├── routes/
│   ├── trainer_routes.py
│   ├── course_routes.py
│   ├── student_routes.py
│   ├── batch_routes.py
│   ├── attendance_routes.py
│   ├── student_attendance_routes.py   ← NEW
│   ├── assessment_routes.py
│   ├── review_routes.py
│   └── report_routes.py              ← NEW
│
├── services/
│   ├── trainer_service.py
│   ├── course_service.py
│   ├── student_service.py
│   ├── student_register_service.py    ← NEW
│   ├── batch_service.py
│   ├── student_attendance_service.py  ← NEW
│   ├── assessment_service.py
│   ├── review_service.py
│   ├── scheduling_service.py
│   └── report_service.py
│
├── ai/
│   ├── openai_client.py
│   ├── trainer_recommender.py
│   ├── batch_planner.py
│   ├── availability_predictor.py
│   ├── prompt_loader.py
│   └── prompts/
│   
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── trainers.html
│   ├── trainer_form.html
│   ├── edit_trainer.html              ← NEW
│   ├── trainer_details.html           ← NEW
│   ├── trainer_availability.html      ← NEW
│   ├── courses.html
│   ├── course_form.html
│   ├── students.html
│   ├── student_form.html
│   ├── register_form.html             ← NEW
│   ├── registrations.html             ← NEW
│   ├── batches.html
│   ├── batch_form.html
│   ├── batch_details.html             ← NEW
│   ├── attendance.html
│   ├── attendance_dashboard.html      ← NEW
│   ├── attendance_mark.html           ← NEW
│   ├── attendance_batch_report.html   ← NEW
│   ├── assessments.html
│   ├── assessment_form.html           ← NEW
│   ├── assessment_marks.html          ← NEW
│   ├── assessment_batch_report.html   ← NEW
│   ├── reviews.html
│   ├── review_form.html               ← NEW
│   └── reports.html                   ← NEW
│
├── static/
│   ├── css/
│   └── js/
│
├── docs/
└── tests/
```

---

# Folder Responsibilities

## app.py
Starts Flask, loads configuration, registers all Blueprints, serves the dashboard home page with aggregated statistics.

## database/
Only database initialization, schema and SQLite connection.

## models/
**Only data access.**
- SQL queries
- CRUD operations
- No business logic, no AI, no HTML

## routes/
Receives browser requests.
- GET / POST handlers
- Reads form data
- Calls services
- Returns HTML or JSON responses

Never:
- SQL
- Scheduling logic
- AI prompts

## services/
Business logic layer.
- Input validation
- Scheduling and date calculations
- Availability checks
- Trainer allocation
- Reports aggregation
- Coordinates Models and AI

## ai/
Everything related to OpenAI.
- Prompt templates
- Client
- Recommendations
- Predictions

## templates/
All Jinja2 HTML templates.
Contains pages such as:
- dashboard.html
- trainers.html
- courses.html
- students.html
- batches.html
- attendance.html
- assessments.html
- reviews.html
- reports.html

## static/css
Stylesheets.

## static/js
Client-side JavaScript.
- Form validation
- Fetch API calls
- Dynamic UI interactions

## docs
Architecture, API, ER diagrams.

## tests
Unit and integration tests.

---

# Request Flow

Standard requests:

```
Browser
   ↓
Routes
   ↓
Services
   ↓
Models
   ↓
SQLite
```

AI requests (Planned):

```
Browser
 ↓
Routes
 ↓
Services
 ↓
AI
 ↓
OpenAI
```

---

# Getting Started

```bash
git clone https://github.com/<your-username>/ai-batch-planner.git
cd ai-batch-planner

python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt

python app.py
```

Visit http://127.0.0.1:5000

---

# Roadmap

- [x] Phase 1: CRUD modules (Trainers, Courses, Students, Batches)
- [x] Phase 2: Scheduling & Reports (Batch Sessions, Attendance, Assessments, Reports Dashboard)
- [x] Phase 2.5: Student Registration, Student Attendance, Reviews
- [ ] Phase 3: AI Planning & Recommendations (OpenAI Integration)
- [ ] Phase 4: Notifications & Deployment

---

# Future Enhancements

- PostgreSQL migration
- Docker containerization
- REST API
- Mobile App
- Multi-campus support
- Calendar Integration
- Email Notifications
- Role-based Authentication (Admin, Trainer, Student)
- OpenAI-powered Trainer Recommendations
- Automated batch scheduling with conflict detection

---

# Contributing

Fork the repository, create a feature branch, commit changes, and submit a Pull Request.

---

# License

MIT License

---

# Author

**Ezad, Buvanesh & Sankar**
