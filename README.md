
# 🤖 AI Batch Planner

> **AI-powered Training Institute Management Platform**

AI Batch Planner is a full-stack Training Institute Management System built with **Flask**, **SQLite3**, **HTML5**, **CSS3**, **JavaScript**, and **Groq API (Llama 3.3 70B)**. It helps training institutes manage trainers, students, courses, batches, attendance, assessments, reviews, scheduling, reporting, and hybrid AI-assisted batch planning.

---

# Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Technology Stack](#technology-stack)
4. [Architecture](#architecture)
5. [Project Structure](#project-structure)
6. [Folder Responsibilities](#folder-responsibilities)
7. [Request Flow](#request-flow)
8. [Getting Started](#getting-started)
9. [Roadmap](#roadmap)
10. [Future Enhancements](#future-enhancements)
11. [Contributing](#contributing)
12. [License](#license)
13. [Authors](#authors)

---

# Features

## 🤖 Hybrid AI Recommendation Engine
- **Course-Based Recommendations** (`/api/recommendations/course/<course_id>`):
  - Searches up to 52 weeks ahead for the earliest feasible start date across 4 standard daily slots.
  - Automatically filters active trainers based on skill alignment with course technology stack.
  - Checks trainer schedule conflicts to recommend available slots and trainers.
- **Trainer-Based Recommendations** (`/api/recommendations/trainer/<trainer_id>`):
  - Evaluates trainer availability across 4 standard daily slots against all matching courses.
  - Returns start dates, end dates, and feasible courses per slot.
- **Groq LLM Integration**:
  - Uses `llama-3.3-70b-versatile` via Groq API to format rule-based schedule outputs into professional, natural-language batch planning advice.
  - Includes a zero-breakage rule-based fallback generator if the API key is unconfigured or network requests fail.
- **Dynamic Batch Form Integration**:
  - Automatically fetches and displays real-time AI recommendations when selecting a course or trainer on the Batch Creation page (`templates/batch_form.html`, `static/js/batch.js`).

---

## ✅ Administration & Dashboard
- Live dashboard with real-time statistics (total trainers, courses, batches, enrolled students).
- Quick-access activity panels showing recently added trainers, courses, and batches.

---

## ✅ Trainer Management
- Trainer CRUD (Create, Read, Update, Delete).
- Multi-select skills alignment, qualifications, experience years, joining date, and status (Active/Inactive).
- Trainer Detail Page with workload summary and active batch assignments.
- Trainer Search & Filter (by keyword, status).
- **Trainer Availability Management**:
  - Log trainer availability by date (`Available`, `Leave`, `Training`).
- **Calendar Events (Public Holidays)**:
  - Manage institute public holidays used by the scheduler to skip non-working days.
- **Audit Logging**:
  - Administrative trainer changes logged to `trainer_audit.log`.

---

## ✅ Course Management
- Course CRUD (Create, Read, Update, Delete).
- Track course name, duration (hours & days), technology stack, and active status.
- Course statistics and active course filtering for batch allocation.

---

## ✅ Student Management & Registration
- Student CRUD (Create, Read, Update, Delete).
- Student registration and course enrollment system (`student_register`).
- **Automatic Status Management**:
  - Transitions from `registered` → `assigned` upon batch allocation.
  - Handles status logic: `registered`, `assigned`, `discontinued`, `break`, `completed`, `hold`.
- Automatic enrolled count updates on batches upon student assignment.

---

## ✅ Batch Management & Intelligent Scheduling
- Create, edit, and delete training batches with unique auto-generated codes (`BATCH-YYYY-XXX`).
- Assign course, trainer, capacity, mode (Online/Offline/Hybrid), and location.
- **Smart End Date & Project Submission Calculator**:
  - Auto-computes batch completion and project submission dates based on duration, slot type, weekends, and public holidays.
- **Trainer Skill Alignment & Conflict Validation**:
  - Verifies trainer skill qualification for course tech stack prior to batch creation.
  - Detects trainer schedule conflicts across overlapping batch time slots.
- **Automated Batch Sessions Generation**:
  - Auto-populates daily batch session entries with substitute trainer support and session status tracking (`Scheduled`, `Completed`, `Trainer Leave`, `Cancelled`).

---

## ✅ Attendance Management
- **Trainer Session Attendance**:
  - Track batch session statuses, mark trainer leave, and assign substitute trainers.
- **Student Attendance**:
  - Mark daily attendance (`Present`, `Absent`, `Late`) with student remarks.
  - Prevents future date attendance entries and generates batch attendance reports.

---

## ✅ Assessments & Reviews
- Create assessments per batch with custom maximum marks and schedules.
- Enter and validate student marks against maximum limits.
- Student, trainer, and batch review submission system.

---

## ✅ Analytics & Exportable Reports
- Monthly institute analytics dashboard with multi-criteria filters (year, month, course, batch, trainer).
- Summary cards: active batches, scheduled classes, completion rate, average attendance.
- Comprehensive breakdown tables for batches, trainers, and students.
- CSV report export capability.

---

# Technology Stack

| Layer | Technology |
|---|---|
| **Backend Framework** | Flask 3.1.3 (Python) |
| **Server / WSGI** | Uvicorn 0.51.0 |
| **Database** | SQLite3 (with foreign key enforcement) |
| **AI / LLM** | Groq API (`llama-3.3-70b-versatile`) + Rule-Based Feasibility Engine |
| **Frontend** | HTML5, Vanilla CSS3, JavaScript (ES6+ Fetch API) |
| **Utilities** | Python `holidays` library |
| **Testing** | Python `unittest` framework |

---

# Architecture

```text
               ┌────────────────────────┐
               │    Browser / Client    │
               └───────────┬────────────┘
                           │ HTTP / AJAX
                           ▼
               ┌────────────────────────┐
               │ Flask Routes & APIs    │
               └───────────┬────────────┘
                           │
             ┌─────────────┴─────────────┐
             ▼                           ▼
   ┌───────────────────┐       ┌───────────────────┐
   │ Business Services │       │  Groq LLM Service │
   └─────────┬─────────┘       └─────────┬─────────┘
             │                           │
   ┌─────────┴─────────┐                 ▼
   ▼                   ▼         ┌─────────────────┐
┌────────┐   ┌─────────────────┐ │ Groq Cloud API  │
│ Models │   │ Rule Engine     │ │ (Llama 3.3 70B) │
└───┬────┘   │ (Sched Feasib.) │ └─────────────────┘
    │        └─────────────────┘
    ▼
┌────────┐
│ SQLite │
└────────┘
```

---

# Project Structure

```text
ai-batch-planner/
│
├── app.py                         # Flask entrypoint & dashboard routes
├── requirements.txt               # Dependencies (Flask, Groq, Uvicorn, Holidays)
├── README.md                      # Project documentation
├── .env                           # Environment variables (GROQ_API_KEY, GROQ_MODEL)
├── .env.example                   # Sample environment config
├── .gitignore                     # Git exclusions
├── trainer_audit.log              # Administrative action audit log
├── database.db / batch_planner.db # SQLite database
│
├── database/                      # Database connection & migrations
│   ├── db.py                      # Connection helper & schema initialization
│   └── schema.sql                 # SQL tables & triggers DDL
│
├── models/                        # SQL Data Access Layer
│   ├── trainer.py                 # Trainer & availability queries
│   ├── course.py                  # Course queries
│   ├── student.py                 # Student queries
│   ├── student_register.py        # Student course enrollment queries
│   ├── batch.py                   # Batch & session queries
│   ├── student_attendance.py      # Student attendance queries
│   ├── assessment.py              # Assessment & marks queries
│   └── review.py                  # Review queries
│
├── routes/                        # Flask Blueprints (Controllers)
│   ├── trainer_routes.py          # Trainer endpoints
│   ├── course_routes.py           # Course endpoints
│   ├── student_routes.py          # Student endpoints
│   ├── batch_routes.py            # Batch & AI recommendation API endpoints
│   ├── attendance_routes.py       # Trainer session attendance endpoints
│   ├── student_attendance_routes.py # Student attendance endpoints
│   ├── assessment_routes.py       # Assessment endpoints
│   ├── review_routes.py           # Review endpoints
│   └── report_routes.py           # Analytics & CSV export endpoints
│
├── services/                      # Business Logic Layer
│   ├── ai_recommendation_service.py # Rule-based schedule feasibility engine
│   ├── groq_service.py            # Groq API client & fallback formatter
│   ├── trainer_service.py         # Trainer management logic
│   ├── course_service.py          # Course logic
│   ├── student_service.py         # Student logic
│   ├── student_register_service.py# Student enrollment logic
│   ├── batch_service.py           # Batch scheduling & date calculation logic
│   ├── student_attendance_service.py # Student attendance logic
│   ├── assessment_service.py      # Assessment & grading logic
│   ├── review_service.py          # Review processing logic
│   └── report_service.py          # Reporting & statistics logic
│
├── templates/                     # Jinja2 HTML Templates
│   ├── base.html                  # Core layout template
│   ├── index.html                 # Dashboard page
│   ├── trainers.html              # Trainer list
│   ├── trainer_form.html          # Trainer creation form
│   ├── edit_trainer.html          # Trainer edit form
│   ├── trainer_details.html       # Trainer profile view
│   ├── trainer_availability.html  # Trainer schedule management
│   ├── courses.html               # Course catalog
│   ├── course_form.html           # Course create/edit form
│   ├── students.html              # Student list
│   ├── student_form.html          # Student create/edit form
│   ├── register_form.html         # Course enrollment form
│   ├── registrations.html         # Enrollments management
│   ├── batches.html               # Batch list & filter view
│   ├── batch_form.html            # Batch creation form with AI recommendations
│   ├── batch_details.html         # Batch management & session logs
│   ├── attendance.html            # Trainer session calendar
│   ├── attendance_dashboard.html  # Student attendance portal
│   ├── attendance_mark.html       # Attendance entry form
│   ├── attendance_batch_report.html # Batch attendance report
│   ├── assessments.html           # Assessment list
│   ├── assessment_form.html       # Assessment creation form
│   ├── assessment_marks.html      # Marks entry form
│   ├── assessment_batch_report.html # Assessment results summary
│   ├── reviews.html               # Reviews dashboard
│   ├── review_form.html           # Review entry form
│   └── reports.html               # Analytics & CSV download dashboard
│
├── static/                        # Static Assets
│   ├── css/                       # Custom styles
│   └── js/                        # JavaScript (batch.js for dynamic AI fetch)
│
├── docs/                          # Architecture & design documentation
└── tests/                         # Automated Unit & Integration Tests
    ├── test_batch.py              # Batch, session & AI recommendation tests
    └── test_student_register.py   # Registration workflow tests
```

---

# Folder Responsibilities

## `app.py`
Application launcher. Initializes database schemas, registers Flask blueprints, and serves the dashboard root route (`/`).

## `database/`
Database configuration (`db.py`) handling SQLite connections, PRAGMA foreign key constraints, and session migrations.

## `models/`
Data access tier executing SQL queries against SQLite. Contains data access methods with zero HTML or UI code.

## `routes/`
Controller tier handling HTTP requests, route parameters, rendering Jinja2 templates, and exposing JSON REST endpoints (including `/api/recommendations/*`).

## `services/`
Core business domain logic:
- `ai_recommendation_service.py`: Computes slot availability, date windows, trainer skill match, and schedule feasibility across 52 weeks.
- `groq_service.py`: Interfaces with Groq REST API (`llama-3.3-70b-versatile`) to generate natural language advice.
- `batch_service.py`: End date calculations, holiday skipping, session creation, and workload checks.

## `templates/` & `static/`
User interface templates and client JavaScript interactions.

## `tests/`
Automated test suite ensuring system integrity across registration flows, batch scheduling, and AI recommendation endpoints.

---

# Request Flow

### Hybrid AI Recommendation Request Flow:

```text
Browser (batch_form.html select course/trainer)
    │
    │ AJAX Fetch GET /api/recommendations/course/<id>
    ▼
batch_routes.py (@batch_bp.route)
    │
    ▼
AIRecommendationService.get_course_recommendations()
    │
    ├─► BatchService / TrainerService (Filter skills & check 52-week slot conflicts)
    │
    ▼
GroqService.generate_recommendation(prompt, structured_data)
    │
    ├─► Groq Cloud API (Llama 3.3 70B)  [or Rule-Based Fallback Formatter]
    │
    ▼
Returns JSON response -> Displayed in UI container via batch.js
```

---

# Getting Started

### 1. Prerequisites
- Python 3.9+
- Groq API Key (Optional; fallback rule engine will operate if omitted)

### 2. Clone & Setup Environment

```bash
git clone https://github.com/orion-stardust/ai-batch-planner.git
cd ai-batch-planner

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and insert your Groq API key:

```bash
cp .env.example .env
```

`.env` configuration:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

### 4. Run Application

```bash
python app.py
```

Open your browser and visit: `http://127.0.0.1:5000`

### 5. Run Unit Tests

Execute the automated test suite to verify project functionality:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

# Roadmap

- [x] **Phase 1**: CRUD modules (Trainers, Courses, Students, Batches)
- [x] **Phase 2**: Scheduling & Reports (Batch Sessions, Attendance, Assessments, Analytics Dashboard)
- [x] **Phase 2.5**: Student Registration, Student Attendance, Reviews
- [x] **Phase 3**: Hybrid AI Planning & Recommendation Engine (Groq Llama 3.3 70B + Rule Engine)
- [ ] **Phase 4**: Role-based Authentication & Production Deployment

---

# Future Enhancements

- PostgreSQL database migration
- Docker containerization & CI/CD deployment pipeline
- Role-based access control (Admin, Trainer, Student portals)
- Email & WhatsApp automated batch notifications
- Google Calendar / Outlook integration for trainers

---

# Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

# License

Distributed under the MIT License.

---

# Authors

**Ezad, Buvanesh & Sankar**

