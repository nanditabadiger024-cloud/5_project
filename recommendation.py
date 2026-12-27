"""
Recommendation & Skill-Gap Analysis Engine
Transparent, Rule-Based Career Matching Algorithm for Final-Year BCA Project.

Algorithm Explanation:
1. Skill Weighting:
   - Required skills have weight 1.0
   - Recommended skills have weight 0.7
   - Bonus skills have weight 0.4
2. Proficiency Scaling:
   - Beginner: 0.60
   - Intermediate: 0.85
   - Advanced: 1.00
3. Skill Alignment Score:
   Score_skill = (Sum of (Weight * Proficiency) for Matched Skills) / (Sum of Total Career Skill Weights) * 100
4. Interest Alignment Score:
   Calculates token & keyword overlap between user profile interests and career domain/tags.
5. Overall Fit Score:
   Score_total = (0.75 * Score_skill) + (0.25 * Score_interest)
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database import query_db

PROFICIENCY_WEIGHTS = {
    'Beginner': 0.60,
    'Intermediate': 0.85,
    'Advanced': 1.00
}

IMPORTANCE_WEIGHTS = {
    'Required': 1.0,
    'Recommended': 0.7,
    'Bonus': 0.4
}

def get_user_skills(user_id):
    """Retrieves all skills logged by a user with proficiency."""
    rows = query_db("""
        SELECT sm.id, sm.name, sm.category, us.proficiency_level
        FROM user_skills us
        JOIN skills_master sm ON us.skill_id = sm.id
        WHERE us.user_id = ?
    """, (user_id,))
    return {row['name'].lower().strip(): dict(row) for row in rows}

def get_user_profile(user_id):
    """Retrieves student profile interests and career goal."""
    row = query_db("SELECT * FROM profiles WHERE user_id = ?", (user_id,), one=True)
    return dict(row) if row else {}

def analyze_skill_gap(user_id, career_id):
    """
    Performs comprehensive skill-gap analysis between a user and a specific target career.
    Returns matched skills, missing skills, readiness score, and learning guidance.
    """
    user_skills_map = get_user_skills(user_id)
    profile = get_user_profile(user_id)
    
    # Fetch career information
    career = query_db("SELECT * FROM careers WHERE id = ?", (career_id,), one=True)
    if not career:
        return None

    # Fetch career required skills
    career_skills = query_db("""
        SELECT cs.importance, cs.weight, sm.id as skill_id, sm.name as skill_name, sm.category
        FROM career_skills cs
        JOIN skills_master sm ON cs.skill_id = sm.id
        WHERE cs.career_id = ?
    """, (career_id,))

    total_possible_weight = 0.0
    earned_weight = 0.0
    matched_skills = []
    missing_required = []
    missing_recommended = []

    for cs in career_skills:
        s_name_lower = cs['skill_name'].lower().strip()
        base_weight = cs['weight'] or IMPORTANCE_WEIGHTS.get(cs['importance'], 1.0)
        total_possible_weight += base_weight

        if s_name_lower in user_skills_map:
            u_skill = user_skills_map[s_name_lower]
            prof = u_skill.get('proficiency_level', 'Intermediate')
            prof_factor = PROFICIENCY_WEIGHTS.get(prof, 0.85)
            earned_weight += (base_weight * prof_factor)

            matched_skills.append({
                'id': cs['skill_id'],
                'name': cs['skill_name'],
                'category': cs['category'],
                'importance': cs['importance'],
                'user_proficiency': prof,
                'weight': base_weight
            })
        else:
            skill_info = {
                'id': cs['skill_id'],
                'name': cs['skill_name'],
                'category': cs['category'],
                'importance': cs['importance'],
                'weight': base_weight
            }
            if cs['importance'] == 'Required':
                missing_required.append(skill_info)
            else:
                missing_recommended.append(skill_info)

    # 1. Skill Match Percentage
    skill_match_percent = round((earned_weight / total_possible_weight * 100), 1) if total_possible_weight > 0 else 0.0

    # 2. Interest Alignment
    user_interests_str = (profile.get('interests') or '') + ' ' + (profile.get('career_goal') or '')
    user_interests_words = set(w.lower().strip() for w in user_interests_str.replace(',', ' ').split() if len(w) > 2)

    career_keywords = set(w.lower().strip() for w in (career['title'] + ' ' + career['category'] + ' ' + career['description']).replace(',', ' ').split() if len(w) > 2)

    overlap = user_interests_words.intersection(career_keywords)
    # Interest score 0 to 100 based on overlap count
    interest_score = min(100.0, round((len(overlap) / max(len(user_interests_words), 1)) * 120.0, 1)) if user_interests_words else 50.0

    # 3. Overall Fit Score (75% skill readiness, 25% interest alignment)
    overall_fit = round((0.75 * skill_match_percent) + (0.25 * interest_score), 1)
    overall_fit = min(100.0, max(0.0, overall_fit))

    # Readiness Tier
    if overall_fit >= 80:
        readiness_status = "Job Ready"
        status_color = "emerald"
        status_message = "You have an outstanding match for this role! You meet the core requirements and are ready for entry-level interviews."
    elif overall_fit >= 60:
        readiness_status = "High Potential"
        status_color = "teal"
        status_message = "Strong foundational skills. Mastering 1-2 missing required skills will make you interview-ready."
    elif overall_fit >= 40:
        readiness_status = "Skill Gap Identified"
        status_color = "amber"
        status_message = "Moderate match. Focus on the core required technologies in our roadmap to bridge the gap."
    else:
        readiness_status = "Exploration Phase"
        status_color = "purple"
        status_message = "Beginning your journey in this domain. Follow the structured beginner learning milestones."

    # Estimated weeks to bridge gap (approx. 2 weeks per missing required skill + 1 week per recommended)
    estimated_weeks = (len(missing_required) * 2) + (len(missing_recommended) * 1)
    if estimated_weeks == 0:
        estimated_weeks = 1

    return {
        'career': dict(career),
        'overall_fit': overall_fit,
        'skill_match_percent': skill_match_percent,
        'interest_score': interest_score,
        'matched_skills': matched_skills,
        'missing_required': missing_required,
        'missing_recommended': missing_recommended,
        'total_required_skills': len(career_skills),
        'matched_count': len(matched_skills),
        'missing_count': len(missing_required) + len(missing_recommended),
        'readiness_status': readiness_status,
        'status_color': status_color,
        'status_message': status_message,
        'estimated_weeks': estimated_weeks
    }

def get_career_recommendations(user_id):
    """
    Evaluates all careers in the system for the current user and returns sorted recommendations.
    """
    careers = query_db("SELECT id FROM careers ORDER BY id ASC")
    recommendations = []

    for c in careers:
        analysis = analyze_skill_gap(user_id, c['id'])
        if analysis:
            recommendations.append(analysis)

    # Sort descending by overall_fit score
    recommendations.sort(key=lambda x: x['overall_fit'], reverse=True)
    return recommendations

def get_user_skill_stats(user_id):
    """
    Computes summary skill statistics for the user dashboard.
    """
    user_skills = query_db("""
        SELECT sm.category, us.proficiency_level, COUNT(*) as count
        FROM user_skills us
        JOIN skills_master sm ON us.skill_id = sm.id
        WHERE us.user_id = ?
        GROUP BY sm.category, us.proficiency_level
    """, (user_id,))

    category_counts = {}
    proficiency_counts = {'Beginner': 0, 'Intermediate': 0, 'Advanced': 0}
    total_skills = 0

    for r in user_skills:
        cat = r['category']
        prof = r['proficiency_level']
        cnt = r['count']
        category_counts[cat] = category_counts.get(cat, 0) + cnt
        if prof in proficiency_counts:
            proficiency_counts[prof] += cnt
        total_skills += cnt

    return {
        'total_skills': total_skills,
        'by_category': category_counts,
        'by_proficiency': proficiency_counts
    }
