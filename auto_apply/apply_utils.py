"""
Auto-Apply Utilities
=====================
Uses sync Playwright to open job pages and fill application forms.
Uses sync API to avoid asyncio conflicts with ADK.
"""

import os
import json
import time
from typing import Dict, List, Optional
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from dotenv import load_dotenv

load_dotenv()

# Path to track applied jobs
APPLIED_JOBS_FILE = "applied_jobs.json"


# ============================================================================
# APPLICATION TRACKER
# ============================================================================

def load_applied_jobs() -> List[Dict]:
    """Load list of previously applied jobs."""
    try:
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            APPLIED_JOBS_FILE
        )
        with open(filepath, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save_applied_job(job: Dict, status: str) -> bool:
    """Save a job to the applied jobs tracker."""
    try:
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            APPLIED_JOBS_FILE
        )
        applied = load_applied_jobs()
        applied.append({
            "title": job.get("title", "N/A"),
            "company": job.get("company", "N/A"),
            "location": job.get("location", "N/A"),
            "apply_link": job.get("apply_link", "N/A"),
            "source": job.get("source", "N/A"),
            "status": status,
            "applied_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        with open(filepath, "w") as f:
            json.dump(applied, f, indent=2)
        return True
    except Exception:
        return False


def already_applied(apply_link: str) -> bool:
    """Check if already applied to a job."""
    applied = load_applied_jobs()
    return any(j.get("apply_link") == apply_link for j in applied)


# ============================================================================
# FORM FILLER
# ============================================================================

def open_and_fill_application(
    job: Dict,
    user_profile: Dict,
    resume_path: Optional[str] = None,
    auto_submit: bool = False
) -> Dict:
    """
    Opens a job application page and fills in the form.
    Uses SYNC Playwright to avoid asyncio conflicts.

    Args:
        job: Job dictionary with apply_link
        user_profile: User profile with name, email, phone
        resume_path: Path to resume PDF file
        auto_submit: If True, submits form automatically (USE WITH CAUTION!)

    Returns:
        Result dictionary with status
    """
    apply_link = job.get("apply_link", "")

    if not apply_link or apply_link == "N/A":
        return {
            "status": "error",
            "message": "No apply link found for this job"
        }

    # Check if already applied
    if already_applied(apply_link):
        return {
            "status": "skipped",
            "message": "Already applied to this job",
            "job": job.get("title")
        }

    # Get user details
    personal = user_profile.get("personal_info", {})
    name = personal.get("name", "")
    email = personal.get("email", "")
    phone = personal.get("phone", "")

    if not email or email == "your@email.com":
        return {
            "status": "error",
            "message": "Please update your email in user_profile.json first"
        }

    try:
        with sync_playwright() as p:
            # Launch VISIBLE browser so user can see what's happening
            browser = p.chromium.launch(
                headless=False,
                slow_mo=500  # Slow down so user can follow along
            )
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = context.new_page()

            # Navigate to job application
            page.goto(apply_link, wait_until="domcontentloaded", timeout=30000)
            time.sleep(2)

            filled_fields = []

            # --- Try to fill NAME ---
            name_selectors = [
                'input[name*="name" i]',
                'input[placeholder*="name" i]',
                'input[id*="name" i]',
                '#fullName', '#full_name', '#applicantName'
            ]
            for selector in name_selectors:
                try:
                    el = page.query_selector(selector)
                    if el and el.is_visible():
                        el.fill(name)
                        filled_fields.append("name")
                        break
                except Exception:
                    continue

            # --- Try to fill EMAIL ---
            email_selectors = [
                'input[type="email"]',
                'input[name*="email" i]',
                'input[placeholder*="email" i]',
                'input[id*="email" i]'
            ]
            for selector in email_selectors:
                try:
                    el = page.query_selector(selector)
                    if el and el.is_visible():
                        el.fill(email)
                        filled_fields.append("email")
                        break
                except Exception:
                    continue

            # --- Try to fill PHONE ---
            phone_selectors = [
                'input[type="tel"]',
                'input[name*="phone" i]',
                'input[name*="mobile" i]',
                'input[placeholder*="phone" i]',
                'input[id*="phone" i]',
                'input[id*="mobile" i]'
            ]
            for selector in phone_selectors:
                try:
                    el = page.query_selector(selector)
                    if el and el.is_visible():
                        el.fill(phone)
                        filled_fields.append("phone")
                        break
                except Exception:
                    continue

            # --- Try to upload RESUME ---
            if resume_path and os.path.exists(resume_path):
                resume_selectors = [
                    'input[type="file"]',
                    'input[name*="resume" i]',
                    'input[name*="cv" i]',
                    'input[accept*="pdf" i]'
                ]
                for selector in resume_selectors:
                    try:
                        el = page.query_selector(selector)
                        if el:
                            el.set_input_files(resume_path)
                            filled_fields.append("resume")
                            break
                    except Exception:
                        continue

            time.sleep(1)

            # --- AUTO SUBMIT (only if explicitly enabled) ---
            if auto_submit:
                submit_selectors = [
                    'button[type="submit"]',
                    'input[type="submit"]',
                    'button:has-text("Apply")',
                    'button:has-text("Submit")',
                    'button:has-text("Send")'
                ]
                submitted = False
                for selector in submit_selectors:
                    try:
                        btn = page.query_selector(selector)
                        if btn and btn.is_visible():
                            btn.click()
                            time.sleep(2)
                            submitted = True
                            break
                    except Exception:
                        continue

                if submitted:
                    save_applied_job(job, "auto_submitted")
                    browser.close()
                    return {
                        "status": "submitted",
                        "message": f"Successfully applied to {job.get('title')} at {job.get('company')}",
                        "fields_filled": filled_fields
                    }
                else:
                    # Keep browser open for manual submit
                    time.sleep(30)
                    browser.close()
            else:
                # Keep browser open for user to review and submit manually
                print(f"\n✅ Form filled! Please review and submit manually.")
                print(f"Keeping browser open for 60 seconds...")
                time.sleep(60)
                browser.close()

            save_applied_job(job, "form_filled_manual_submit")

            return {
                "status": "form_filled",
                "message": f"Opened and filled application for {job.get('title')} at {job.get('company')}",
                "fields_filled": filled_fields,
                "action_required": "Please review the form and click Submit in the browser",
                "note": "Browser will close automatically after 60 seconds"
            }

    except PlaywrightTimeout:
        return {
            "status": "error",
            "message": f"Page timed out: {apply_link}"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Application failed: {str(e)}"
        }