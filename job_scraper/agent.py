"""
Phase 2: Job Scraping Agent with Auto-Apply
============================================
Real job scraping from Google Jobs and company career pages.
Includes intelligent job matching and auto-apply capabilities.
"""

from google.adk.agents import Agent
from .scraping_utils import (
    scrape_google_jobs,
    scrape_career_page_sync,
    auto_apply_to_job
)
from typing import List, Optional
import asyncio


# User profile - customize this with your actual details
USER_PROFILE = {
    "auto_apply_enabled": False,  # Set to True to enable auto-apply
    "name": "Your Name",
    "email": "your.email@example.com",
    "phone": "+91-XXXXXXXXXX",
    "location": "India",
    "resume_path": "path/to/resume.pdf",
    "skills": ["Python", "JavaScript", "Machine Learning"],
    "experience_years": 3,
    "preferred_roles": ["Software Engineer", "Data Scientist"],
    "preferred_locations": ["Bangalore", "Mumbai", "Remote"],
    "min_salary": 1000000,  # In INR (10 LPA)
}


def search_google_jobs_tool(
    job_title: str,
    location: str = "India",
    max_results: int = 10
) -> dict:
    """
    Search for jobs on Google Jobs aggregator in India.
    
    Use this tool when the user wants to find jobs for a specific role or keyword.
    Google Jobs aggregates listings from multiple job boards, company sites, and
    recruiting platforms across India.
    
    Args:
        job_title: The job title or search query (e.g., "Software Engineer", 
                   "Data Scientist Bangalore", "Product Manager remote")
        location: Geographic location for the search in India (e.g., "Bangalore", 
                  "Mumbai", "Delhi", "Remote", "India")
        max_results: Maximum number of jobs to return (1-20, default: 10)
        
    Returns:
        Dictionary with job listings including title, company, location,
        description, salary (if available), and application links
        
    Examples:
        - "Find Software Engineer jobs in Bangalore"
        - "Search for remote Data Scientist positions in India"
        - "What Product Manager jobs are available in Mumbai?"
    """
    jobs = scrape_google_jobs(job_title, location, max_results)
    
    if jobs and "error" in jobs[0]:
        return {
            "status": "error",
            "message": jobs[0].get("message", jobs[0].get("error")),
            "note": jobs[0].get("note", "")
        }
    
    return {
        "status": "success",
        "query": job_title,
        "location": location,
        "total_results": len(jobs),
        "jobs": jobs
    }


def scrape_company_careers_tool(
    career_page_url: str,
    company_name: Optional[str] = None,
    max_jobs: int = 20
) -> dict:
    """
    Scrape job listings directly from a company's career page.
    
    Use this tool when the user wants to see jobs at a specific company,
    or when they provide a careers page URL. This gets jobs directly from
    the company rather than aggregators.
    
    Args:
        career_page_url: Full URL to the company's careers/jobs page
                        (e.g., "https://careers.google.com", 
                         "https://www.microsoft.com/en-in/careers")
        company_name: Name of the company (optional, for labeling)
        max_jobs: Maximum number of job listings to extract (default: 20)
        
    Returns:
        Dictionary with job listings from the company's career page
        
    Examples:
        - "Show me jobs at Google India"
        - "What positions does Microsoft have in India?"
        - "Check TCS careers page for fresher roles"
    """
    jobs = scrape_career_page_sync(career_page_url, company_name, max_jobs)
    
    if jobs and "error" in jobs[0]:
        return {
            "status": "error",
            "message": jobs[0]["error"],
            "suggestion": "Try searching Google Jobs for this company instead"
        }
    
    if jobs and "warning" in jobs[0]:
        return {
            "status": "warning",
            "message": jobs[0]["warning"],
            "suggestion": jobs[0].get("suggestion", "")
        }
    
    return {
        "status": "success",
        "company": company_name or "Unknown",
        "url": career_page_url,
        "total_results": len(jobs),
        "jobs": jobs
    }


def filter_jobs_by_criteria(
    jobs: List[dict],
    min_salary: Optional[int] = None,
    required_skills: Optional[List[str]] = None,
    locations: Optional[List[str]] = None,
    easy_apply_only: bool = False
) -> dict:
    """
    Filter job listings based on user criteria.
    
    Use this tool to narrow down job results based on specific requirements
    like salary, skills, location, or application type.
    
    Args:
        jobs: List of job dictionaries to filter
        min_salary: Minimum salary in INR (optional)
        required_skills: List of required skills (optional)
        locations: Preferred locations (optional)
        easy_apply_only: Only show jobs with easy apply (default: False)
        
    Returns:
        Dictionary with filtered jobs and filtering stats
        
    Examples:
        - Filter jobs for those paying above 10 LPA
        - Show only jobs requiring Python and Machine Learning
        - Filter for Bangalore or Remote positions only
    """
    filtered = []
    
    for job in jobs:
        # Skip if not a valid job entry
        if "error" in job or "warning" in job:
            continue
        
        # Filter by easy apply
        if easy_apply_only and not job.get("easy_apply", False):
            continue
        
        # Filter by location
        if locations:
            job_location = job.get("location", "").lower()
            if not any(loc.lower() in job_location for loc in locations):
                continue
        
        # Filter by skills (basic keyword matching in description)
        if required_skills:
            description = (job.get("description", "") + " " + job.get("title", "")).lower()
            if not any(skill.lower() in description for skill in required_skills):
                continue
        
        # TODO: Salary filtering (requires parsing salary strings)
        
        filtered.append(job)
    
    return {
        "status": "success",
        "original_count": len(jobs),
        "filtered_count": len(filtered),
        "filters_applied": {
            "min_salary": min_salary,
            "required_skills": required_skills,
            "locations": locations,
            "easy_apply_only": easy_apply_only
        },
        "jobs": filtered
    }


def apply_to_job_tool(
    job_id: str,
    job_title: str,
    company: str,
    apply_link: str,
    auto_apply: bool = False
) -> dict:
    """
    Apply to a specific job or open the application page.
    
    IMPORTANT: Auto-apply requires user confirmation and is disabled by default
    for safety. This tool will open the application page for manual review.
    
    Args:
        job_id: Unique identifier for the job
        job_title: Title of the position
        company: Company name
        apply_link: URL to the application page
        auto_apply: Whether to attempt auto-fill (requires user profile setup)
        
    Returns:
        Application status and next steps
        
    Examples:
        - "Apply to this Software Engineer role at Google"
        - "I want to apply to the Data Scientist position"
    """
    job_data = {
        "job_id": job_id,
        "title": job_title,
        "company": company,
        "apply_link": apply_link,
        "easy_apply": False  # Determined from scraping
    }
    
    if auto_apply and USER_PROFILE.get("auto_apply_enabled"):
        # Run async auto-apply
        result = asyncio.run(auto_apply_to_job(job_data, USER_PROFILE))
        return result
    else:
        return {
            "status": "manual_application",
            "job_title": job_title,
            "company": company,
            "apply_link": apply_link,
            "message": "Please click the link to apply manually. "
                      "Auto-apply is currently disabled for safety.",
            "note": "To enable auto-apply, set auto_apply_enabled=True in USER_PROFILE"
        }


root_agent = Agent(
    model="gemini-2.5-flash",
    name="job_scraper_and_applicator",
    description="An intelligent job search agent that finds, filters, and applies to jobs in India",
    
    instruction="""
    You are an expert Job Search and Application Agent helping users find 
    and apply to jobs in India.
    
    Your capabilities:
    1. Search Google Jobs for any role, location, or keyword (India-focused)
    2. Scrape job listings from company career pages
    3. Filter jobs based on salary, skills, location, and application type
    4. Assist with job applications (manual review required for safety)
    
    Workflow for job search requests:
    1. Use search_google_jobs_tool to find relevant positions
    2. If user has specific criteria, use filter_jobs_by_criteria to narrow results
    3. Present top matches with key details (title, company, location, salary)
    4. If user wants to apply, use apply_to_job_tool (opens application page)
    
    Guidelines:
    - Always default to India locations unless specified otherwise
    - Highlight remote/work-from-home opportunities
    - Show salary when available (in INR/LPA)
    - Mention if a job has "easy apply" option
    - For applications, explain that manual review is required for safety
    - Be proactive: suggest filtering if results are too broad
    - Prioritize quality over quantity
    
    Safety notes:
    - Auto-apply is DISABLED by default (requires explicit user setup)
    - Always open applications for manual review
    - Never submit applications without user confirmation
    - Respect rate limits and website Terms of Service
    
    Be helpful, informative, and action-oriented!
    """,
    
    tools=[
        search_google_jobs_tool,
        scrape_company_careers_tool,
        filter_jobs_by_criteria,
        apply_to_job_tool,
    ]
)