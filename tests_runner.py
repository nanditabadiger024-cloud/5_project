"""
Automated Verification Suite for AI-Powered Career Navigator
Runs comprehensive endpoint and logic checks across all modules.
"""

import unittest
from app import app
from database import query_db

class CareerNavigatorTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    def login_student(self):
        return self.client.post('/login', data={
            'email': 'student@college.edu',
            'password': 'Student@123'
        }, follow_redirects=True)

    def login_admin(self):
        return self.client.post('/login', data={
            'email': 'admin@career.nav',
            'password': 'Admin@123'
        }, follow_redirects=True)

    def test_01_landing_page(self):
        """Test public landing page loads with 200 OK and key text."""
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"AI-Powered Career Navigator", res.data)
        self.assertIn(b"Career Tracks", res.data)
        print("[PASS] 01: Landing page rendered.")

    def test_02_student_login(self):
        """Test student login and session state."""
        res = self.login_student()
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Student Overview", res.data)
        self.assertIn(b"Aarav Sharma", res.data)
        print("[PASS] 02: Student login successful.")

    def test_03_dashboard_metrics(self):
        """Test student dashboard recommendations and charts data."""
        self.login_student()
        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Top Career Match", res.data)
        self.assertIn(b"Skills Indexed", res.data)
        print("[PASS] 03: Student dashboard metrics verified.")

    def test_04_careers_and_detail(self):
        """Test careers listing and career detail view."""
        self.login_student()
        res = self.client.get('/careers')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Full Stack Web Developer", res.data)

        res_detail = self.client.get('/careers/full-stack-web-developer')
        self.assertEqual(res_detail.status_code, 200)
        self.assertIn(b"Matched Competencies", res_detail.data)
        print("[PASS] 04: Careers list and detail view verified.")

    def test_05_skill_gap_analysis(self):
        """Test interactive skill-gap analysis module."""
        self.login_student()
        res = self.client.get('/skill-gap?career_id=1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Target Role Evaluation", res.data)
        self.assertIn(b"Skills You Need to Acquire", res.data)
        print("[PASS] 05: Skill-gap analysis verified.")

    def test_06_roadmaps_and_milestones(self):
        """Test roadmaps index and milestone completion toggling."""
        self.login_student()
        res = self.client.get('/roadmaps')
        self.assertEqual(res.status_code, 200)

        res_view = self.client.get('/roadmaps/full-stack-web-developer')
        self.assertEqual(res_view.status_code, 200)
        self.assertIn(b"Curriculum Phases", res_view.data)

        # Toggle milestone 1
        res_toggle = self.client.post('/roadmaps/toggle/1', follow_redirects=True)
        self.assertEqual(res_toggle.status_code, 200)
        print("[PASS] 06: Learning roadmaps & milestone toggle verified.")

    def test_07_jobs_and_application_tracker(self):
        """Test job board search, detail, saving, and tracker view."""
        self.login_student()
        res_jobs = self.client.get('/jobs')
        self.assertEqual(res_jobs.status_code, 200)
        self.assertIn(b"Job Openings", res_jobs.data)

        # Save a job
        res_save = self.client.post('/jobs/action/1', data={'action': 'Saved', 'notes': 'Test note'}, follow_redirects=True)
        self.assertEqual(res_save.status_code, 200)

        # Check tracker
        res_tracker = self.client.get('/applications')
        self.assertEqual(res_tracker.status_code, 200)
        self.assertIn(b"Pipeline Tracker", res_tracker.data)
        print("[PASS] 07: Jobs board and application pipeline tracker verified.")

    def test_08_resume_builder_and_pdf(self):
        """Test resume form view, save, and ReportLab PDF download."""
        self.login_student()
        res = self.client.get('/resume')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"ATS-Compliant Student Resume", res.data)

        # PDF download
        res_pdf = self.client.get('/resume/download-pdf')
        self.assertEqual(res_pdf.status_code, 200)
        self.assertEqual(res_pdf.mimetype, 'application/pdf')
        self.assertTrue(len(res_pdf.data) > 1000)
        print(f"[PASS] 08: Resume Builder & PDF Generation verified ({len(res_pdf.data)} bytes PDF).")

    def test_09_interview_and_quiz(self):
        """Test interview Q&A hub and quiz grading."""
        self.login_student()
        res = self.client.get('/interview')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Interview Vault", res.data)

        # Take Python quiz
        res_quiz = self.client.get('/interview/quiz/python-oop')
        self.assertEqual(res_quiz.status_code, 200)

        # Submit quiz answers
        res_grade = self.client.post('/interview/quiz/python-oop', data={
            'q_1': 'C',
            'q_2': 'B'
        }, follow_redirects=True)
        self.assertEqual(res_grade.status_code, 200)
        self.assertIn(b"You Scored", res_grade.data)
        print("[PASS] 09: Interview hub, mock quiz & grading verified.")

    def test_10_admin_portal_protection(self):
        """Test admin authentication guard and admin features."""
        # Student cannot access /admin
        self.login_student()
        res_denied = self.client.get('/admin', follow_redirects=True)
        self.assertIn(b"Administrator privileges required", res_denied.data)

        # Admin can access /admin
        self.client.get('/logout')
        self.login_admin()
        res_admin = self.client.get('/admin')
        self.assertEqual(res_admin.status_code, 200)
        self.assertIn(b"System Management Portal", res_admin.data)
        print("[PASS] 10: Admin role protection and dashboard verified.")

if __name__ == '__main__':
    unittest.main()
