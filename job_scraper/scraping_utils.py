"""
Scraping Utilities for Job Agent
=================================
Contains reusable scraping functions for Google Jobs and career pages.
"""

import os
import asyncio
from typing import List, Dict, Optional
from serpapi import GoogleSearch
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

import nest_asyncio
nest_asyncio.apply()


# REPLACE scrape_career_page_sync with this:
def scrape_career_page_sync(
    url: str,
    company_name: Optional[str] = None,
    max_jobs: int = 20
) -> List[Dict]:
    """Synchronous wrapper for scrape_career_page."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(
            scrape_career_page(url, company_name, max_jobs)
        )
    finally:
        loop.close()

def scrape_google_jobs(
    query: str,
    location: str = "India",
    max_results: int = 10
) -> List[Dict]:
    """
    Scrape job listings from Google Jobs using SerpAPI.
    
    Args:
        query: Job search query (e.g., "Software Engineer")
        location: Location to search in (default: India)
        max_results: Maximum number of jobs to return
        
    Returns:
        List of job dictionaries
    """
    api_key = os.getenv("SERPAPI_KEY")
    
    if not api_key:
        return [{
            "error": "SERPAPI_KEY not found in environment variables",
            "message": "Get a free API key from https://serpapi.com/manage-api-key",
            "note": "Free tier includes 100 searches/month"
        }]
    
    try:
        params = {
            "api_key": api_key,
            "engine": "google_jobs",
            "q": query,
            "location": location,
            "hl": "en",
            "gl": "in",  # India
        }
        
        search = GoogleSearch(params)
        results = search.get_dict()
        
        if "error" in results:
            return [{"error": results["error"]}]
        
        jobs_results = results.get("jobs_results", [])[:max_results]
        
        structured_jobs = []
        for job in jobs_results:
            # Extract application type
            extensions = job.get("detected_extensions", {})
            apply_options = job.get("apply_options", [])
            
            # Determine if easy apply available
            easy_apply = any("easy" in str(opt).lower() for opt in apply_options) if apply_options else False
            
            structured_jobs.append({
                "title": job.get("title", "N/A"),
                "company": job.get("company_name", "N/A"),
                "location": job.get("location", "N/A"),
                "description": job.get("description", "N/A"),
                "via": job.get("via", "N/A"),
                "posted_at": extensions.get("posted_at", "N/A"),
                "schedule_type": extensions.get("schedule_type", "N/A"),
                "salary": extensions.get("salary", "Not specified"),
                "work_from_home": extensions.get("work_from_home", False),
                "apply_link": job.get("link", "N/A"),
                "apply_options": apply_options,
                "easy_apply": easy_apply,
                "source": "Google Jobs",
                "job_id": job.get("job_id", "N/A")
            })
        
        return structured_jobs
        
    except Exception as e:
        return [{"error": f"Failed to scrape Google Jobs: {str(e)}"}]


async def scrape_career_page(
    url: str,
    company_name: Optional[str] = None,
    max_jobs: int = 20
) -> List[Dict]:
    """
    Scrape job listings from a company career page using Playwright.
    
    Args:
        url: Career page URL
        company_name: Company name (optional)
        max_jobs: Maximum number of jobs to extract
        
    Returns:
        List of job dictionaries
    """
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            await page.set_extra_http_headers({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(2000)
            
            job_selectors = [
                'div[class*="job"]',
                'li[class*="job"]',
                'a[class*="job"]',
                'div[data-test*="job"]',
                'article',
            ]
            
            jobs_data = []
            
            for selector in job_selectors:
                try:
                    elements = await page.query_selector_all(selector)
                    
                    if len(elements) > 3:
                        for element in elements[:max_jobs]:
                            text = await element.inner_text()
                            
                            link = None
                            link_element = await element.query_selector("a")
                            if link_element:
                                link = await link_element.get_attribute("href")
                                if link and not link.startswith("http"):
                                    base_url = "/".join(url.split("/")[:3])
                                    link = base_url + link
                            
                            jobs_data.append({
                                "title": text.split("\n")[0] if text else "Job Listing",
                                "company": company_name or "Unknown",
                                "location": "See job details",
                                "description": text[:500] if text else "",
                                "apply_link": link or url,
                                "source": f"Career Page: {company_name or url}",
                                "easy_apply": False
                            })
                        
                        break
                        
                except Exception:
                    continue
            
            await browser.close()
            
            if not jobs_data:
                return [{
                    "warning": "No job listings found",
                    "url": url,
                    "suggestion": "Try using Google Jobs search instead."
                }]
            
            return jobs_data
            
    except PlaywrightTimeout:
        return [{"error": f"Timeout loading page: {url}"}]
    except Exception as e:
        return [{"error": f"Failed to scrape career page: {str(e)}"}]


def scrape_career_page_sync(url: str, company_name: Optional[str] = None, max_jobs: int = 20) -> List[Dict]:
    """Synchronous wrapper for scrape_career_page."""
    return asyncio.run(scrape_career_page(url, company_name, max_jobs))


async def auto_apply_to_job(job: Dict, user_profile: Dict) -> Dict:
    """
    Attempt to automatically apply to a job.
    
    IMPORTANT: This is a DEMONSTRATION function with safety checks.
    Real auto-apply requires:
    - Explicit user confirmation for each application
    - Proper authentication handling
    - Resume/cover letter customization
    - Rate limiting
    - Compliance with platform ToS
    
    Args:
        job: Job dictionary with apply_link
        user_profile: User's profile data (resume, contact info, etc.)
        
    Returns:
        Application result dictionary
    """
    # Safety check: Only proceed if user explicitly enabled auto-apply
    if not user_profile.get("auto_apply_enabled", False):
        return {
            "status": "skipped",
            "job_title": job.get("title"),
            "message": "Auto-apply is disabled. Enable it in your profile settings."
        }
    
    # Safety check: Require manual review for high-stakes applications
    if not job.get("easy_apply", False):
        return {
            "status": "manual_review_required",
            "job_title": job.get("title"),
            "apply_link": job.get("apply_link"),
            "message": "This job requires a full application. Please apply manually."
        }
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)  # Visible for safety
            page = await browser.new_page()
            
            # Navigate to application page
            await page.goto(job.get("apply_link"), timeout=30000)
            await page.wait_for_timeout(2000)
            
            # This is where real auto-fill logic would go
            # For safety, we just return a mock response
            
            await browser.close()
            
            return {
                "status": "pending_user_confirmation",
                "job_title": job.get("title"),
                "company": job.get("company"),
                "message": "Application opened. Please review and submit manually.",
                "apply_link": job.get("apply_link")
            }
            
    except Exception as e:
        return {
            "status": "error",
            "job_title": job.get("title"),
            "error": str(e)
        }