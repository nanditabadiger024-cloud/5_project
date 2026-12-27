"""
AI-Powered Career Navigator - Main Flask Application
Final-Year BCA Project
"""

import os
import json
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, g, send_file, jsonify, abort
)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from database import get_db, close_db, query_db, execute_db
from models import init_db
from services.seeder import seed_database
from services.recommendation import (
    get_career_recommendations, analyze_skill_gap, get_user_skill_stats
)
from services.resume_pdf import generate_resume_pdf

app = Flask(__name__)
app.config.from_object(Config)

# Register teardown
app.teardown_appcontext(close_db)

# -------------------------------------------------------------
# AUTO-INITIALIZE AND SEED DATABASE
# -------------------------------------------------------------
with app.app_context():
    init_db()
    seed_database()

# -------------------------------------------------------------
# AUTHENTICATION DECORATORS & HELPERS
# -------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please sign in to access this feature.", "warning")
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please sign in first.", "warning")
            return redirect(url_for('login', next=request.url))
        if session.get('role') != 'admin':
            flash("Administrator privileges required to access this page.", "danger")
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@app.before_request
def load_logged_in_user():
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        g.user = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)

@app.context_processor
def inject_global_data():
    """Injects common attributes like current user info and site metadata."""
    unread_jobs_count = 0
    if g.user:
        count_row = query_db("""
            SELECT COUNT(*) as count FROM jobs 
            WHERE id NOT IN (SELECT job_id FROM user_applications WHERE user_id = ?)
        """, (g.user['id'],), one=True)
        unread_jobs_count = count_row['count'] if count_row else 0

    return {
        'app_name': Config.APP_NAME,
        'current_user': g.user,
        'unread_jobs_count': unread_jobs_count
    }

# -------------------------------------------------------------
# PUBLIC ROUTES & AUTHENTICATION
# -------------------------------------------------------------
@app.route('/')
def index():
    if g.user:
        return redirect(url_for('dashboard'))
    
    # Showcase stats and featured careers on landing page
    careers = query_db("SELECT * FROM careers LIMIT 6")
    stats = {
        'careers_count': query_db("SELECT COUNT(*) as cnt FROM careers", one=True)['cnt'],
        'skills_count': query_db("SELECT COUNT(*) as cnt FROM skills_master", one=True)['cnt'],
        'jobs_count': query_db("SELECT COUNT(*) as cnt FROM jobs", one=True)['cnt'],
        'questions_count': query_db("SELECT COUNT(*) as cnt FROM interview_questions", one=True)['cnt']
    }
    return render_template('landing.html', careers=careers, stats=stats)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if g.user:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        degree = request.form.get('degree', 'Bachelor of Computer Applications (BCA)').strip()
        career_goal = request.form.get('career_goal', 'Full Stack Web Developer').strip()

        # Validation
        if not name or not email or not password:
            flash("All mandatory fields must be filled out.", "danger")
            return render_template('auth/register.html')

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('auth/register.html')

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template('auth/register.html')

        existing_user = query_db("SELECT id FROM users WHERE email = ?", (email,), one=True)
        if existing_user:
            flash("An account with this email address already exists.", "warning")
            return render_template('auth/register.html')

        # Create user
        pwd_hash = generate_password_hash(password)
        user_id, _ = execute_db(
            "INSERT INTO users (name, email, password_hash, role, avatar_color) VALUES (?, ?, ?, 'student', 'purple')",
            (name, email, pwd_hash)
        )

        # Create student profile
        execute_db("""
            INSERT INTO profiles (user_id, degree, career_goal, headline)
            VALUES (?, ?, ?, ?)
        """, (user_id, degree, career_goal, f"{degree} Student & Aspiring {career_goal}"))

        # Initialize default empty resume template
        execute_db("""
            INSERT INTO resumes (user_id, full_name, email, phone, location, summary, education_json, experience_json, projects_json, skills_json, certifications_json)
            VALUES (?, ?, ?, '', 'Bengaluru, India', '', '[]', '[]', '[]', '[]', '[]')
        """, (user_id, name, email))

        flash("Registration successful! You can now log in.", "success")
        return redirect(url_for('login'))

    return render_template('auth/register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if g.user:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = query_db("SELECT * FROM users WHERE email = ?", (email,), one=True)

        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            session['role'] = user['role']

            flash(f"Welcome back, {user['name']}!", "success")
            next_url = request.args.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password. Please try again.", "danger")

    return render_template('auth/login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been signed out successfully.", "info")
    return redirect(url_for('login'))

# -------------------------------------------------------------
# STUDENT DASHBOARD
# -------------------------------------------------------------
@app.route('/dashboard')
@login_required
def dashboard():
    user_id = g.user['id']
    profile = query_db("SELECT * FROM profiles WHERE user_id = ?", (user_id,), one=True)
    if not profile:
        execute_db("INSERT INTO profiles (user_id) VALUES (?)", (user_id,))
        profile = query_db("SELECT * FROM profiles WHERE user_id = ?", (user_id,), one=True)

    # 1. Career recommendations
    recommendations = get_career_recommendations(user_id)
    top_recommendation = recommendations[0] if recommendations else None

    # 2. Skill statistics
    skill_stats = get_user_skill_stats(user_id)

    # 3. Application tracker counts
    app_counts_raw = query_db("""
        SELECT status, COUNT(*) as count 
        FROM user_applications 
        WHERE user_id = ? 
        GROUP BY status
    """, (user_id,))
    app_counts = {row['status']: row['count'] for row in app_counts_raw}

    # 4. Roadmap milestones progress
    total_milestones_row = query_db("SELECT COUNT(*) as cnt FROM roadmap_milestones", one=True)
    completed_milestones_row = query_db("SELECT COUNT(*) as cnt FROM user_roadmap_progress WHERE user_id = ? AND is_completed = 1", (user_id,), one=True)
    milestones_total = total_milestones_row['cnt'] if total_milestones_row else 1
    milestones_completed = completed_milestones_row['cnt'] if completed_milestones_row else 0
    roadmap_percent = round((milestones_completed / max(milestones_total, 1)) * 100, 1)

    # 5. Recent applications
    recent_apps = query_db("""
        SELECT ua.*, j.title as job_title, j.company, j.location, j.job_type
        FROM user_applications ua
        JOIN jobs j ON ua.job_id = j.id
        WHERE ua.user_id = ?
        ORDER BY ua.updated_at DESC
        LIMIT 4
    """, (user_id,))

    # 6. Latest quiz scores
    recent_quizzes = query_db("""
        SELECT uqa.*, ic.name as category_name
        FROM user_quiz_attempts uqa
        JOIN interview_categories ic ON uqa.category_id = ic.id
        WHERE uqa.user_id = ?
        ORDER BY uqa.attempted_at DESC
        LIMIT 3
    """, (user_id,))

    return render_template(
        'dashboard/index.html',
        profile=profile,
        top_recommendation=top_recommendation,
        recommendations=recommendations[:3],
        skill_stats=skill_stats,
        app_counts=app_counts,
        roadmap_percent=roadmap_percent,
        milestones_completed=milestones_completed,
        milestones_total=milestones_total,
        recent_apps=recent_apps,
        recent_quizzes=recent_quizzes
    )

# -------------------------------------------------------------
# STUDENT PROFILE & SKILLS MANAGEMENT
# -------------------------------------------------------------
@app.route('/profile')
@login_required
def profile_view():
    user_id = g.user['id']
    profile = query_db("SELECT * FROM profiles WHERE user_id = ?", (user_id,), one=True)
    user_skills = query_db("""
        SELECT us.id as user_skill_id, us.proficiency_level, sm.id as skill_id, sm.name, sm.category
        FROM user_skills us
        JOIN skills_master sm ON us.skill_id = sm.id
        WHERE us.user_id = ?
        ORDER BY sm.category, sm.name
    """, (user_id,))

    all_master_skills = query_db("SELECT * FROM skills_master ORDER BY category, name")

    # Group master skills by category for neat modal selector
    skills_by_category = {}
    for s in all_master_skills:
        skills_by_category.setdefault(s['category'], []).append(s)

    return render_template(
        'profile/index.html',
        profile=profile,
        user_skills=user_skills,
        skills_by_category=skills_by_category
    )

@app.route('/profile/update', methods=['POST'])
@login_required
def profile_update():
    user_id = g.user['id']
    headline = request.form.get('headline', '').strip()
    degree = request.form.get('degree', '').strip()
    college = request.form.get('college', '').strip()
    graduation_year = request.form.get('graduation_year', 2026, type=int)
    cgpa = request.form.get('cgpa', 8.0, type=float)
    career_goal = request.form.get('career_goal', '').strip()
    bio = request.form.get('bio', '').strip()
    interests = request.form.get('interests', '').strip()
    preferred_location = request.form.get('preferred_location', '').strip()
    github_url = request.form.get('github_url', '').strip()
    linkedin_url = request.form.get('linkedin_url', '').strip()
    portfolio_url = request.form.get('portfolio_url', '').strip()

    execute_db("""
        UPDATE profiles SET
            headline = ?, degree = ?, college = ?, graduation_year = ?, cgpa = ?,
            career_goal = ?, bio = ?, interests = ?, preferred_location = ?,
            github_url = ?, linkedin_url = ?, portfolio_url = ?, updated_at = CURRENT_TIMESTAMP
        WHERE user_id = ?
    """, (
        headline, degree, college, graduation_year, cgpa,
        career_goal, bio, interests, preferred_location,
        github_url, linkedin_url, portfolio_url, user_id
    ))

    # Also update user name if passed
    name = request.form.get('name', '').strip()
    if name:
        execute_db("UPDATE users SET name = ? WHERE id = ?", (name, user_id))

    flash("Profile updated successfully!", "success")
    return redirect(url_for('profile_view'))

@app.route('/profile/skills/add', methods=['POST'])
@login_required
def add_user_skill():
    user_id = g.user['id']
    skill_id = request.form.get('skill_id', type=int)
    custom_skill = request.form.get('custom_skill', '').strip()
    category = request.form.get('category', 'Programming').strip()
    proficiency = request.form.get('proficiency_level', 'Intermediate').strip()

    # If custom skill entered
    if not skill_id and custom_skill:
        # Check if exists in skills_master
        existing = query_db("SELECT id FROM skills_master WHERE LOWER(name) = LOWER(?)", (custom_skill,), one=True)
        if existing:
            skill_id = existing['id']
        else:
            skill_id, _ = execute_db("INSERT INTO skills_master (name, category) VALUES (?, ?)", (custom_skill, category))

    if not skill_id:
        flash("Please select or enter a valid skill.", "warning")
        return redirect(url_for('profile_view'))

    # Check if already added
    exists = query_db("SELECT id FROM user_skills WHERE user_id = ? AND skill_id = ?", (user_id, skill_id), one=True)
    if exists:
        # Update proficiency
        execute_db("UPDATE user_skills SET proficiency_level = ? WHERE id = ?", (proficiency, exists['id']))
        flash("Skill proficiency updated!", "info")
    else:
        execute_db("INSERT INTO user_skills (user_id, skill_id, proficiency_level) VALUES (?, ?, ?)", (user_id, skill_id, proficiency))
        flash("New skill added to your profile!", "success")

    return redirect(url_for('profile_view'))

@app.route('/profile/skills/delete/<int:user_skill_id>', methods=['POST'])
@login_required
def delete_user_skill(user_skill_id):
    user_id = g.user['id']
    execute_db("DELETE FROM user_skills WHERE id = ? AND user_id = ?", (user_skill_id, user_id))
    flash("Skill removed from profile.", "info")
    return redirect(url_for('profile_view'))

# -------------------------------------------------------------
# CAREER RECOMMENDATIONS & EXPLORATION
# -------------------------------------------------------------
@app.route('/careers')
@login_required
def careers_list():
    user_id = g.user['id']
    category = request.args.get('category', '').strip()
    search = request.args.get('search', '').strip().lower()

    # Get user recommendations with computed match scores
    all_recs = get_career_recommendations(user_id)

    # Filter by category or search
    filtered_recs = []
    for r in all_recs:
        c = r['career']
        match_cat = (not category) or (c['category'].lower() == category.lower())
        match_search = (not search) or (search in c['title'].lower() or search in c['description'].lower())
        if match_cat and match_search:
            filtered_recs.append(r)

    categories = query_db("SELECT DISTINCT category FROM careers ORDER BY category")

    return render_template(
        'careers/index.html',
        recommendations=filtered_recs,
        categories=categories,
        current_cat=category,
        search_query=search
    )

@app.route('/careers/<slug>')
@login_required
def career_detail(slug):
    user_id = g.user['id']
    career = query_db("SELECT * FROM careers WHERE slug = ?", (slug,), one=True)
    if not career:
        abort(404)

    # Perform detailed skill-gap analysis for this specific career
    analysis = analyze_skill_gap(user_id, career['id'])

    # Get roadmap milestones
    milestones = query_db("""
        SELECT rm.*, COALESCE(urp.is_completed, 0) as is_completed
        FROM roadmap_milestones rm
        LEFT JOIN user_roadmap_progress urp ON rm.id = urp.milestone_id AND urp.user_id = ?
        WHERE rm.career_id = ?
        ORDER BY rm.step_number ASC
    """, (user_id, career['id']))

    # Get recommended courses
    courses = query_db("SELECT * FROM courses WHERE career_id = ? ORDER BY rating DESC", (career['id'],))

    # Relevant job openings
    jobs = query_db("""
        SELECT j.*, ua.status as app_status
        FROM jobs j
        LEFT JOIN user_applications ua ON j.id = ua.job_id AND ua.user_id = ?
        WHERE j.title LIKE ? OR j.skills_required LIKE ?
        LIMIT 4
    """, (user_id, f"%{career['category']}%", f"%{career['title']}%"))

    return render_template(
        'careers/detail.html',
        career=career,
        analysis=analysis,
        milestones=milestones,
        courses=courses,
        jobs=jobs
    )

# -------------------------------------------------------------
# SKILL-GAP ANALYSIS MODULE
# -------------------------------------------------------------
@app.route('/skill-gap')
@login_required
def skill_gap_dashboard():
    user_id = g.user['id']
    careers = query_db("SELECT id, title, slug, category FROM careers ORDER BY title ASC")
    
    # Selected career (defaults to user's highest recommended career or parameter)
    career_id = request.args.get('career_id', type=int)
    if not career_id:
        recs = get_career_recommendations(user_id)
        career_id = recs[0]['career']['id'] if recs else (careers[0]['id'] if careers else None)

    analysis = analyze_skill_gap(user_id, career_id) if career_id else None

    # Fetch courses matching the missing required skills
    missing_skill_names = [s['name'] for s in analysis['missing_required']] if analysis else []
    recommended_courses = []
    if missing_skill_names:
        placeholders = ','.join(['?'] * len(missing_skill_names))
        # Search courses that tag any missing skill
        course_query = f"""
            SELECT * FROM courses 
            WHERE career_id = ? OR skill_tag IN ({placeholders})
            ORDER BY rating DESC LIMIT 6
        """
        recommended_courses = query_db(course_query, [career_id] + missing_skill_names)

    return render_template(
        'skill_gap/index.html',
        careers=careers,
        selected_career_id=career_id,
        analysis=analysis,
        recommended_courses=recommended_courses
    )

# -------------------------------------------------------------
# PERSONALIZED LEARNING ROADMAPS
# -------------------------------------------------------------
@app.route('/roadmaps')
@login_required
def roadmaps_index():
    user_id = g.user['id']
    careers = query_db("SELECT * FROM careers ORDER BY id ASC")
    
    # Calculate progress percentage per career for this user
    career_roadmaps = []
    for c in careers:
        total = query_db("SELECT COUNT(*) as cnt FROM roadmap_milestones WHERE career_id = ?", (c['id'],), one=True)['cnt']
        completed = query_db("""
            SELECT COUNT(*) as cnt 
            FROM user_roadmap_progress urp
            JOIN roadmap_milestones rm ON urp.milestone_id = rm.id
            WHERE rm.career_id = ? AND urp.user_id = ? AND urp.is_completed = 1
        """, (c['id'], user_id), one=True)['cnt']
        
        pct = round((completed / max(total, 1)) * 100, 1) if total > 0 else 0
        career_roadmaps.append({
            'career': c,
            'total_milestones': total,
            'completed_milestones': completed,
            'progress_percent': pct
        })

    return render_template('roadmaps/index.html', career_roadmaps=career_roadmaps)

@app.route('/roadmaps/<slug>')
@login_required
def roadmap_view(slug):
    user_id = g.user['id']
    career = query_db("SELECT * FROM careers WHERE slug = ?", (slug,), one=True)
    if not career:
        abort(404)

    milestones = query_db("""
        SELECT rm.*, COALESCE(urp.is_completed, 0) as is_completed, urp.completed_at
        FROM roadmap_milestones rm
        LEFT JOIN user_roadmap_progress urp ON rm.id = urp.milestone_id AND urp.user_id = ?
        WHERE rm.career_id = ?
        ORDER BY rm.step_number ASC
    """, (user_id, career['id']))

    courses = query_db("SELECT * FROM courses WHERE career_id = ? ORDER BY rating DESC", (career['id'],))

    return render_template('roadmaps/view.html', career=career, milestones=milestones, courses=courses)

@app.route('/roadmaps/toggle/<int:milestone_id>', methods=['POST'])
@login_required
def toggle_milestone(milestone_id):
    user_id = g.user['id']
    existing = query_db("SELECT * FROM user_roadmap_progress WHERE user_id = ? AND milestone_id = ?", (user_id, milestone_id), one=True)
    
    if existing:
        new_val = 0 if existing['is_completed'] else 1
        execute_db("""
            UPDATE user_roadmap_progress 
            SET is_completed = ?, completed_at = CASE WHEN ? = 1 THEN CURRENT_TIMESTAMP ELSE NULL END
            WHERE id = ?
        """, (new_val, new_val, existing['id']))
        status_msg = "Milestone marked as complete! 🎉" if new_val == 1 else "Milestone marked as in-progress."
    else:
        execute_db("""
            INSERT INTO user_roadmap_progress (user_id, milestone_id, is_completed, completed_at)
            VALUES (?, ?, 1, CURRENT_TIMESTAMP)
        """, (user_id, milestone_id))
        status_msg = "Milestone marked as complete! 🎉"

    # Support JSON response for seamless AJAX calls or fallback to redirect
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
        return jsonify({'success': True, 'message': status_msg})

    flash(status_msg, "success")
    return redirect(request.referrer or url_for('roadmaps_index'))

# -------------------------------------------------------------
# JOB & INTERNSHIP MODULE
# -------------------------------------------------------------
@app.route('/jobs')
@login_required
def jobs_list():
    user_id = g.user['id']
    search = request.args.get('search', '').strip()
    job_type = request.args.get('type', '').strip()
    location = request.args.get('location', '').strip()

    sql = """
        SELECT j.*, ua.status as app_status, ua.id as application_id
        FROM jobs j
        LEFT JOIN user_applications ua ON j.id = ua.job_id AND ua.user_id = ?
        WHERE 1=1
    """
    args = [user_id]

    if search:
        sql += " AND (j.title LIKE ? OR j.company LIKE ? OR j.skills_required LIKE ?)"
        term = f"%{search}%"
        args.extend([term, term, term])

    if job_type:
        sql += " AND j.job_type = ?"
        args.append(job_type)

    if location:
        sql += " AND j.location LIKE ?"
        args.append(f"%{location}%")

    sql += " ORDER BY j.created_at DESC"
    jobs = query_db(sql, args)

    return render_template(
        'jobs/index.html',
        jobs=jobs,
        search=search,
        job_type=job_type,
        location=location
    )

@app.route('/jobs/<int:job_id>')
@login_required
def job_detail(job_id):
    user_id = g.user['id']
    job = query_db("""
        SELECT j.*, ua.status as app_status, ua.notes, ua.id as application_id
        FROM jobs j
        LEFT JOIN user_applications ua ON j.id = ua.job_id AND ua.user_id = ?
        WHERE j.id = ?
    """, (user_id, job_id), one=True)
    if not job:
        abort(404)

    # Check user skill match with job requirements
    user_skills = query_db("""
        SELECT sm.name FROM user_skills us
        JOIN skills_master sm ON us.skill_id = sm.id
        WHERE us.user_id = ?
    """, (user_id,))
    user_skill_names = set(s['name'].lower().strip() for s in user_skills)
    
    req_skills = [s.strip() for s in job['skills_required'].split(',') if s.strip()]
    matched = [s for s in req_skills if s.lower() in user_skill_names]
    missing = [s for s in req_skills if s.lower() not in user_skill_names]

    return render_template(
        'jobs/detail.html',
        job=job,
        matched_skills=matched,
        missing_skills=missing
    )

@app.route('/jobs/action/<int:job_id>', methods=['POST'])
@login_required
def job_action(job_id):
    user_id = g.user['id']
    action = request.form.get('action', 'Saved')  # Saved, Applied
    notes = request.form.get('notes', '').strip()

    existing = query_db("SELECT id, status FROM user_applications WHERE user_id = ? AND job_id = ?", (user_id, job_id), one=True)
    if existing:
        execute_db("""
            UPDATE user_applications 
            SET status = ?, notes = CASE WHEN ? != '' THEN ? ELSE notes END, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (action, notes, notes, existing['id']))
    else:
        execute_db("""
            INSERT INTO user_applications (user_id, job_id, status, notes)
            VALUES (?, ?, ?, ?)
        """, (user_id, job_id, action, notes))

    flash(f"Job marked as '{action}'!", "success")
    return redirect(request.referrer or url_for('jobs_list'))

# -------------------------------------------------------------
# APPLICATION TRACKER
# -------------------------------------------------------------
@app.route('/applications')
@login_required
def application_tracker():
    user_id = g.user['id']
    status_filter = request.args.get('status', '').strip()

    sql = """
        SELECT ua.*, j.title, j.company, j.location, j.job_type, j.salary_range, j.deadline
        FROM user_applications ua
        JOIN jobs j ON ua.job_id = j.id
        WHERE ua.user_id = ?
    """
    args = [user_id]

    if status_filter:
        sql += " AND ua.status = ?"
        args.append(status_filter)

    sql += " ORDER BY ua.updated_at DESC"
    applications = query_db(sql, args)

    counts_raw = query_db("""
        SELECT status, COUNT(*) as cnt
        FROM user_applications
        WHERE user_id = ?
        GROUP BY status
    """, (user_id,))
    counts = {r['status']: r['cnt'] for r in counts_raw}
    total_count = sum(counts.values())

    return render_template(
        'applications/index.html',
        applications=applications,
        counts=counts,
        total_count=total_count,
        current_status=status_filter
    )

@app.route('/applications/update/<int:app_id>', methods=['POST'])
@login_required
def update_application(app_id):
    user_id = g.user['id']
    new_status = request.form.get('status', 'Applied').strip()
    notes = request.form.get('notes', '').strip()

    execute_db("""
        UPDATE user_applications
        SET status = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND user_id = ?
    """, (new_status, notes, app_id, user_id))

    flash("Application status updated successfully!", "success")
    return redirect(url_for('application_tracker'))

@app.route('/applications/delete/<int:app_id>', methods=['POST'])
@login_required
def delete_application(app_id):
    user_id = g.user['id']
    execute_db("DELETE FROM user_applications WHERE id = ? AND user_id = ?", (app_id, user_id))
    flash("Application removed from tracker.", "info")
    return redirect(url_for('application_tracker'))

# -------------------------------------------------------------
# RESUME BUILDER & PDF EXPORT
# -------------------------------------------------------------
@app.route('/resume')
@login_required
def resume_builder():
    user_id = g.user['id']
    resume = query_db("SELECT * FROM resumes WHERE user_id = ?", (user_id,), one=True)
    if not resume:
        # Prepopulate with profile data
        profile = query_db("SELECT * FROM profiles WHERE user_id = ?", (user_id,), one=True)
        user_skills = query_db("""
            SELECT sm.name FROM user_skills us
            JOIN skills_master sm ON us.skill_id = sm.id
            WHERE us.user_id = ?
        """, (user_id,))
        skill_names = [s['name'] for s in user_skills]

        execute_db("""
            INSERT INTO resumes (
                user_id, full_name, email, phone, location, summary,
                education_json, experience_json, projects_json, skills_json, certifications_json
            ) VALUES (?, ?, ?, '', ?, ?, '[]', '[]', '[]', ?, '[]')
        """, (
            user_id, g.user['name'], g.user['email'],
            profile['preferred_location'] if profile else 'India',
            profile['bio'] if profile else '',
            json.dumps({"Core Skills": skill_names})
        ))
        resume = query_db("SELECT * FROM resumes WHERE user_id = ?", (user_id,), one=True)

    # Parse JSON fields safely for template
    resume_dict = dict(resume)
    for field in ['education_json', 'experience_json', 'projects_json', 'skills_json', 'certifications_json']:
        try:
            resume_dict[field.replace('_json', '')] = json.loads(resume_dict[field] or '[]')
        except Exception:
            resume_dict[field.replace('_json', '')] = []

    return render_template('resume/index.html', resume=resume_dict)

@app.route('/resume/save', methods=['POST'])
@login_required
def save_resume():
    user_id = g.user['id']
    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip()
    phone = request.form.get('phone', '').strip()
    location = request.form.get('location', '').strip()
    linkedin = request.form.get('linkedin', '').strip()
    github = request.form.get('github', '').strip()
    portfolio = request.form.get('portfolio', '').strip()
    summary = request.form.get('summary', '').strip()

    # Education JSON list
    degrees = request.form.getlist('edu_degree[]')
    institutions = request.form.getlist('edu_institution[]')
    years = request.form.getlist('edu_year[]')
    scores = request.form.getlist('edu_score[]')
    education = []
    for d, i, y, s in zip(degrees, institutions, years, scores):
        if d.strip() or i.strip():
            education.append({'degree': d.strip(), 'institution': i.strip(), 'year': y.strip(), 'score': s.strip()})

    # Experience JSON list
    roles = request.form.getlist('exp_role[]')
    companies = request.form.getlist('exp_company[]')
    durations = request.form.getlist('exp_duration[]')
    descs = request.form.getlist('exp_desc[]')
    experience = []
    for r, c, dur, desc in zip(roles, companies, durations, descs):
        if r.strip() or c.strip():
            experience.append({'role': r.strip(), 'company': c.strip(), 'duration': dur.strip(), 'description': desc.strip()})

    # Projects JSON list
    p_titles = request.form.getlist('proj_title[]')
    p_techs = request.form.getlist('proj_tech[]')
    p_dates = request.form.getlist('proj_date[]')
    p_descs = request.form.getlist('proj_desc[]')
    projects = []
    for t, te, dt, de in zip(p_titles, p_techs, p_dates, p_descs):
        if t.strip():
            projects.append({'title': t.strip(), 'tech_stack': te.strip(), 'date': dt.strip(), 'description': de.strip()})

    # Skills JSON
    skills_raw = request.form.get('skills_input', '').strip()
    skills_list = [s.strip() for s in skills_raw.split(',') if s.strip()]

    # Certifications
    certs_raw = request.form.get('certs_input', '').strip()
    certs_list = [c.strip() for c in certs_raw.split('\n') if c.strip()]

    execute_db("""
        UPDATE resumes SET
            full_name = ?, email = ?, phone = ?, location = ?,
            linkedin = ?, github = ?, portfolio = ?, summary = ?,
            education_json = ?, experience_json = ?, projects_json = ?,
            skills_json = ?, certifications_json = ?, updated_at = CURRENT_TIMESTAMP
        WHERE user_id = ?
    """, (
        full_name, email, phone, location,
        linkedin, github, portfolio, summary,
        json.dumps(education), json.dumps(experience), json.dumps(projects),
        json.dumps(skills_list), json.dumps(certs_list),
        user_id
    ))

    flash("Resume details saved successfully! You can download your PDF now.", "success")
    return redirect(url_for('resume_builder'))

@app.route('/resume/download-pdf')
@login_required
def download_resume_pdf():
    user_id = g.user['id']
    resume = query_db("SELECT * FROM resumes WHERE user_id = ?", (user_id,), one=True)
    if not resume:
        flash("Please save your resume details first.", "warning")
        return redirect(url_for('resume_builder'))

    resume_dict = dict(resume)
    for field in ['education_json', 'experience_json', 'projects_json', 'skills_json', 'certifications_json']:
        try:
            resume_dict[field.replace('_json', '')] = json.loads(resume_dict[field] or '[]')
        except Exception:
            resume_dict[field.replace('_json', '')] = []

    pdf_buffer = generate_resume_pdf(resume_dict)
    filename = f"Resume_{g.user['name'].replace(' ', '_')}.pdf"

    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )

# -------------------------------------------------------------
# INTERVIEW PREPARATION & QUIZZES
# -------------------------------------------------------------
@app.route('/interview')
@login_required
def interview_hub():
    categories = query_db("""
        SELECT ic.*, 
            (SELECT COUNT(*) FROM interview_questions WHERE category_id = ic.id) as question_count,
            (SELECT COUNT(*) FROM quiz_questions WHERE category_id = ic.id) as quiz_count
        FROM interview_categories ic
        ORDER BY ic.id ASC
    """)
    
    selected_slug = request.args.get('category', '').strip()
    if not selected_slug and categories:
        selected_slug = categories[0]['slug']

    active_category = query_db("SELECT * FROM interview_categories WHERE slug = ?", (selected_slug,), one=True)
    questions = []
    if active_category:
        questions = query_db("SELECT * FROM interview_questions WHERE category_id = ? ORDER BY id ASC", (active_category['id'],))

    # Past quiz attempts
    attempts = query_db("""
        SELECT uqa.*, ic.name as cat_name
        FROM user_quiz_attempts uqa
        JOIN interview_categories ic ON uqa.category_id = ic.id
        WHERE uqa.user_id = ?
        ORDER BY uqa.attempted_at DESC
        LIMIT 5
    """, (g.user['id'],))

    return render_template(
        'interview/index.html',
        categories=categories,
        active_category=active_category,
        questions=questions,
        attempts=attempts
    )

@app.route('/interview/quiz/<slug>', methods=['GET', 'POST'])
@login_required
def take_quiz(slug):
    category = query_db("SELECT * FROM interview_categories WHERE slug = ?", (slug,), one=True)
    if not category:
        abort(404)

    questions = query_db("SELECT * FROM quiz_questions WHERE category_id = ? ORDER BY id ASC", (category['id'],))
    if not questions:
        flash("No quiz questions currently available for this category.", "info")
        return redirect(url_for('interview_hub'))

    if request.method == 'POST':
        # Grade the quiz
        score = 0
        total = len(questions)
        results = []

        for q in questions:
            user_answer = request.form.get(f"q_{q['id']}", '').upper().strip()
            is_correct = (user_answer == q['correct_option'])
            if is_correct:
                score += 1
            results.append({
                'id': q['id'],
                'question': q['question'],
                'option_a': q['option_a'],
                'option_b': q['option_b'],
                'option_c': q['option_c'],
                'option_d': q['option_d'],
                'user_answer': user_answer,
                'correct_option': q['correct_option'],
                'is_correct': is_correct,
                'explanation': q['explanation']
            })

        percentage = round((score / total) * 100, 1)

        # Save score attempt
        execute_db("""
            INSERT INTO user_quiz_attempts (user_id, category_id, total_questions, correct_answers, score_percent)
            VALUES (?, ?, ?, ?, ?)
        """, (g.user['id'], category['id'], total, score, percentage))

        return render_template(
            'interview/quiz_result.html',
            category=category,
            total=total,
            score=score,
            percentage=percentage,
            results=results
        )

    return render_template('interview/quiz.html', category=category, questions=questions)

# -------------------------------------------------------------
# ADMIN PANEL (PROTECTED)
# -------------------------------------------------------------
@app.route('/admin')
@admin_required
def admin_dashboard():
    counts = {
        'users': query_db("SELECT COUNT(*) as c FROM users", one=True)['c'],
        'careers': query_db("SELECT COUNT(*) as c FROM careers", one=True)['c'],
        'skills': query_db("SELECT COUNT(*) as c FROM skills_master", one=True)['c'],
        'jobs': query_db("SELECT COUNT(*) as c FROM jobs", one=True)['c'],
        'courses': query_db("SELECT COUNT(*) as c FROM courses", one=True)['c'],
        'questions': query_db("SELECT COUNT(*) as c FROM interview_questions", one=True)['c'],
        'applications': query_db("SELECT COUNT(*) as c FROM user_applications", one=True)['c']
    }

    recent_users = query_db("SELECT * FROM users ORDER BY created_at DESC LIMIT 5")
    recent_jobs = query_db("SELECT * FROM jobs ORDER BY created_at DESC LIMIT 5")

    return render_template('admin/index.html', counts=counts, recent_users=recent_users, recent_jobs=recent_jobs)

@app.route('/admin/users')
@admin_required
def admin_users():
    users = query_db("""
        SELECT u.*, p.degree, p.career_goal,
            (SELECT COUNT(*) FROM user_skills WHERE user_id = u.id) as skill_count,
            (SELECT COUNT(*) FROM user_applications WHERE user_id = u.id) as app_count
        FROM users u
        LEFT JOIN profiles p ON u.id = p.user_id
        ORDER BY u.id ASC
    """)
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/toggle-role/<int:user_id>', methods=['POST'])
@admin_required
def admin_toggle_user_role(user_id):
    if user_id == g.user['id']:
        flash("You cannot change your own admin role.", "warning")
        return redirect(url_for('admin_users'))

    user = query_db("SELECT role FROM users WHERE id = ?", (user_id,), one=True)
    if user:
        new_role = 'admin' if user['role'] == 'student' else 'student'
        execute_db("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
        flash(f"User role updated to '{new_role}'.", "success")

    return redirect(url_for('admin_users'))

@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    if user_id == g.user['id']:
        flash("You cannot delete your own account while logged in as administrator.", "warning")
        return redirect(url_for('admin_users'))

    execute_db("DELETE FROM users WHERE id = ?", (user_id,))
    flash("User and associated records deleted.", "info")
    return redirect(url_for('admin_users'))

@app.route('/admin/careers', methods=['GET', 'POST'])
@admin_required
def admin_careers():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        slug = request.form.get('slug', '').strip().lower().replace(' ', '-')
        category = request.form.get('category', '').strip()
        desc = request.form.get('description', '').strip()
        salary = request.form.get('avg_salary_inr', '').strip()
        demand = request.form.get('demand_level', 'High').strip()
        exp = request.form.get('experience_level', 'Entry-Level').strip()
        env = request.form.get('work_environment', 'Hybrid').strip()
        icon = request.form.get('icon', 'fas fa-laptop-code').strip()

        if title and desc:
            execute_db("""
                INSERT INTO careers (title, slug, category, description, avg_salary_inr, demand_level, experience_level, work_environment, icon)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, slug, category, desc, salary, demand, exp, env, icon))
            flash(f"Career track '{title}' added successfully!", "success")
        return redirect(url_for('admin_careers'))

    careers = query_db("""
        SELECT c.*, 
            (SELECT COUNT(*) FROM career_skills WHERE career_id = c.id) as skill_count,
            (SELECT COUNT(*) FROM roadmap_milestones WHERE career_id = c.id) as milestone_count
        FROM careers c
        ORDER BY c.id ASC
    """)
    return render_template('admin/careers.html', careers=careers)

@app.route('/admin/careers/delete/<int:career_id>', methods=['POST'])
@admin_required
def admin_delete_career(career_id):
    execute_db("DELETE FROM careers WHERE id = ?", (career_id,))
    flash("Career track removed.", "info")
    return redirect(url_for('admin_careers'))

@app.route('/admin/jobs', methods=['GET', 'POST'])
@admin_required
def admin_jobs():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        company = request.form.get('company', '').strip()
        location = request.form.get('location', '').strip()
        job_type = request.form.get('job_type', 'Full-time').strip()
        exp = request.form.get('experience_req', 'Fresher').strip()
        salary = request.form.get('salary_range', '').strip()
        desc = request.form.get('description', '').strip()
        skills = request.form.get('skills_required', '').strip()
        deadline = request.form.get('deadline', '').strip()

        if title and company:
            execute_db("""
                INSERT INTO jobs (title, company, location, job_type, experience_req, salary_range, description, skills_required, deadline)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, company, location, job_type, exp, salary, desc, skills, deadline))
            flash(f"Job posting '{title}' added!", "success")
        return redirect(url_for('admin_jobs'))

    jobs = query_db("""
        SELECT j.*, (SELECT COUNT(*) FROM user_applications WHERE job_id = j.id) as applicant_count
        FROM jobs j
        ORDER BY j.created_at DESC
    """)
    return render_template('admin/jobs.html', jobs=jobs)

@app.route('/admin/jobs/delete/<int:job_id>', methods=['POST'])
@admin_required
def admin_delete_job(job_id):
    execute_db("DELETE FROM jobs WHERE id = ?", (job_id,))
    flash("Job posting deleted.", "info")
    return redirect(url_for('admin_jobs'))

@app.route('/admin/skills', methods=['GET', 'POST'])
@admin_required
def admin_skills():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category = request.form.get('category', 'Programming').strip()
        if name:
            try:
                execute_db("INSERT INTO skills_master (name, category) VALUES (?, ?)", (name, category))
                flash(f"Skill '{name}' added to master library!", "success")
            except Exception:
                flash(f"Skill '{name}' already exists.", "warning")
        return redirect(url_for('admin_skills'))

    skills = query_db("""
        SELECT sm.*, (SELECT COUNT(*) FROM user_skills WHERE skill_id = sm.id) as user_count
        FROM skills_master sm
        ORDER BY sm.category, sm.name
    """)
    return render_template('admin/skills.html', skills=skills)

@app.route('/admin/skills/delete/<int:skill_id>', methods=['POST'])
@admin_required
def admin_delete_skill(skill_id):
    execute_db("DELETE FROM skills_master WHERE id = ?", (skill_id,))
    flash("Skill removed from master list.", "info")
    return redirect(url_for('admin_skills'))

# -------------------------------------------------------------
# ERROR HANDLERS
# -------------------------------------------------------------
@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('errors/500.html'), 500

if __name__ == '__main__':
    import socket
    port = int(os.environ.get('PORT', 5000))
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(('127.0.0.1', port))
        s.close()
    except OSError:
        if port == 5000:
            port = 5001

    print(f"Starting {Config.APP_NAME} on http://127.0.0.1:{port} ...")
    app.run(host='127.0.0.1', port=port, debug=True)
