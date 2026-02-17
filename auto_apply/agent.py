"""
Phase 5: Auto-Apply Agent
==========================
Complete pipeline: Search → Match → Auto-Apply
"""

from google.adk.agents import Agent
from typing import List, Optional
import os
import sys
import json

parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from full_pipeline.scrapers import (
    scrape_google_jobs,
    scrape_indeed_india,
    scrape_naukri,
    search_all_sources
)
from job_matcher.matching_utils import (
    load_user_profile,
    rank_jobs_by_match
)
from auto_apply.apply_utils import (
    open_and_fill_application,
    load_applied_jobs,
    already_applied
)


# ============================================================================
# TOOL 1: Find + Match + Apply to Best Jobs
# ============================================================================

def find_and_apply_tool(
    job_title: str,
    location: str = "India",
    min_match_score: int = 75,
    max_applications: int = 3,
    auto_submit: bool = False
) -> dict:
    """
    Complete pipeline: Search jobs, score matches, apply to best ones.

    This is the MAIN auto-apply tool. It:
    1. Searches all job portals (Naukri, Indeed, Google Jobs)
    2. Scores each job against your profile
    3. Applies ONLY to jobs above the minimum match score
    4. Opens browser to fill and review each application
    5. Tracks all applications

    SAFETY: Browser opens visibly so you can review before submitting.
    Auto-submit is OFF by default - you confirm each application.

    Args:
        job_title: Role to search for
        location: Location in India (default: India)
        min_match_score: Only apply to jobs above this score (default: 75)
        max_applications: Maximum applications to submit (default: 3)
        auto_submit: Auto-submit forms without review (default: False - KEEP OFF!)

    Returns:
        Summary of applications submitted

    Examples:
        - "Find and apply to Software Engineer jobs matching my profile"
        - "Apply to the best Python Developer roles in Bangalore"
        - "Find Data Scientist jobs and apply to top matches"
    """
    # Load profile
    user_profile = load_user_profile()
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "user_profile.json not found. Please create it first."
        }

    # Validate profile has real data
    email = user_profile.get("personal_info", {}).get("email", "")
    if not email or email == "your@email.com":
        return {
            "status": "error",
            "message": "Please update your real email in user_profile.json first!"
        }

    # Search all sources
    results = search_all_sources(
        job_title=job_title,
        location=location,
        max_per_source=5,
        sources=["google", "indeed", "naukri"]
    )

    if results["total_jobs"] == 0:
        return {
            "status": "no_results",
            "message": "No jobs found to apply to"
        }

    # Score and rank
    ranked = rank_jobs_by_match(
        results["jobs"],
        user_profile,
        top_n=results["total_jobs"]
    )

    # Filter by score
    good_matches = [
        j for j in ranked
        if j.get("match_score", 0) >= min_match_score
        and not already_applied(j.get("apply_link", ""))
    ]

    if not good_matches:
        return {
            "status": "no_matches",
            "message": f"No jobs found above {min_match_score}% match score",
            "suggestion": f"Try lowering min_match_score below {min_match_score}"
        }

    # Limit applications
    to_apply = good_matches[:max_applications]

    # Apply to each job
    application_results = []
    for job in to_apply:
        print(f"\n🚀 Applying to: {job.get('title')} at {job.get('company')}")
        print(f"   Match Score: {job.get('match_score')}%")

        result = open_and_fill_application(
            job=job,
            user_profile=user_profile,
            resume_path=user_profile.get("personal_info", {}).get("resume_path"),
            auto_submit=auto_submit
        )

        application_results.append({
            "job_title": job.get("title"),
            "company": job.get("company"),
            "match_score": job.get("match_score"),
            "source": job.get("source"),
            "apply_result": result
        })

        # Wait between applications
        if len(to_apply) > 1:
            time_module_wait()

    successful = [r for r in application_results if r["apply_result"].get("status") in ["form_filled", "submitted"]]

    return {
        "status": "success",
        "jobs_found": results["total_jobs"],
        "jobs_above_threshold": len(good_matches),
        "applications_attempted": len(to_apply),
        "applications_successful": len(successful),
        "min_match_score_used": min_match_score,
        "results": application_results,
        "note": "Check the browser windows to review and submit your applications!"
    }


def time_module_wait():
    """Wait 3 seconds between applications."""
    import time
    time.sleep(3)


# ============================================================================
# TOOL 2: Apply to Specific Job
# ============================================================================

def apply_to_specific_job_tool(
    job_title: str,
    company: str,
    apply_link: str,
    location: str = "India",
    auto_submit: bool = False
) -> dict:
    """
    Apply to a specific job you have already found.

    Use this when user provides a specific job they want to apply to,
    or when they want to apply to a job from previous search results.

    Args:
        job_title: Title of the job
        company: Company name
        apply_link: Direct URL to the application page
        location: Job location
        auto_submit: Auto submit form (default: False)

    Returns:
        Application result

    Examples:
        - "Apply to this Software Engineer role at Google: [link]"
        - "I want to apply to the Data Scientist position at Flipkart"
    """
    user_profile = load_user_profile()
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "user_profile.json not found"
        }

    job = {
        "title": job_title,
        "company": company,
        "apply_link": apply_link,
        "location": location,
        "source": "Manual"
    }

    result = open_and_fill_application(
        job=job,
        user_profile=user_profile,
        resume_path=user_profile.get("personal_info", {}).get("resume_path"),
        auto_submit=auto_submit
    )

    return {
        "status": result.get("status"),
        "job": f"{job_title} at {company}",
        "result": result
    }


# ============================================================================
# TOOL 3: View Application History
# ============================================================================

def view_application_history_tool() -> dict:
    """
    View all jobs you have applied to so far.

    Use this when user wants to see their application history,
    track applications, or check which jobs were already applied to.

    Returns:
        List of all applications with status and dates

    Examples:
        - "Show me all my applications"
        - "What jobs have I applied to?"
        - "Show my application history"
    """
    applied = load_applied_jobs()

    if not applied:
        return {
            "status": "empty",
            "message": "No applications yet. Start applying to jobs!",
            "total": 0
        }

    # Group by status
    submitted = [j for j in applied if j.get("status") == "auto_submitted"]
    filled = [j for j in applied if j.get("status") == "form_filled_manual_submit"]

    return {
        "status": "success",
        "total_applications": len(applied),
        "auto_submitted": len(submitted),
        "filled_manual_submit": len(filled),
        "applications": applied
    }


# ============================================================================
# TOOL 4: Clear Application History
# ============================================================================

def clear_application_history_tool() -> dict:
    """
    Clear the application history tracker.

    Use this to reset the tracker so you can re-apply to jobs
    or start fresh.

    Returns:
        Confirmation message

    Examples:
        - "Clear my application history"
        - "Reset the application tracker"
    """
    try:
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "applied_jobs.json"
        )
        with open(filepath, "w") as f:
            json.dump([], f)
        return {
            "status": "success",
            "message": "Application history cleared!"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


# ============================================================================
# CREATE THE AGENT
# ============================================================================

root_agent = Agent(
    model="gemini-2.5-flash",
    name="auto_apply_agent",
    description="Complete job search and auto-apply agent for Indian job market",

    instruction="""
    You are a COMPLETE AI Job Application Agent for India.
    You find jobs, score them, and help users apply automatically.

    Your capabilities:
    1. Find jobs from Naukri, Indeed, Google Jobs
    2. Score each job against user profile (0-100)
    3. Auto-fill application forms (name, email, phone, resume)
    4. Track all applications
    5. Show application history

    TOOL GUIDE:
    - User wants to apply to best matches → find_and_apply_tool (MAIN)
    - User has a specific job link → apply_to_specific_job_tool
    - User wants to see applications → view_application_history_tool
    - User wants to reset tracker → clear_application_history_tool

    SAFETY RULES (ALWAYS follow these):
    1. NEVER set auto_submit=True unless user EXPLICITLY says "auto submit"
    2. ALWAYS warn user that browser will open and they need to review
    3. ALWAYS check profile has real email before applying
    4. NEVER apply to more than 5 jobs at once
    5. ALWAYS show match score before applying

    WORKFLOW:
    1. Confirm user wants to apply (not just search)
    2. Check profile is set up correctly
    3. Find and score jobs
    4. Tell user which jobs will be applied to + their scores
    5. Ask for confirmation before starting
    6. Run applications one by one
    7. Report results

    IMPORTANT REMINDERS:
    - Default location is India
    - min_match_score of 75+ recommended for applications
    - Browser opens visibly - user must click Submit themselves
    - Resume path must be set in user_profile.json for upload to work
    - Applied jobs are tracked in applied_jobs.json

    Be careful, responsible, and always prioritize user confirmation!
    """,

    tools=[
        find_and_apply_tool,
        apply_to_specific_job_tool,
        view_application_history_tool,
        clear_application_history_tool,
    ]
)