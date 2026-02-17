"""
Phase 4: Multi-Source Job Scrapers
====================================
Reliable scrapers for Indian job market using:
- Google Jobs (SerpAPI)
- Indeed India (SerpAPI)
- Naukri.com (requests + BeautifulSoup)
"""

import os
import re
import time
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from serpapi import GoogleSearch
from dotenv import load_dotenv

load_dotenv()


# ============================================================================
# 1. GOOGLE JOBS (SerpAPI) - Most Reliable
# ============================================================================

def scrape_google_jobs(
    query: str,
    location: str = "India",
    max_results: int = 10
) -> List[Dict]:
    """Search Google Jobs via SerpAPI."""
    api_key = os.getenv("SERPAPI_KEY")
    if not api_key:
        return [{"error": "SERPAPI_KEY not found"}]

    try:
        params = {
            "api_key": api_key,
            "engine": "google_jobs",
            "q": query,
            "location": location,
            "hl": "en",
            "gl": "in",
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        if "error" in results:
            return [{"error": results["error"]}]

        jobs = []
        for job in results.get("jobs_results", [])[:max_results]:
            ext = job.get("detected_extensions", {})
            jobs.append({
                "title": job.get("title", "N/A"),
                "company": job.get("company_name", "N/A"),
                "location": job.get("location", "N/A"),
                "description": job.get("description", "N/A")[:500],
                "salary": ext.get("salary", "Not specified"),
                "posted_at": ext.get("posted_at", "N/A"),
                "schedule_type": ext.get("schedule_type", "N/A"),
                "apply_link": job.get("link", "N/A"),
                "source": "Google Jobs"
            })
        return jobs

    except Exception as e:
        return [{"error": f"Google Jobs failed: {str(e)}"}]


# ============================================================================
# 2. INDEED INDIA (SerpAPI) - Reliable with Salary Data
# ============================================================================

def scrape_indeed_india(
    query: str,
    location: str = "India",
    max_results: int = 10
) -> List[Dict]:
    """Search Indeed India via SerpAPI."""
    api_key = os.getenv("SERPAPI_KEY")
    if not api_key:
        return [{"error": "SERPAPI_KEY not found"}]

    try:
        params = {
            "api_key": api_key,
            "engine": "indeed",
            "q": query,
            "l": location,
            "country": "in",
            "hl": "en",
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        if "error" in results:
            return [{"error": results["error"]}]

        jobs = []
        for job in results.get("jobs_results", [])[:max_results]:
            jobs.append({
                "title": job.get("title", "N/A"),
                "company": job.get("company_name", "N/A"),
                "location": job.get("location", "N/A"),
                "description": job.get("description", "N/A")[:500],
                "salary": job.get("salary", "Not specified"),
                "posted_at": job.get("date", "N/A"),
                "apply_link": f"https://in.indeed.com/viewjob?jk={job.get('id', '')}",
                "source": "Indeed India"
            })
        return jobs

    except Exception as e:
        return [{"error": f"Indeed failed: {str(e)}"}]


# ============================================================================
# 3. NAUKRI.COM (requests + BeautifulSoup) - India Specific
# ============================================================================

def scrape_naukri(
    query: str,
    location: str = "india",
    max_results: int = 10
) -> List[Dict]:
    """
    Scrape Naukri.com using requests and BeautifulSoup.
    More stable than Playwright for Naukri.
    """
    # Build search URL
    query_slug = query.lower().replace(" ", "-")
    location_slug = location.lower().replace(" ", "-")

    if location.lower() in ["india", ""]:
        url = f"https://www.naukri.com/{query_slug}-jobs"
    else:
        url = f"https://www.naukri.com/{query_slug}-jobs-in-{location_slug}"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
    }

    try:
        # Add delay to avoid rate limiting
        time.sleep(2)

        response = requests.get(url, headers=headers, timeout=15)

        if response.status_code != 200:
            return [{
                "error": f"Naukri returned status {response.status_code}",
                "suggestion": "Try again later or use Google Jobs instead"
            }]

        soup = BeautifulSoup(response.text, "lxml")

        jobs = []

        # Try multiple selectors for Naukri job cards
        # Naukri uses different class names across sections
        job_cards = (
            soup.find_all("article", class_=re.compile(r"jobTuple|job-tuple|srp")) or
            soup.find_all("div", class_=re.compile(r"jobTuple|srp-jobtuple")) or
            soup.find_all("div", class_=re.compile(r"job-card|jobCard"))
        )

        if not job_cards:
            # Try finding via JSON data embedded in page
            scripts = soup.find_all("script", type="application/ld+json")
            for script in scripts:
                try:
                    import json
                    data = json.loads(script.string)
                    if isinstance(data, list):
                        for item in data[:max_results]:
                            if item.get("@type") == "JobPosting":
                                jobs.append({
                                    "title": item.get("title", "N/A"),
                                    "company": item.get("hiringOrganization", {}).get("name", "N/A"),
                                    "location": item.get("jobLocation", {}).get("address", {}).get("addressLocality", location),
                                    "description": item.get("description", "N/A")[:500],
                                    "salary": "See job details",
                                    "posted_at": item.get("datePosted", "N/A"),
                                    "apply_link": item.get("url", url),
                                    "source": "Naukri.com"
                                })
                except Exception:
                    continue

            if jobs:
                return jobs[:max_results]

            return [{
                "warning": "Naukri blocked the request or changed structure",
                "url": url,
                "suggestion": "Use Google Jobs search instead - it includes Naukri listings"
            }]

        # Extract from job cards
        for card in job_cards[:max_results]:
            try:
                # Title
                title_el = (
                    card.find("a", class_=re.compile(r"title|jobTitle")) or
                    card.find("h2") or
                    card.find("h3")
                )
                title = title_el.get_text(strip=True) if title_el else "N/A"
                link = title_el.get("href", url) if title_el else url

                # Company
                company_el = card.find(class_=re.compile(r"comp-name|companyName|company"))
                company = company_el.get_text(strip=True) if company_el else "N/A"

                # Experience
                exp_el = card.find(class_=re.compile(r"exp|experience"))
                experience = exp_el.get_text(strip=True) if exp_el else "N/A"

                # Salary
                sal_el = card.find(class_=re.compile(r"sal|salary"))
                salary = sal_el.get_text(strip=True) if sal_el else "Not disclosed"

                # Location
                loc_el = card.find(class_=re.compile(r"loc|location"))
                job_location = loc_el.get_text(strip=True) if loc_el else location

                # Skills
                skill_els = card.find_all(class_=re.compile(r"tag|skill"))
                skills = [s.get_text(strip=True) for s in skill_els[:5]]

                if title and title != "N/A":
                    jobs.append({
                        "title": title,
                        "company": company,
                        "location": job_location,
                        "experience": experience,
                        "salary": salary,
                        "skills": skills,
                        "apply_link": link if link.startswith("http") else f"https://www.naukri.com{link}",
                        "source": "Naukri.com"
                    })

            except Exception:
                continue

        if not jobs:
            return [{
                "warning": "No jobs extracted from Naukri",
                "url": url,
                "suggestion": "Google Jobs includes Naukri listings - try that instead"
            }]

        return jobs

    except requests.Timeout:
        return [{"error": "Naukri request timed out"}]
    except Exception as e:
        return [{"error": f"Naukri scraping failed: {str(e)}"}]


# ============================================================================
# 4. COMBINED SEARCH - All Sources
# ============================================================================

def search_all_sources(
    job_title: str,
    location: str = "India",
    max_per_source: int = 5,
    sources: List[str] = None
) -> Dict:
    """
    Search all job sources and combine results.
    Uses threading to run searches in parallel (avoids asyncio conflicts).
    """
    if sources is None:
        sources = ["google", "indeed", "naukri"]

    from concurrent.futures import ThreadPoolExecutor, as_completed

    all_jobs = []
    source_stats = {}

    def fetch_google():
        jobs = scrape_google_jobs(job_title, location, max_per_source)
        valid = [j for j in jobs if "error" not in j and "warning" not in j]
        return "Google Jobs", valid

    def fetch_indeed():
        jobs = scrape_indeed_india(job_title, location, max_per_source)
        valid = [j for j in jobs if "error" not in j and "warning" not in j]
        return "Indeed India", valid

    def fetch_naukri():
        jobs = scrape_naukri(job_title, location, max_per_source)
        valid = [j for j in jobs if "error" not in j and "warning" not in j]
        return "Naukri", valid

    # Map source names to functions
    fetch_map = {
        "google": fetch_google,
        "indeed": fetch_indeed,
        "naukri": fetch_naukri,
    }

    # Run selected sources in parallel using threads (not asyncio)
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(fetch_map[src]): src
            for src in sources
            if src in fetch_map
        }

        for future in as_completed(futures):
            try:
                source_name, jobs = future.result()
                source_stats[source_name] = len(jobs)
                all_jobs.extend(jobs)
                print(f"✓ {source_name}: {len(jobs)} jobs found")
            except Exception as e:
                src = futures[future]
                source_stats[src] = 0
                print(f"✗ {src} failed: {str(e)}")

    return {
        "total_jobs": len(all_jobs),
        "source_stats": source_stats,
        "jobs": all_jobs
    }