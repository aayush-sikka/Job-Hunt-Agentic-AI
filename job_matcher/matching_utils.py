"""
Job Matching Utilities
======================
LLM-based job matching and scoring using Gemini
"""

import os
import json
from typing import Dict, List
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))


def load_user_profile(profile_path: str = "user_profile.json") -> Dict:
    """Load user profile from JSON file."""
    try:
        with open(profile_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "error": "Profile not found",
            "message": "Please create user_profile.json with your details"
        }


def score_job_match(job: Dict, user_profile: Dict) -> Dict:
    """
    Score how well a job matches the user's profile using Gemini.
    
    Args:
        job: Job dictionary from scraping
        user_profile: User's profile data
        
    Returns:
        Dictionary with match score (0-100) and reasoning
    """
    if "error" in user_profile:
        return {"error": "Invalid user profile"}
    
    # Build the scoring prompt
    prompt = f"""Analyze this job match:

**Candidate:**
- Experience: {user_profile.get('experience', {}).get('total_years', 0)} years as {user_profile.get('experience', {}).get('current_role', 'N/A')}
- Skills: {user_profile.get('skills', {}).get('programming_languages', [])}
- Frameworks: {user_profile.get('skills', {}).get('frameworks', [])}
- Domain: {user_profile.get('skills', {}).get('domain_expertise', [])}
- Desired Roles: {user_profile.get('preferences', {}).get('desired_roles', [])}
- Locations: {user_profile.get('preferences', {}).get('preferred_locations', [])}
- Career Goals: {user_profile.get('career_goals', {}).get('short_term', 'N/A')}
- Summary: {user_profile.get('resume_summary', 'N/A')}

**Job:**
- Title: {job.get('title', 'N/A')}
- Company: {job.get('company', 'N/A')}
- Location: {job.get('location', 'N/A')}
- Description: {job.get('description', 'N/A')[:800]}
- Source: {job.get('source', 'N/A')}

Analyze match based on:
1. Skills match (most important)
2. Role alignment
3. Location match (anywhere in India is fine)
4. Career growth potential
5. Experience level fit

Return ONLY valid JSON:
{{
    "match_score": <0-100>,
    "match_level": "<excellent|good|moderate|weak|poor>",
    "reasoning": "<2-3 sentence explanation>",
    "pros": ["<pro1>", "<pro2>", "<pro3>"],
    "cons": ["<con1>", "<con2>"],
    "should_apply": <true|false>,
    "priority": "<high|medium|low>"
}}
"""
    
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt)
        
        # Parse JSON response
        response_text = response.text.strip()
        
        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text.replace("```json", "").replace("```", "").strip()
        elif response_text.startswith("```"):
            response_text = response_text.replace("```", "").strip()
        
        result = json.loads(response_text)
        
        # Add job details to result
        result["job_title"] = job.get("title")
        result["company"] = job.get("company")
        result["location"] = job.get("location")
        result["apply_link"] = job.get("apply_link")
        
        return result
        
    except json.JSONDecodeError as e:
        return {
            "error": "Failed to parse LLM response",
            "match_score": 50,
            "reasoning": "Could not analyze job match",
            "should_apply": False
        }
    except Exception as e:
        return {
            "error": f"Scoring failed: {str(e)}",
            "match_score": 0,
            "should_apply": False
        }


def rank_jobs_by_match(jobs: List[Dict], user_profile: Dict, top_n: int = 10) -> List[Dict]:
    """
    Score and rank multiple jobs by match quality.
    
    Args:
        jobs: List of job dictionaries
        user_profile: User profile
        top_n: Return only top N matches
        
    Returns:
        List of jobs with match scores, sorted by score (highest first)
    """
    scored_jobs = []
    
    for job in jobs:
        # Skip invalid entries
        if "error" in job or "warning" in job:
            continue
        
        # Score the job
        match_result = score_job_match(job, user_profile)
        
        # Combine job data with match result
        scored_job = {
            **job,
            "match_score": match_result.get("match_score", 0),
            "match_level": match_result.get("match_level", "unknown"),
            "match_reasoning": match_result.get("reasoning", ""),
            "match_pros": match_result.get("pros", []),
            "match_cons": match_result.get("cons", []),
            "should_apply": match_result.get("should_apply", False),
            "priority": match_result.get("priority", "low")
        }
        
        scored_jobs.append(scored_job)
    
    # Sort by match score (highest first)
    scored_jobs.sort(key=lambda x: x.get("match_score", 0), reverse=True)
    
    # Return top N
    return scored_jobs[:top_n]


def get_application_priority_list(jobs: List[Dict], user_profile: Dict) -> Dict:
    """
    Create a prioritized application list from scored jobs.
    
    Args:
        jobs: List of jobs (preferably already scored)
        user_profile: User profile
        
    Returns:
        Dictionary with jobs grouped by priority (high/medium/low)
    """
    # Score if not already scored
    if jobs and "match_score" not in jobs[0]:
        jobs = rank_jobs_by_match(jobs, user_profile, top_n=len(jobs))
    
    priority_list = {
        "high_priority": [],
        "medium_priority": [],
        "low_priority": [],
        "do_not_apply": []
    }
    
    for job in jobs:
        score = job.get("match_score", 0)
        
        if score >= 80 and job.get("should_apply", False):
            priority_list["high_priority"].append(job)
        elif score >= 60 and job.get("should_apply", False):
            priority_list["medium_priority"].append(job)
        elif score >= 40:
            priority_list["low_priority"].append(job)
        else:
            priority_list["do_not_apply"].append(job)
    
    return {
        "total_jobs_analyzed": len(jobs),
        "high_priority_count": len(priority_list["high_priority"]),
        "medium_priority_count": len(priority_list["medium_priority"]),
        "low_priority_count": len(priority_list["low_priority"]),
        "rejected_count": len(priority_list["do_not_apply"]),
        "jobs_by_priority": priority_list
    }