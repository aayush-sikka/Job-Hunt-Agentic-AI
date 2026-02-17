# Job-Hunt-Agentic-AI
An intelligent AI agent that finds, matches, and applies to jobs across major Indian job portals.Built with Google's Agent Development Kit (ADK), 
this multi-phase agent automates your job search from discovery to application.🎯 What It Does
Searches jobs from Naukri, Indeed India, and Google Jobs simultaneously
Scores each job against your profile using AI (0-100 match score)
Ranks jobs by relevance with pros/cons analysis
Auto-fills application forms (name, email, phone, resume)
Tracks all applications to avoid duplicates
Provides prioritized application lists (High/Medium/Low priority)
🏗️ Architecture (5 Phases)Phase 1: Basic Agent
Mock company research - Learn ADK fundamentals

Tools: Company info search, Job market analysis
Status: ✅ Working
Phase 2: Job Scraping
Real job data from multiple sources

Sources: Google Jobs (SerpAPI), Career pages (Playwright)
Tools: Multi-source search, Company-specific search
Status: ✅ Working
Phase 3: Intelligent Matching
AI-powered job scoring using Gemini

Scores jobs 0-100 based on your profile
Provides pros/cons analysis
Generates priority application lists
Status: ✅ Working (slow - 1-2 min due to API calls)
Phase 4: Full Pipeline
Complete Indian job market coverage

Sources: Naukri.com, Indeed India, Google Jobs
Parallel searching with ThreadPoolExecutor
Combined matching and filtering
Status: ✅ Working
Phase 5: Auto-Apply
Automated application submission

Opens job applications in browser
Auto-fills forms with your data
Uploads resume automatically
Manual review before submission (safety)
Status: ⚠️ Built, needs testing
📋 RequirementsSystem

OS: Windows 10/11, macOS, or Linux
Python: 3.10 or higher
Browser: Chromium (auto-installed by Playwright)
API Keys (Free Tiers Available)

Gemini API - https://aistudio.google.com/apikey (Free)
SerpAPI - https://serpapi.com/manage-api-key (100 searches/month free)



