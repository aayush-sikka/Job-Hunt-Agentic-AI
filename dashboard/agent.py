"""
Phase 6: Dashboard Agent
=========================
Visualize job search results with interactive dashboards
"""

from google.adk.agents import Agent
from typing import List, Optional
import os
import sys
import webbrowser

parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from full_pipeline.scrapers import search_all_sources
from job_matcher.matching_utils import (
    load_user_profile,
    rank_jobs_by_match
)
from dashboard.dashboard_generator import (
    save_dashboard,
    generate_dashboard_html
)


# ============================================================================
# TOOL 1: Create Dashboard from Search
# ============================================================================

def create_dashboard_tool(
    job_title: str,
    location: str = "India",
    max_per_source: int = 10,
    min_match_score: int = 0,
    open_browser: bool = True
) -> dict:
    """
    Search for jobs, score them, and create an interactive dashboard.

    This is the MAIN dashboard tool. It:
    1. Searches all job portals (Naukri, Indeed, Google Jobs)
    2. Scores each job using your profile
    3. Generates beautiful HTML dashboard with charts
    4. Opens it in your browser automatically

    The dashboard shows:
    - Total jobs and rating breakdown
    - Charts (by rating, by source, top skills, score distribution)
    - All jobs sorted by match score
    - Filter by rating (Excellent/Good/Moderate/Poor)
    - Pros and cons for each job
    - One-click apply links

    Args:
        job_title: Role to search for (e.g., "Software Engineer")
        location: Location in India (default: India)
        max_per_source: Jobs to fetch per source (default: 10)
        min_match_score: Only include jobs above this score (default: 0 = all)
        open_browser: Auto-open dashboard in browser (default: True)

    Returns:
        Dashboard file path and summary

    Examples:
        - "Create a dashboard for Software Engineer jobs in Bangalore"
        - "Show me a visual dashboard of Data Scientist roles in India"
        - "Generate dashboard for Python developer jobs and open it"
    """
    # Load profile
    user_profile = load_user_profile()
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "user_profile.json not found. Please create it first."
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
            "message": "No jobs found to create dashboard",
            "source_stats": results.get("source_stats", {})
        }

    # Score and rank jobs
    ranked_jobs = rank_jobs_by_match(
        results["jobs"],
        user_profile,
        top_n=results["total_jobs"]
    )

    # Filter by min score
    filtered_jobs = [
        j for j in ranked_jobs
        if j.get("match_score", 0) >= min_match_score
    ]

    if not filtered_jobs:
        return {
            "status": "no_matches",
            "message": f"No jobs found above {min_match_score}% match score",
            "total_found": results["total_jobs"]
        }

    # Generate dashboard
    filename = f"dashboard_{job_title.replace(' ', '_')}_{location.replace(' ', '_')}.html"
    filepath = save_dashboard(filtered_jobs, user_profile, filename)

    # Open in browser
    if open_browser:
        webbrowser.open(f"file://{filepath}")

    # Calculate stats
    excellent = len([j for j in filtered_jobs if j.get("match_score", 0) >= 80])
    good = len([j for j in filtered_jobs if 60 <= j.get("match_score", 0) < 80])
    moderate = len([j for j in filtered_jobs if 40 <= j.get("match_score", 0) < 60])
    poor = len([j for j in filtered_jobs if j.get("match_score", 0) < 40])

    return {
        "status": "success",
        "dashboard_file": filepath,
        "total_jobs": len(filtered_jobs),
        "breakdown": {
            "excellent_80_plus": excellent,
            "good_60_79": good,
            "moderate_40_59": moderate,
            "poor_below_40": poor
        },
        "sources_searched": list(results["source_stats"].keys()),
        "message": f"Dashboard created successfully! File: {filename}",
        "action": "Dashboard opened in your browser" if open_browser else "Open the file to view dashboard"
    }


# ============================================================================
# TOOL 2: Create Dashboard from Existing Results
# ============================================================================

def create_dashboard_from_file_tool(
    results_file: str = "job_results.json",
    open_browser: bool = True
) -> dict:
    """
    Create a dashboard from previously saved job search results.

    Use this when you have already searched and saved jobs to a file
    and want to visualize them in a dashboard.

    Args:
        results_file: Path to JSON file with job results (default: job_results.json)
        open_browser: Auto-open in browser (default: True)

    Returns:
        Dashboard file path and summary

    Examples:
        - "Create a dashboard from my saved job results"
        - "Visualize the jobs I saved earlier"
        - "Make a dashboard from job_results.json"
    """
    import json

    # Load user profile
    user_profile = load_user_profile()
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "user_profile.json not found"
        }

    # Load job results
    try:
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            results_file
        )
        with open(filepath, "r") as f:
            jobs = json.load(f)
    except FileNotFoundError:
        return {
            "status": "error",
            "message": f"File not found: {results_file}",
            "suggestion": "Save job results first using save_jobs_tool"
        }

    if not jobs:
        return {
            "status": "error",
            "message": "No jobs found in file"
        }

    # Score jobs if not already scored
    if "match_score" not in jobs[0]:
        jobs = rank_jobs_by_match(jobs, user_profile, top_n=len(jobs))

    # Generate dashboard
    filename = f"dashboard_from_{results_file.replace('.json', '.html')}"
    dashboard_path = save_dashboard(jobs, user_profile, filename)

    # Open in browser
    if open_browser:
        webbrowser.open(f"file://{dashboard_path}")

    return {
        "status": "success",
        "dashboard_file": dashboard_path,
        "total_jobs": len(jobs),
        "source_file": results_file,
        "message": f"Dashboard created from {results_file}",
        "action": "Dashboard opened in browser" if open_browser else "Open file to view"
    }


# ============================================================================
# TOOL 3: Quick Stats Summary
# ============================================================================

def get_quick_stats_tool(
    job_title: str,
    location: str = "India",
    max_per_source: int = 5
) -> dict:
    """
    Get quick statistics about job matches without creating full dashboard.

    Use this for a fast overview before deciding to create full dashboard.
    Useful when user just wants numbers, not full visualization.

    Args:
        job_title: Role to search for
        location: Location in India
        max_per_source: Jobs per source to analyze

    Returns:
        Quick stats summary

    Examples:
        - "What are the stats for Software Engineer jobs in Bangalore?"
        - "Give me quick numbers for Data Scientist roles"
        - "How many good matches are there for Python developer?"
    """
    # Load profile
    user_profile = load_user_profile()
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "user_profile.json not found"
        }

    # Search
    results = search_all_sources(
        job_title=job_title,
        location=location,
        max_per_source=max_per_source,
        sources=["google", "indeed", "naukri"]
    )

    if results["total_jobs"] == 0:
        return {
            "status": "no_results",
            "message": "No jobs found"
        }

    # Score jobs
    ranked = rank_jobs_by_match(
        results["jobs"],
        user_profile,
        top_n=results["total_jobs"]
    )

    # Calculate stats
    scores = [j.get("match_score", 0) for j in ranked]
    avg_score = sum(scores) / len(scores) if scores else 0
    max_score = max(scores) if scores else 0
    min_score = min(scores) if scores else 0

    excellent = len([s for s in scores if s >= 80])
    good = len([s for s in scores if 60 <= s < 80])
    moderate = len([s for s in scores if 40 <= s < 60])
    poor = len([s for s in scores if s < 40])

    # Top job
    top_job = ranked[0] if ranked else None

    return {
        "status": "success",
        "query": job_title,
        "location": location,
        "total_jobs": len(ranked),
        "sources": results["source_stats"],
        "score_stats": {
            "average": round(avg_score, 1),
            "highest": max_score,
            "lowest": min_score
        },
        "rating_breakdown": {
            "excellent_80_plus": excellent,
            "good_60_79": good,
            "moderate_40_59": moderate,
            "poor_below_40": poor
        },
        "top_match": {
            "title": top_job.get("title") if top_job else "N/A",
            "company": top_job.get("company") if top_job else "N/A",
            "score": top_job.get("match_score") if top_job else 0,
            "apply_link": top_job.get("apply_link") if top_job else "N/A"
        },
        "recommendation": f"Found {excellent} excellent matches. Create dashboard to see all jobs!" if excellent > 0 else "Try different search criteria for better matches."
    }


# ============================================================================
# TOOL 4: Compare Dashboards
# ============================================================================

def compare_searches_tool(
    search1_title: str,
    search2_title: str,
    location: str = "India",
    max_per_source: int = 5
) -> dict:
    """
    Compare two different job searches side by side.

    Use this to help user decide between different roles or locations.
    Creates two dashboards for comparison.

    Args:
        search1_title: First job title to search
        search2_title: Second job title to search
        location: Location for both searches
        max_per_source: Jobs per source

    Returns:
        Comparison summary and dashboard links

    Examples:
        - "Compare Software Engineer vs Data Scientist jobs"
        - "Compare Backend Developer in Bangalore vs Mumbai"
        - "Should I apply for Python or Java developer roles?"
    """
    user_profile = load_user_profile()
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "user_profile.json not found"
        }

    # Search 1
    results1 = search_all_sources(search1_title, location, max_per_source, ["google", "indeed", "naukri"])
    ranked1 = rank_jobs_by_match(results1["jobs"], user_profile, top_n=results1["total_jobs"]) if results1["total_jobs"] > 0 else []

    # Search 2
    results2 = search_all_sources(search2_title, location, max_per_source, ["google", "indeed", "naukri"])
    ranked2 = rank_jobs_by_match(results2["jobs"], user_profile, top_n=results2["total_jobs"]) if results2["total_jobs"] > 0 else []

    # Create dashboards
    file1 = f"compare_1_{search1_title.replace(' ', '_')}.html"
    file2 = f"compare_2_{search2_title.replace(' ', '_')}.html"

    path1 = save_dashboard(ranked1, user_profile, file1) if ranked1 else None
    path2 = save_dashboard(ranked2, user_profile, file2) if ranked2 else None

    # Open both
    if path1:
        webbrowser.open(f"file://{path1}")
    if path2:
        webbrowser.open(f"file://{path2}")

    # Stats
    avg1 = sum(j.get("match_score", 0) for j in ranked1) / len(ranked1) if ranked1 else 0
    avg2 = sum(j.get("match_score", 0) for j in ranked2) / len(ranked2) if ranked2 else 0

    excellent1 = len([j for j in ranked1 if j.get("match_score", 0) >= 80])
    excellent2 = len([j for j in ranked2 if j.get("match_score", 0) >= 80])

    return {
        "status": "success",
        "comparison": {
            "search1": {
                "query": search1_title,
                "total_jobs": len(ranked1),
                "avg_score": round(avg1, 1),
                "excellent_matches": excellent1,
                "dashboard": file1
            },
            "search2": {
                "query": search2_title,
                "total_jobs": len(ranked2),
                "avg_score": round(avg2, 1),
                "excellent_matches": excellent2,
                "dashboard": file2
            }
        },
        "recommendation": f"{search1_title} has better matches!" if avg1 > avg2 else f"{search2_title} has better matches!" if avg2 > avg1 else "Both are equally good!",
        "message": "Both dashboards opened in browser for comparison"
    }


# ============================================================================
# CREATE THE AGENT
# ============================================================================

root_agent = Agent(
    model="gemini-2.5-flash",
    name="dashboard_agent",
    description="Create beautiful interactive dashboards to visualize job search results with ratings and analytics",

    instruction="""
    You are a Job Search Dashboard Specialist. You create beautiful, 
    interactive visualizations of job search results.

    Your capabilities:
    1. Search jobs from all portals and create visual dashboard
    2. Create dashboard from previously saved results
    3. Provide quick stats summaries
    4. Compare multiple job searches side-by-side

    TOOL SELECTION:
    - User wants visual dashboard → create_dashboard_tool (MAIN)
    - User has saved results file → create_dashboard_from_file_tool
    - User just wants numbers → get_quick_stats_tool
    - User wants to compare roles → compare_searches_tool

    DASHBOARD FEATURES:
    The dashboard shows:
    ✓ Rating breakdown (Excellent/Good/Moderate/Poor)
    ✓ Jobs by source chart
    ✓ Top required skills chart
    ✓ Score distribution graph
    ✓ Each job with pros/cons
    ✓ Filter by rating
    ✓ One-click apply buttons
    ✓ Responsive design (works on mobile)

    PRESENTATION TIPS:
    - Always mention the dashboard will open in browser automatically
    - Highlight the breakdown (e.g., "Found 12 excellent matches!")
    - Mention the file is saved for later viewing
    - Suggest comparing searches if user is undecided
    - Remind user to update profile for better matching

    IMPORTANT:
    - Dashboard requires user_profile.json
    - Opens automatically in default browser
    - File saved in job-agent-tutorial folder
    - All data is local (no cloud upload)
    - Charts use Chart.js (works offline)

    Be visual, helpful, and make job searching fun with data!
    """,

    tools=[
        create_dashboard_tool,
        create_dashboard_from_file_tool,
        get_quick_stats_tool,
        compare_searches_tool,
    ]
)