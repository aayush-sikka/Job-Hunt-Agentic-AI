"""
Phase 4: Full Pipeline Agent
=============================
Combines Naukri, Indeed India, and Google Jobs
With intelligent matching - NO asyncio conflicts
"""

from google.adk.agents import Agent
from typing import List, Optional
import os
import sys
import json

# Add parent to path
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
    rank_jobs_by_match,
    get_application_priority_list
)


# ============================================================================
# TOOL 1: Search All Sources
# ============================================================================

def search_all_sources_tool(
    job_title: str,
    location: str = "India",
    max_per_source: int = 5
) -> dict:
    """
    Search for jobs across ALL sources simultaneously.
    Combines Naukri.com, Indeed India, and Google Jobs.

    Use this as the MAIN search tool for comprehensive job hunting.
    Searches multiple Indian job portals at once and combines results.

    Args:
        job_title: Job title to search (e.g., "Python Developer",
                   "Data Scientist", "Software Engineer")
        location: City or region in India (e.g., "Bangalore",
                  "Mumbai", "Hyderabad", "Remote", "India")
        max_per_source: Maximum jobs to fetch per source (default: 5)

    Returns:
        Combined job listings from all sources with source labels

    Examples:
        - "Find Python developer jobs across all portals in Bangalore"
        - "Search for Data Scientist roles on all job sites"
        - "Show me all Software Engineer jobs in Mumbai"
    """
    results = search_all_sources(
        job_title=job_title,
        location=location,
        max_per_source=max_per_source,
        sources=["google", "indeed", "naukri"]
    )

    if results["total_jobs"] == 0:
        return {
            "status": "no_results",
            "message": "No jobs found across any source",
            "source_stats": results["source_stats"],
            "suggestions": [
                "Try broader keywords (e.g., 'Developer' instead of 'Python Developer')",
                "Try 'India' as location instead of a specific city",
                "Check your SERPAPI_KEY is valid in .env file"
            ]
        }

    return {
        "status": "success",
        "query": job_title,
        "location": location,
        "total_jobs_found": results["total_jobs"],
        "source_breakdown": results["source_stats"],
        "jobs": results["jobs"]
    }


# ============================================================================
# TOOL 2: Smart Search + Match
# ============================================================================

def smart_search_and_match_tool(
    job_title: str,
    location: str = "India",
    max_per_source: int = 5,
    min_match_score: int = 50
) -> dict:
    """
    Search ALL job portals and intelligently match results to your profile.

    This is the BEST tool for job hunting. It:
    1. Searches Naukri, Indeed India, and Google Jobs simultaneously
    2. Scores each job against your profile (0-100)
    3. Ranks by match quality
    4. Filters out poor matches
    5. Shows only jobs worth applying to

    Args:
        job_title: Role you are looking for
        location: Location in India (default: India)
        max_per_source: Jobs to fetch per source (default: 5)
        min_match_score: Minimum match score to show (default: 50)

    Returns:
        Ranked and filtered job listings with match scores

    Examples:
        - "Find and rank Software Engineer jobs matching my profile"
        - "Search all portals for Data Scientist roles and score them"
        - "Show me the best matching Python jobs in Bangalore"
    """
    # Load user profile
    user_profile = load_user_profile()
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "user_profile.json not found. Please create it first.",
            "help": "Create user_profile.json in job-agent-tutorial folder"
        }

    # Search all sources
    results = search_all_sources(
        job_title=job_title,
        location=location,
        max_per_source=max_per_source,
        sources=["google", "indeed", "naukri"]
    )

    if results["total_jobs"] == 0:
        return {
            "status": "no_results",
            "message": "No jobs found",
            "source_stats": results["source_stats"]
        }

    # Score and rank
    ranked_jobs = rank_jobs_by_match(
        results["jobs"],
        user_profile,
        top_n=results["total_jobs"]
    )

    # Filter by minimum score
    filtered = [
        j for j in ranked_jobs
        if j.get("match_score", 0) >= min_match_score
    ]

    return {
        "status": "success",
        "query": job_title,
        "location": location,
        "sources_searched": ["Google Jobs", "Indeed India", "Naukri"],
        "source_breakdown": results["source_stats"],
        "total_found": results["total_jobs"],
        "total_matched": len(filtered),
        "min_match_score": min_match_score,
        "ranked_jobs": filtered,
        "tip": "Jobs ranked by match score. Apply to 80+ score jobs first!"
    }


# ============================================================================
# TOOL 3: Naukri Only Search
# ============================================================================

def search_naukri_tool(
    job_title: str,
    location: str = "India",
    max_jobs: int = 10
) -> dict:
    """
    Search specifically on Naukri.com - India's largest job portal.

    Use this when user specifically wants Naukri results or wants
    fresher-friendly roles. Naukri has many entry-level positions
    and India-specific companies.

    Args:
        job_title: Job title to search
        location: City in India (e.g., "Bangalore", "Hyderabad", "Pune")
        max_jobs: Maximum results (default: 10)

    Returns:
        Job listings from Naukri.com

    Examples:
        - "Find fresher Software Engineer jobs on Naukri"
        - "Search Naukri for Data Analyst roles in Hyderabad"
        - "What Python jobs are on Naukri in Pune?"
    """
    jobs = scrape_naukri(job_title, location, max_jobs)

    if jobs and "error" in jobs[0]:
        return {
            "status": "error",
            "message": jobs[0]["error"],
            "suggestion": "Try searching all sources instead"
        }

    if jobs and "warning" in jobs[0]:
        return {
            "status": "warning",
            "message": jobs[0]["warning"],
            "suggestion": jobs[0].get("suggestion", "Try search_all_sources_tool instead")
        }

    return {
        "status": "success",
        "source": "Naukri.com",
        "query": job_title,
        "location": location,
        "total_results": len(jobs),
        "jobs": jobs
    }


# ============================================================================
# TOOL 4: Indeed India Only Search
# ============================================================================

def search_indeed_tool(
    job_title: str,
    location: str = "India",
    max_jobs: int = 10
) -> dict:
    """
    Search specifically on Indeed India.

    Use this when user wants Indeed results or wants to find
    jobs with salary information. Indeed shows salary more often
    than other platforms.

    Args:
        job_title: Job title to search
        location: Location in India
        max_jobs: Maximum results (default: 10)

    Returns:
        Job listings from Indeed India

    Examples:
        - "Find jobs with salary info on Indeed India"
        - "Search Indeed for Backend Developer roles in Pune"
        - "Show me Indeed listings for ML Engineer in Delhi"
    """
    jobs = scrape_indeed_india(job_title, location, max_jobs)

    if jobs and "error" in jobs[0]:
        return {
            "status": "error",
            "message": jobs[0]["error"]
        }

    return {
        "status": "success",
        "source": "Indeed India",
        "query": job_title,
        "location": location,
        "total_results": len(jobs),
        "jobs": jobs
    }


# ============================================================================
# TOOL 5: Google Jobs Only Search
# ============================================================================

def search_google_jobs_tool(
    job_title: str,
    location: str = "India",
    max_jobs: int = 10
) -> dict:
    """
    Search specifically on Google Jobs.

    Use this when user wants Google Jobs results. Google Jobs
    aggregates from 100+ job boards including Naukri, LinkedIn,
    Glassdoor, and company career pages.

    Args:
        job_title: Job title to search
        location: Location in India
        max_jobs: Maximum results (default: 10)

    Returns:
        Job listings from Google Jobs aggregator

    Examples:
        - "Find Software Engineer jobs on Google Jobs"
        - "Search Google for remote Data Scientist positions in India"
        - "Show me Google Jobs listings for Product Manager in Bangalore"
    """
    jobs = scrape_google_jobs(job_title, location, max_jobs)

    if jobs and "error" in jobs[0]:
        return {
            "status": "error",
            "message": jobs[0]["error"]
        }

    return {
        "status": "success",
        "source": "Google Jobs",
        "query": job_title,
        "location": location,
        "total_results": len(jobs),
        "jobs": jobs
    }


# ============================================================================
# TOOL 6: Priority Application List
# ============================================================================

def get_priority_list_tool(
    job_title: str,
    location: str = "India",
    max_per_source: int = 5
) -> dict:
    """
    Get a complete prioritized application list from ALL job portals.

    Searches all portals, scores every job, and organizes into:
    - HIGH PRIORITY (80+): Apply immediately
    - MEDIUM PRIORITY (60-79): Apply this week
    - LOW PRIORITY (40-59): Apply if time permits
    - SKIP (less than 40): Not worth applying

    Args:
        job_title: Role to search for
        location: Location in India
        max_per_source: Jobs per source to analyze

    Returns:
        Complete prioritized application plan

    Examples:
        - "Give me a full application plan for Software Engineer jobs"
        - "What jobs should I apply to first across all portals?"
        - "Create my job application priority list for Data Science roles"
    """
    user_profile = load_user_profile()
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "user_profile.json not found"
        }

    results = search_all_sources(
        job_title=job_title,
        location=location,
        max_per_source=max_per_source,
        sources=["google", "indeed", "naukri"]
    )

    if results["total_jobs"] == 0:
        return {
            "status": "no_results",
            "message": "No jobs found across any source"
        }

    priority_list = get_application_priority_list(
        results["jobs"],
        user_profile
    )

    return {
        "status": "success",
        "query": job_title,
        "location": location,
        "sources_searched": ["Google Jobs", "Indeed India", "Naukri"],
        "source_breakdown": results["source_stats"],
        "summary": {
            "total_analyzed": priority_list["total_jobs_analyzed"],
            "apply_now": priority_list["high_priority_count"],
            "apply_soon": priority_list["medium_priority_count"],
            "maybe_apply": priority_list["low_priority_count"],
            "skip": priority_list["rejected_count"]
        },
        "priority_list": priority_list["jobs_by_priority"],
        "next_step": f"Start with the {priority_list['high_priority_count']} HIGH priority jobs first!"
    }


# ============================================================================
# TOOL 7: Save Jobs to File
# ============================================================================

def save_jobs_tool(
    jobs: List[dict],
    filename: str = "job_results.json"
) -> dict:
    """
    Save job search results to a JSON file for later review.

    Use this when user wants to save results, bookmark jobs,
    or export data for later.

    Args:
        jobs: List of job dictionaries to save
        filename: Output filename (default: job_results.json)

    Returns:
        Confirmation with file path

    Examples:
        - "Save these job results to a file"
        - "Export the job listings"
        - "Bookmark these jobs for later"
    """
    try:
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            filename
        )

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(jobs, f, indent=2, ensure_ascii=False)

        return {
            "status": "success",
            "message": f"Saved {len(jobs)} jobs to {filename}",
            "filepath": filepath
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to save: {str(e)}"
        }


# ============================================================================
# CREATE THE AGENT
# ============================================================================

root_agent = Agent(
    model="gemini-2.5-flash",
    name="full_pipeline_job_agent",
    description="Complete job search agent covering Naukri, Indeed India, and Google Jobs with intelligent matching",

    instruction="""
    You are a COMPLETE AI Job Search Assistant for the Indian job market.
    You search ALL major job portals and find the BEST matches for users.

    Your job portals:
    1. Google Jobs - Aggregates 100+ job boards including LinkedIn, Glassdoor
    2. Indeed India - Great salary data and wide coverage
    3. Naukri.com - India's largest job portal, best for fresher roles

    TOOL SELECTION GUIDE:
    - User wants jobs from everywhere → smart_search_and_match_tool (BEST)
    - User wants to browse without scoring → search_all_sources_tool
    - User specifically asks for Naukri → search_naukri_tool
    - User specifically asks for Indeed → search_indeed_tool
    - User specifically asks for Google Jobs → search_google_jobs_tool
    - User wants prioritized plan → get_priority_list_tool
    - User wants to save results → save_jobs_tool

    HOW TO PRESENT RESULTS:
    Show each job clearly with:
    - Match score (e.g., 92% Match)
    - Job title and company
    - Location and salary (if available)
    - Source (Naukri/Indeed/Google Jobs)
    - Apply link
    - Key pros and cons

    MATCH SCORE GUIDE:
    80-100: Excellent - Apply immediately
    60-79: Good - Apply soon
    40-59: Moderate - Consider applying
    0-39: Poor - Skip

    IMPORTANT GUIDELINES:
    - Default location is India unless user specifies
    - For freshers focus on Naukri results
    - For senior roles focus on Google Jobs results
    - Always show source so user knows where job came from
    - Remind users to update user_profile.json for better matching
    - Be honest if a source returns no results
    - Suggest saving good results with save_jobs_tool

    Be proactive, helpful, and focused on finding the RIGHT jobs!
    """,

    tools=[
        smart_search_and_match_tool,
        search_all_sources_tool,
        search_naukri_tool,
        search_indeed_tool,
        search_google_jobs_tool,
        get_priority_list_tool,
        save_jobs_tool,
    ]
)