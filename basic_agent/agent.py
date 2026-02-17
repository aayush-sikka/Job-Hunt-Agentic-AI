"""
Phase 1: Basic Google ADK Agent
================================
Learn ADK fundamentals with a simple job research assistant
"""

from google.adk.agents import Agent


def search_company_info(company_name: str) -> dict:
    """
    Search for basic information about a company.
    
    Use this tool when the user asks about a specific company, employer,
    or wants to know about working at a particular organization.
    
    Args:
        company_name: The name of the company to research
        
    Returns:
        Dictionary with company information including industry, size, 
        locations, and career page URL
    """
    mock_companies = {
        "Google": {
            "name": "Google",
            "industry": "Technology",
            "size": "100,000+ employees",
            "locations": ["Mountain View, CA", "New York, NY", "London, UK"],
            "known_for": "Search engine, Cloud computing, AI/ML",
            "career_page": "https://careers.google.com",
            "culture": "Innovation-focused, data-driven, excellent benefits"
        },
        "Netflix": {
            "name": "Netflix",
            "industry": "Entertainment/Streaming",
            "size": "10,000+ employees",
            "locations": ["Los Gatos, CA", "Los Angeles, CA", "Remote options"],
            "known_for": "Streaming service, Original content production",
            "career_page": "https://jobs.netflix.com",
            "culture": "Freedom and responsibility, high performance"
        },
        "Tesla": {
            "name": "Tesla",
            "industry": "Automotive/Clean Energy",
            "size": "100,000+ employees",
            "locations": ["Austin, TX", "Fremont, CA", "Berlin, Germany"],
            "known_for": "Electric vehicles, Solar energy, Battery tech",
            "career_page": "https://www.tesla.com/careers",
            "culture": "Fast-paced, mission-driven, long hours"
        }
    }
    
    for key, value in mock_companies.items():
        if company_name.lower() in key.lower():
            return {"status": "success", "data": value}
    
    return {
        "status": "not_found",
        "message": f"No data found for {company_name}.",
        "suggestion": "Try: Google, Netflix, Tesla, Meta, Amazon"
    }


def analyze_job_market(role: str, location: str = "United States") -> dict:
    """
    Analyze the current job market for a specific role.
    
    Use this tool when the user asks about job market trends, demand for 
    a role, salary information, or what skills are needed for a position.
    
    Args:
        role: The job title or role to analyze
        location: Geographic location to focus on
        
    Returns:
        Market analysis including demand, salary range, top skills
    """
    market_data = {
        "Software Engineer": {
            "demand": "Very High",
            "avg_salary": "$120,000 - $180,000",
            "top_skills": ["Python", "JavaScript", "System Design", "Algorithms"],
            "trending_skills": ["AI/ML", "Kubernetes", "React"],
            "outlook": "Strong growth expected"
        },
        "Data Scientist": {
            "demand": "High",
            "avg_salary": "$110,000 - $160,000",
            "top_skills": ["Python", "SQL", "Machine Learning", "Statistics"],
            "trending_skills": ["Deep Learning", "LLMs", "MLOps"],
            "outlook": "Steady demand"
        },
        "Product Manager": {
            "demand": "High",
            "avg_salary": "$130,000 - $190,000",
            "top_skills": ["Product Strategy", "Data Analysis", "Communication"],
            "trending_skills": ["AI Product Management", "Growth"],
            "outlook": "Competitive field"
        }
    }
    
    for key, value in market_data.items():
        if role.lower() in key.lower() or key.lower() in role.lower():
            return {
                "status": "success",
                "role": key,
                "location": location,
                "data": value
            }
    
    return {
        "status": "generic",
        "role": role,
        "location": location,
        "message": f"General market data for {role}",
        "data": {
            "demand": "Moderate to High",
            "avg_salary": "$70,000 - $150,000",
            "suggestion": "Try: Software Engineer, Data Scientist, Product Manager"
        }
    }


root_agent = Agent(
    model="gemini-2.5-flash",
    name="job_research_assistant",
    description="A helpful assistant for researching companies and job markets",
    instruction="""You are a knowledgeable Job Research Assistant.
    
Your capabilities:
- Search for detailed company information (culture, size, locations)
- Analyze job market trends for different roles
- Provide salary insights and skill recommendations

Guidelines:
1. Use the tools when users ask about companies or job markets
2. Provide clear, organized answers with specific data points
3. Be encouraging and helpful
4. If asked to compare, call tools for each option then synthesize
""",
    tools=[search_company_info, analyze_job_market]
)