import sqlite3
from config import Config

SCHEMA_SQL = """
-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT DEFAULT 'student',
    avatar_color TEXT DEFAULT 'indigo',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Profiles table
CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    headline TEXT DEFAULT 'Aspiring Computer Applications Graduate',
    degree TEXT DEFAULT 'Bachelor of Computer Applications (BCA)',
    college TEXT DEFAULT 'Department of Computer Science',
    graduation_year INTEGER DEFAULT 2026,
    cgpa REAL DEFAULT 8.5,
    career_goal TEXT DEFAULT 'Full Stack Web Developer',
    bio TEXT DEFAULT 'Passionate tech student keen on building innovative software solutions, mastering modern web frameworks, and solving algorithmic problems.',
    interests TEXT DEFAULT 'Web Development, Artificial Intelligence, Cloud Computing',
    preferred_location TEXT DEFAULT 'Bengaluru / Remote',
    github_url TEXT DEFAULT 'https://github.com/student',
    linkedin_url TEXT DEFAULT 'https://linkedin.com/in/student',
    portfolio_url TEXT DEFAULT 'https://myportfolio.dev',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- Master table of industry skills
CREATE TABLE IF NOT EXISTS skills_master (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL
);

-- User mapped skills
CREATE TABLE IF NOT EXISTS user_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    proficiency_level TEXT DEFAULT 'Intermediate', -- Beginner, Intermediate, Advanced
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, skill_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills_master (id) ON DELETE CASCADE
);

-- Careers table
CREATE TABLE IF NOT EXISTS careers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    avg_salary_inr TEXT NOT NULL,
    demand_level TEXT NOT NULL, -- Very High, High, Moderate
    experience_level TEXT NOT NULL,
    work_environment TEXT NOT NULL,
    icon TEXT DEFAULT 'fas fa-laptop-code',
    accent_color TEXT DEFAULT 'teal'
);

-- Career required skills with weights
CREATE TABLE IF NOT EXISTS career_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    career_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    importance TEXT DEFAULT 'Required', -- Required, Recommended, Bonus
    weight REAL DEFAULT 1.0,
    UNIQUE(career_id, skill_id),
    FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills_master (id) ON DELETE CASCADE
);

-- Curated high quality learning courses & resources
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    career_id INTEGER,
    title TEXT NOT NULL,
    platform TEXT NOT NULL,
    url TEXT NOT NULL,
    level TEXT DEFAULT 'Beginner',
    is_free INTEGER DEFAULT 1,
    duration TEXT NOT NULL,
    rating REAL DEFAULT 4.8,
    skill_tag TEXT NOT NULL,
    FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE SET NULL
);

-- Career roadmap milestones
CREATE TABLE IF NOT EXISTS roadmap_milestones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    career_id INTEGER NOT NULL,
    step_number INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    skills_to_learn TEXT NOT NULL,
    estimated_weeks INTEGER NOT NULL,
    project_idea TEXT NOT NULL,
    FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE CASCADE
);

-- User progress on roadmap milestones
CREATE TABLE IF NOT EXISTS user_roadmap_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    milestone_id INTEGER NOT NULL,
    is_completed INTEGER DEFAULT 0,
    completed_at TIMESTAMP,
    UNIQUE(user_id, milestone_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (milestone_id) REFERENCES roadmap_milestones (id) ON DELETE CASCADE
);

-- Jobs and internships
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT NOT NULL,
    job_type TEXT NOT NULL, -- Full-time, Internship, Remote
    experience_req TEXT NOT NULL,
    salary_range TEXT NOT NULL,
    description TEXT NOT NULL,
    skills_required TEXT NOT NULL,
    apply_link TEXT DEFAULT '#',
    deadline TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- User applied/saved jobs
CREATE TABLE IF NOT EXISTS user_applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    job_id INTEGER NOT NULL,
    status TEXT DEFAULT 'Saved', -- Saved, Applied, Interviewing, Offered, Rejected
    notes TEXT,
    applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, job_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs (id) ON DELETE CASCADE
);

-- Interview categories
CREATE TABLE IF NOT EXISTS interview_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    icon TEXT DEFAULT 'fas fa-code'
);

-- Technical & HR interview questions with detailed explanations
CREATE TABLE IF NOT EXISTS interview_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    difficulty TEXT DEFAULT 'Medium', -- Easy, Medium, Hard
    key_points TEXT,
    FOREIGN KEY (category_id) REFERENCES interview_categories (id) ON DELETE CASCADE
);

-- Quiz questions for interactive preparation
CREATE TABLE IF NOT EXISTS quiz_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    option_a TEXT NOT NULL,
    option_b TEXT NOT NULL,
    option_c TEXT NOT NULL,
    option_d TEXT NOT NULL,
    correct_option TEXT NOT NULL, -- A, B, C, D
    explanation TEXT NOT NULL,
    FOREIGN KEY (category_id) REFERENCES interview_categories (id) ON DELETE CASCADE
);

-- User quiz score attempts
CREATE TABLE IF NOT EXISTS user_quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    total_questions INTEGER NOT NULL,
    correct_answers INTEGER NOT NULL,
    score_percent REAL NOT NULL,
    attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES interview_categories (id) ON DELETE CASCADE
);

-- Resume data
CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    location TEXT NOT NULL,
    linkedin TEXT,
    github TEXT,
    portfolio TEXT,
    summary TEXT,
    education_json TEXT,
    experience_json TEXT,
    projects_json TEXT,
    skills_json TEXT,
    certifications_json TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
"""

def init_db(db_path=None):
    """Initializes the database schema."""
    target_path = db_path or Config.DATABASE
    conn = sqlite3.connect(target_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database schema successfully initialized.")
