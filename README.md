# 🚀 AI-Powered Career Navigator
### Intelligent Skill-Gap Analysis, Placement Roadmap & ATS Resume Guidance Platform
**Final-Year Bachelor of Computer Applications (BCA) Capstone Project**  
*Built with Python Flask, SQLite, HTML5, CSS3, JavaScript, Material Tailwind CSS, Chart.js, and ReportLab*

---

## 🌟 Overview & Highlights
**AI-Powered Career Navigator** is a production-ready, full-stack career development platform engineered specifically for computer science and BCA undergraduate students. It addresses the industry-academia gap by mapping students' academic competencies to live tech roles, calculating transparent fit percentages, diagnosing missing skills, structuring learning roadmaps, tracking job applications, and generating ATS-compliant PDF resumes.

- **100% Transparent Rule-Based AI Engine:** Multi-criteria weighted Jaccard and proficiency alignment scoring that can be defended mathematically in an academic viva (no paid/black-box APIs).
- **Automated Skill-Gap Diagnosis:** Differentiates possessed skills from critical missing requirements with estimated preparation weeks and direct links to certified free courses.
- **ATS-Ready Resume Engine:** Generates clean, vector PDF resumes using Python ReportLab.
- **Interactive Technical Quizzes:** Timed 4-option MCQs with instant scoring, attempt history, and comprehensive technical explanations.
- **Role-Based Access Control:** Separate student workflows and administrative management panels.

---

## 🛠️ Technology Stack
| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.12, Flask 3.1, Werkzeug (PBKDF2/scrypt password hashing) |
| **Database** | SQLite 3 (16 Normalized Tables, ACID Compliant, Foreign Keys enforced) |
| **PDF Generation** | ReportLab 5.0 (Vector flowables, ATS compliant) |
| **Frontend UI** | HTML5, Vanilla CSS3, Material Tailwind CSS, FontAwesome 6 Icons |
| **Data Visualization**| Chart.js 4.4 (Interactive Doughnut, Bar, and Radar charts) |
| **Testing** | Python `unittest` framework (10 comprehensive automated test suites) |

---

## 💻 MacBook Terminal Commands: Quick Setup & Run

Open your **Terminal** app on your Mac and execute the following sequential commands:

### 1. Navigate to Project Directory
```bash
cd /Users/admin/Desktop/5_project
```

### 2. Create and Activate Python Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run Automated Test Suite (Optional Verification)
```bash
python3 tests_runner.py
```
*(All 10 test cases will execute and verify with status `OK`).*

### 5. Launch the Application
```bash
python3 app.py
```

### 6. Access the Application in Your Browser
Open Safari or Google Chrome and navigate to:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🔑 Pre-Seeded Evaluation Accounts

The database automatically initializes and populates rich academic demo data upon startup. You can also use the **1-Click Demo Buttons** on the Login page:

| Account Type | Email Address | Password | Role / Access Level |
| :--- | :--- | :--- | :--- |
| **Demo Student** | `student@college.edu` | `Student@123` | **Aarav Sharma** (Final-Year BCA, pre-populated skills, roadmap progress, applications, and resume) |
| **System Admin** | `admin@career.nav` | `Admin@123` | **Full Administrative Access** (Manage users, careers, master skills, and job postings) |

---

## 📂 Project Directory Structure
```
5_project/
├── app.py                      # Main Flask application entrypoint & routing logic
├── config.py                   # Central configuration & database file paths
├── database.py                 # SQLite connection manager, g context & queries
├── models.py                   # 16-table relational schema & table initializers
├── requirements.txt            # Python package dependencies (Flask, ReportLab)
├── tests_runner.py             # 10 automated unit & integration test suites
├── services/
│   ├── __init__.py
│   ├── recommendation.py       # Transparent rule-based career match & skill gap engine
│   ├── resume_pdf.py           # ReportLab ATS-compliant vector PDF generator
│   └── seeder.py               # Auto-seeder with realistic careers, jobs, and questions
├── static/
│   ├── css/
│   │   └── style.css           # Custom design system: dark navy/purple cosmic glow, teal accents
│   └── js/
│       ├── main.js             # UI controls, mobile drawer, dynamic resume form builder
│       └── charts.js           # Chart.js initializers for skills & proficiency charts
├── templates/
│   ├── base.html               # Master layout with responsive sidebar, navbar & flash messages
│   ├── landing.html            # High-converting landing page with live metrics & algorithm spotlight
│   ├── auth/
│   │   ├── login.html          # Sign-in page with 1-click evaluation login buttons
│   │   └── register.html       # Student registration with degree & career aspirations
│   ├── dashboard/
│   │   └── index.html          # Comprehensive student dashboard with KPI cards & Chart.js
│   ├── profile/
│   │   └── index.html          # Student profile view, academic attributes & skills manager
│   ├── careers/
│   │   ├── index.html          # Career exploration directory with live match percentages
│   │   └── detail.html         # In-depth career guide with required competencies & milestones
│   ├── skill_gap/
│   │   └── index.html          # Interactive side-by-side skill gap comparison & courses
│   ├── roadmaps/
│   │   ├── index.html          # Learning roadmaps overview with completion bars
│   │   └── view.html           # Phased milestone curriculum with completion checkboxes
│   ├── jobs/
│   │   ├── index.html          # Job & internship board with search and filters
│   │   └── detail.html         # Job details with skill alignment audit & apply action
│   ├── applications/
│   │   └── index.html          # Job application pipeline tracker with status updates & notes
│   ├── resume/
│   │   └── index.html          # Dynamic resume builder with instant ReportLab PDF export
│   ├── interview/
│   │   ├── index.html          # Interview preparation vault with expandable Q&A accordions
│   │   ├── quiz.html           # Interactive timed 4-option technical assessment
│   │   └── quiz_result.html    # Graded scorecard with question-by-question technical explanations
│   ├── admin/
│   │   ├── index.html          # Administrative dashboard with system metrics
│   │   ├── users.html          # User account management & role toggling
│   │   ├── careers.html        # Career track creation & deletion
│   │   ├── jobs.html           # Job listing creator & manager
│   │   └── skills.html         # Master skills taxonomy library manager
│   └── errors/
│       ├── 404.html            # Custom Page Not Found error page
│       └── 500.html            # Custom Server Encounter error page
└── documentation/
    ├── PROJECT_SYNOPSIS.md     # Official academic project synopsis
    ├── DATABASE_SCHEMA.md      # Detailed ER diagram & table specifications
    └── VIVA_PRESENTATION_GUIDE.md # Viva Voce Q&A defense guide for college presentation
```

---

## 🧮 How the AI Recommendation Algorithm Works
Unlike proprietary APIs that act as black boxes, the Career Navigator recommendation engine uses a **Multi-Criteria Weighted Jaccard & Proficiency Formulation**:

1. **Skill Importance Weight ($W_s$):**
   - Required Skills: $1.0$
   - Recommended Skills: $0.7$
   - Bonus Skills: $0.4$

2. **User Proficiency Multiplier ($P_s$):**
   - Beginner: $0.60$
   - Intermediate: $0.85$
   - Advanced: $1.00$

3. **Composite Scoring:**
   $$\text{Skill Match} = \frac{\sum_{s \in (U \cap C)} W_s \times P_s}{\sum_{s \in C} W_s} \times 100$$
   $$\text{Fit Score} = 0.75 \times \text{Skill Match} + 0.25 \times \text{Interest Overlap}$$

---

## 🎓 Academic Documentation Included
Comprehensive academic project documentation is generated directly in the `documentation/` folder:
- **`documentation/PROJECT_SYNOPSIS.md`**: Problem statement, objectives, scope, methodology, and software requirements.
- **`documentation/DATABASE_SCHEMA.md`**: Complete ER diagrams and data dictionary for all 16 tables.
- **`documentation/VIVA_PRESENTATION_GUIDE.md`**: 60-second elevator pitch, algorithm defense, limitations, future scope, and anticipated examiner questions with winning answers.

---

## 📄 License & Credits
Developed as an open-source Final-Year Bachelor of Computer Applications (BCA) capstone project (2025–2026 Batch).
Licensed under the MIT License.
