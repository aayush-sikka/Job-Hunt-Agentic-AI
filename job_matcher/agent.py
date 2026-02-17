"""
Phase 3: Intelligent Job Matching Agent
========================================
Search jobs, score matches using LLM, and get personalized recommendations
"""

from google.adk.agents import Agent
import sys
import os

# Add parent directory to path to import from phase2
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from job_scraper.scraping_utils import scrape_google_jobs, scrape_career_page_sync
from .matching_utils import (
    load_user_profile,
    score_job_match,
    rank_jobs_by_match,
    get_application_priority_list
)
from typing import List, Optional


def search_and_match_jobs_tool(
    job_title: str,
    location: str = "India",
    max_results: int = 10,
    min_match_score: int = 50
) -> dict:
    """
    Search for jobs and automatically score them based on your profile.
    
    This is the MAIN tool - it combines job search with intelligent matching.
    Only shows jobs that meet your minimum match threshold.
    
    Args:
        job_title: The role you're looking for
        location: Where to search (default: India)
        max_results: How many jobs to find before filtering
        min_match_score: Minimum match score (0-100) to show (default: 50)
        
    Returns:
        Ranked list of jobs with match scores and recommendations
        
    Examples:
        - "Find Software Engineer jobs that match my profile"
        - "Search for Data Scientist roles and rank by match quality"
        - "Show me Product Manager positions I should apply to"
    """
    # Load user profile
    user_profile = load_user_profile()
    
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "User profile not found. Please create user_profile.json",
            "help": "Copy the template from the tutorial and customize it with your details"
        }
    
    # Search for jobs
    jobs = scrape_google_jobs(job_title, location, max_results)
    
    if not jobs or "error" in jobs[0]:
        return {
            "status": "error",
            "message": "Failed to find jobs",
            "details": jobs[0] if jobs else "No results"
        }
    
    # Score and rank jobs
    ranked_jobs = rank_jobs_by_match(jobs, user_profile, top_n=max_results)
    
    # Filter by minimum score
    filtered_jobs = [j for j in ranked_jobs if j.get("match_score", 0) >= min_match_score]
    
    return {
        "status": "success",
        "query": job_title,
        "location": location,
        "total_jobs_found": len(jobs),
        "jobs_analyzed": len(ranked_jobs),
        "jobs_matching_criteria": len(filtered_jobs),
        "min_match_score": min_match_score,
        "top_matches": filtered_jobs,
        "user_profile_summary": {
            "experience": f"{user_profile['experience']['total_years']} years",
            "current_role": user_profile['experience']['current_role'],
            "desired_roles": user_profile['preferences']['desired_roles'],
            "min_salary": f"{user_profile['preferences']['min_salary_lpa']} LPA"
        }
    }


def analyze_specific_job_tool(
    job_title: str,
    company: str,
    job_description: str,
    location: str = "India",
    salary: str = "Not specified"
) -> dict:
    """
    Analyze a specific job posting against your profile.
    
    Use this when the user has found a specific job and wants to know
    if they should apply.
    
    Args:
        job_title: The job title
        company: Company name
        job_description: Full job description
        location: Job location
        salary: Salary range if known
        
    Returns:
        Detailed match analysis with pros, cons, and recommendation
        
    Examples:
        - "Should I apply to this Senior Engineer role at Google?"
        - "Analyze this job posting for me"
    """
    user_profile = load_user_profile()
    
    if "error" in user_profile:
        return {
            "status": "error",
            "message": "User profile not found"
        }
    
    # Create job object
    job = {
        "title": job_title,
        "company": company,
        "description": job_description,
        "location": location,
        "salary": salary
    }
    
    # Score it
    match_result = score_job_match(job, user_profile)
    
    return {
        "status": "success",
        "job_title": job_title,
        "company": company,
        "analysis": match_result
    }


def get_priority_application_list_tool(
    job_title: str,
    location: str = "India",
    max_jobs_to_analyze: int = 20
) -> dict:
    """
    Get a prioritized list of jobs to apply to, grouped by urgency.
    
    This searches, scores, and organizes jobs into:
    - High Priority: Apply immediately (80+ match)
    - Medium Priority: Apply soon (60-79 match)
    - Low Priority: Apply if time permits (40-59 match)
    - Don't Apply: Poor matches (<40)
    
    Args:
        job_title: Role to search for
        location: Where to search
        max_jobs_to_analyze: How many jobs to analyze
        
    Returns:
        Jobs organized by application priority
        
    Examples:
        - "Give me a prioritized list of Software Engineer jobs"
        - "What jobs should I apply to first?"
    """
    user_profile = load_user_profile()
    
    if "error" in user_profile:
        return {"status": "error", "message": "User profile not found"}
    
    # Search for jobs
    jobs = scrape_google_jobs(job_title, location, max_jobs_to_analyze)
    
    if not jobs or "error" in jobs[0]:
        return {"status": "error", "message": "Failed to find jobs"}
    
    # Get priority list
    priority_list = get_application_priority_list(jobs, user_profile)
    
    return {
        "status": "success",
        "query": job_title,
        "location": location,
        "summary": {
            "total_analyzed": priority_list["total_jobs_analyzed"],
            "high_priority": priority_list["high_priority_count"],
            "medium_priority": priority_list["medium_priority_count"],
            "low_priority": priority_list["low_priority_count"],
            "rejected": priority_list["rejected_count"]
        },
        "application_plan": priority_list["jobs_by_priority"],
        "recommendation": f"Focus on the {priority_list['high_priority_count']} high-priority jobs first"
    }


def update_job_preferences_tool(
    min_salary_lpa: Optional[int] = None,
    preferred_locations: Optional[List[str]] = None,
    desired_roles: Optional[List[str]] = None,
    work_type: Optional[List[str]] = None
) -> dict:
    """
    Update your job search preferences in the profile.
    
    Use this when the user wants to adjust their search criteria.
    
    Args:
        min_salary_lpa: New minimum salary in LPA
        preferred_locations: Updated location preferences
        desired_roles: Updated role preferences
        work_type: Work type preferences (Remote, Hybrid, In-office)
        
    Returns:
        Confirmation of updated preferences
        
    Examples:
        - "Update my minimum salary to 20 LPA"
        - "I'm now willing to work in Mumbai too"
    """
    import json
    
    try:
        # Load current profile
        with open("user_profile.json", 'r') as f:
            profile = json.load(f)
        
        # Update preferences
        if min_salary_lpa:
            profile['preferences']['min_salary_lpa'] = min_salary_lpa
        if preferred_locations:
            profile['preferences']['preferred_locations'] = preferred_locations
        if desired_roles:
            profile['preferences']['desired_roles'] = desired_roles
        if work_type:
            profile['preferences']['work_type'] = work_type
        
        # Save updated profile
        with open("user_profile.json", 'w') as f:
            json.dump(profile, f, indent=2)
        
        return {
            "status": "success",
            "message": "Profile updated successfully",
            "updated_preferences": profile['preferences']
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to update profile: {str(e)}"
        }


root_agent = Agent(
    model="gemini-2.5-flash",
    name="intelligent_job_matcher",
    description="AI job search agent with intelligent matching - finds and ranks jobs based on your profile",
    
    instruction="""
    You are an expert AI Career Advisor that helps users find the BEST job matches,
    not just any jobs. You understand their profile deeply and only recommend 
    positions where they'll truly succeed.
    
    Your capabilities:
    1. Search and automatically score jobs based on user's profile
    2. Analyze specific job postings for match quality
    3. Create prioritized application lists (apply to best matches first)
    4. Update user preferences as their goals change
    
    Core workflow:
    1. When user asks for jobs, use search_and_match_jobs_tool (includes auto-scoring)
    2. Present only jobs above 50% match by default
    3. For each top match, highlight WHY it's a good fit
    4. Show match score, pros, cons, and clear apply recommendation
    5. Prioritize quality over quantity
    
    Guidelines:
    - Lead with match scores and reasoning (users trust this)
    - Highlight HIGH priority jobs (80+ match) - these are golden opportunities
    - Be honest about weaknesses (cons) - users appreciate transparency  
    - For weak matches (< 60), explain why and suggest better searches
    - Proactively suggest priority lists when users seem overwhelmed
    - Remind users to customize user_profile.json for better matching
    
    Conversation style:
    - Be a trusted advisor, not just a search engine
    - Explain the "why" behind match scores
    - Encourage users to apply to high-priority jobs
    - Discourage wasting time on poor matches
    - Ask clarifying questions to refine searches
    
    Important:
    - user_profile.json MUST exist for matching to work
    - If profile is missing, guide user to create it
    - Match scores are 0-100 (higher = better fit)
    - Only recommend jobs with "should_apply": true
    
    Be intelligent, honest, and focused on finding the RIGHT jobs, not just jobs.
    """,
    
    tools=[
        search_and_match_jobs_tool,
        analyze_specific_job_tool,
        get_priority_application_list_tool,
        update_job_preferences_tool,
    ]
)