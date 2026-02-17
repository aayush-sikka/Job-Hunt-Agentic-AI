"""
Dashboard Generator
===================
Creates interactive HTML dashboards showing job matches, ratings, and analytics
"""

import os
import json
from typing import List, Dict
from datetime import datetime


def generate_dashboard_html(jobs: List[Dict], user_profile: Dict) -> str:
    """
    Generate interactive HTML dashboard with job ratings and analytics.
    
    Args:
        jobs: List of scored jobs
        user_profile: User profile data
        
    Returns:
        HTML string
    """
    
    # Separate jobs by rating
    excellent = [j for j in jobs if j.get("match_score", 0) >= 80]
    good = [j for j in jobs if 60 <= j.get("match_score", 0) < 80]
    moderate = [j for j in jobs if 40 <= j.get("match_score", 0) < 60]
    poor = [j for j in jobs if j.get("match_score", 0) < 40]
    
    # Count by source
    source_counts = {}
    for job in jobs:
        source = job.get("source", "Unknown")
        source_counts[source] = source_counts.get(source, 0) + 1
    
    # Average score
    avg_score = sum(j.get("match_score", 0) for j in jobs) / len(jobs) if jobs else 0
    
    # Get top skills from jobs
    all_skills = []
    for job in jobs:
        skills = job.get("skills", [])
        all_skills.extend(skills)
    
    skill_counts = {}
    for skill in all_skills:
        skill_counts[skill] = skill_counts.get(skill, 0) + 1
    
    top_skills = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job Search Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        
        .header {{
            background: white;
            padding: 30px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 30px;
        }}
        
        .header h1 {{
            color: #333;
            font-size: 2.5rem;
            margin-bottom: 10px;
        }}
        
        .header p {{
            color: #666;
            font-size: 1.1rem;
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .stat-card {{
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            text-align: center;
        }}
        
        .stat-card h3 {{
            color: #666;
            font-size: 0.9rem;
            text-transform: uppercase;
            margin-bottom: 10px;
        }}
        
        .stat-card .value {{
            font-size: 3rem;
            font-weight: bold;
            color: #667eea;
        }}
        
        .stat-card.excellent .value {{ color: #10b981; }}
        .stat-card.good .value {{ color: #3b82f6; }}
        .stat-card.moderate .value {{ color: #f59e0b; }}
        .stat-card.poor .value {{ color: #ef4444; }}
        
        .charts-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .chart-card {{
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }}
        
        .chart-card h3 {{
            color: #333;
            margin-bottom: 20px;
            font-size: 1.3rem;
        }}
        
        .jobs-section {{
            background: white;
            padding: 30px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 30px;
        }}
        
        .jobs-section h2 {{
            color: #333;
            margin-bottom: 20px;
            font-size: 1.8rem;
        }}
        
        .job-card {{
            background: #f8fafc;
            border-left: 5px solid #667eea;
            padding: 20px;
            margin-bottom: 15px;
            border-radius: 10px;
            transition: transform 0.2s;
        }}
        
        .job-card:hover {{
            transform: translateX(5px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }}
        
        .job-card.excellent {{ border-left-color: #10b981; }}
        .job-card.good {{ border-left-color: #3b82f6; }}
        .job-card.moderate {{ border-left-color: #f59e0b; }}
        .job-card.poor {{ border-left-color: #ef4444; }}
        
        .job-header {{
            display: flex;
            justify-content: space-between;
            align-items: start;
            margin-bottom: 10px;
        }}
        
        .job-title {{
            font-size: 1.3rem;
            color: #333;
            font-weight: 600;
        }}
        
        .match-badge {{
            background: #667eea;
            color: white;
            padding: 8px 16px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 1.1rem;
        }}
        
        .match-badge.excellent {{ background: #10b981; }}
        .match-badge.good {{ background: #3b82f6; }}
        .match-badge.moderate {{ background: #f59e0b; }}
        .match-badge.poor {{ background: #ef4444; }}
        
        .job-company {{
            color: #666;
            font-size: 1.1rem;
            margin-bottom: 5px;
        }}
        
        .job-location {{
            color: #999;
            font-size: 0.95rem;
            margin-bottom: 10px;
        }}
        
        .job-reasoning {{
            background: white;
            padding: 15px;
            border-radius: 8px;
            margin: 15px 0;
            font-size: 0.95rem;
            color: #555;
        }}
        
        .pros-cons {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin: 15px 0;
        }}
        
        .pros, .cons {{
            background: white;
            padding: 15px;
            border-radius: 8px;
        }}
        
        .pros h4 {{
            color: #10b981;
            margin-bottom: 10px;
        }}
        
        .cons h4 {{
            color: #ef4444;
            margin-bottom: 10px;
        }}
        
        .pros ul, .cons ul {{
            list-style: none;
            padding-left: 0;
        }}
        
        .pros li::before {{
            content: "✓ ";
            color: #10b981;
            font-weight: bold;
        }}
        
        .cons li::before {{
            content: "✗ ";
            color: #ef4444;
            font-weight: bold;
        }}
        
        .job-actions {{
            display: flex;
            gap: 10px;
            margin-top: 15px;
        }}
        
        .btn {{
            padding: 10px 20px;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
            transition: all 0.2s;
        }}
        
        .btn-primary {{
            background: #667eea;
            color: white;
        }}
        
        .btn-primary:hover {{
            background: #5568d3;
            transform: translateY(-2px);
        }}
        
        .btn-secondary {{
            background: #e2e8f0;
            color: #333;
        }}
        
        .btn-secondary:hover {{
            background: #cbd5e1;
        }}
        
        .filter-tabs {{
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}
        
        .filter-tab {{
            padding: 10px 20px;
            background: #f1f5f9;
            border: 2px solid transparent;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.2s;
        }}
        
        .filter-tab.active {{
            background: #667eea;
            color: white;
        }}
        
        .filter-tab:hover {{
            border-color: #667eea;
        }}
        
        @media (max-width: 768px) {{
            .header h1 {{ font-size: 1.8rem; }}
            .stats-grid {{ grid-template-columns: 1fr; }}
            .charts-grid {{ grid-template-columns: 1fr; }}
            .pros-cons {{ grid-template-columns: 1fr; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 Job Search Dashboard</h1>
            <p>Generated on {datetime.now().strftime("%B %d, %Y at %I:%M %p")}</p>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <h3>Total Jobs</h3>
                <div class="value">{len(jobs)}</div>
            </div>
            <div class="stat-card excellent">
                <h3>Excellent Match (80+)</h3>
                <div class="value">{len(excellent)}</div>
            </div>
            <div class="stat-card good">
                <h3>Good Match (60-79)</h3>
                <div class="value">{len(good)}</div>
            </div>
            <div class="stat-card moderate">
                <h3>Moderate Match (40-59)</h3>
                <div class="value">{len(moderate)}</div>
            </div>
            <div class="stat-card">
                <h3>Average Score</h3>
                <div class="value">{avg_score:.0f}%</div>
            </div>
        </div>
        
        <div class="charts-grid">
            <div class="chart-card">
                <h3>Jobs by Rating</h3>
                <canvas id="ratingChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>Jobs by Source</h3>
                <canvas id="sourceChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>Top Required Skills</h3>
                <canvas id="skillsChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>Match Score Distribution</h3>
                <canvas id="scoreChart"></canvas>
            </div>
        </div>
        
        <div class="jobs-section">
            <h2>All Jobs</h2>
            <div class="filter-tabs">
                <div class="filter-tab active" onclick="filterJobs('all')">All ({len(jobs)})</div>
                <div class="filter-tab" onclick="filterJobs('excellent')">Excellent ({len(excellent)})</div>
                <div class="filter-tab" onclick="filterJobs('good')">Good ({len(good)})</div>
                <div class="filter-tab" onclick="filterJobs('moderate')">Moderate ({len(moderate)})</div>
                <div class="filter-tab" onclick="filterJobs('poor')">Poor ({len(poor)})</div>
            </div>
            <div id="jobsList">
    """
    
    # Add job cards
    for job in sorted(jobs, key=lambda x: x.get("match_score", 0), reverse=True):
        score = job.get("match_score", 0)
        level = "excellent" if score >= 80 else "good" if score >= 60 else "moderate" if score >= 40 else "poor"
        
        pros = job.get("match_pros", [])
        cons = job.get("match_cons", [])
        
        html += f"""
                <div class="job-card {level}" data-level="{level}">
                    <div class="job-header">
                        <div>
                            <div class="job-title">{job.get('title', 'N/A')}</div>
                            <div class="job-company">🏢 {job.get('company', 'N/A')}</div>
                            <div class="job-location">📍 {job.get('location', 'N/A')} • {job.get('source', 'N/A')}</div>
                        </div>
                        <div class="match-badge {level}">{score}%</div>
                    </div>
                    
                    <div class="job-reasoning">
                        <strong>Why this match:</strong> {job.get('match_reasoning', 'No reasoning available')}
                    </div>
                    
                    <div class="pros-cons">
                        <div class="pros">
                            <h4>✓ Pros</h4>
                            <ul>
                                {"".join(f"<li>{pro}</li>" for pro in pros) if pros else "<li>No pros listed</li>"}
                            </ul>
                        </div>
                        <div class="cons">
                            <h4>✗ Cons</h4>
                            <ul>
                                {"".join(f"<li>{con}</li>" for con in cons) if cons else "<li>No cons listed</li>"}
                            </ul>
                        </div>
                    </div>
                    
                    <div class="job-actions">
                        <a href="{job.get('apply_link', '#')}" target="_blank" class="btn btn-primary">Apply Now</a>
                        <button class="btn btn-secondary" onclick="copyLink('{job.get('apply_link', '#')}')">Copy Link</button>
                    </div>
                </div>
        """
    
    html += f"""
            </div>
        </div>
    </div>
    
    <script>
        // Rating Distribution Chart
        new Chart(document.getElementById('ratingChart'), {{
            type: 'doughnut',
            data: {{
                labels: ['Excellent (80+)', 'Good (60-79)', 'Moderate (40-59)', 'Poor (<40)'],
                datasets: [{{
                    data: [{len(excellent)}, {len(good)}, {len(moderate)}, {len(poor)}],
                    backgroundColor: ['#10b981', '#3b82f6', '#f59e0b', '#ef4444']
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{ position: 'bottom' }}
                }}
            }}
        }});
        
        // Source Distribution Chart
        new Chart(document.getElementById('sourceChart'), {{
            type: 'bar',
            data: {{
                labels: {json.dumps(list(source_counts.keys()))},
                datasets: [{{
                    label: 'Jobs',
                    data: {json.dumps(list(source_counts.values()))},
                    backgroundColor: '#667eea'
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{ display: false }}
                }}
            }}
        }});
        
        // Top Skills Chart
        new Chart(document.getElementById('skillsChart'), {{
            type: 'horizontalBar',
            data: {{
                labels: {json.dumps([s[0] for s in top_skills])},
                datasets: [{{
                    label: 'Mentions',
                    data: {json.dumps([s[1] for s in top_skills])},
                    backgroundColor: '#764ba2'
                }}]
            }},
            options: {{
                responsive: true,
                indexAxis: 'y',
                plugins: {{
                    legend: {{ display: false }}
                }}
            }}
        }});
        
        // Score Distribution
        const scores = {json.dumps([j.get('match_score', 0) for j in jobs])};
        const scoreBuckets = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
        scores.forEach(score => {{
            const bucket = Math.floor(score / 10);
            scoreBuckets[bucket]++;
        }});
        
        new Chart(document.getElementById('scoreChart'), {{
            type: 'line',
            data: {{
                labels: ['0-9', '10-19', '20-29', '30-39', '40-49', '50-59', '60-69', '70-79', '80-89', '90-100'],
                datasets: [{{
                    label: 'Jobs',
                    data: scoreBuckets,
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    fill: true
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{ display: false }}
                }}
            }}
        }});
        
        // Filter jobs
        function filterJobs(level) {{
            const cards = document.querySelectorAll('.job-card');
            const tabs = document.querySelectorAll('.filter-tab');
            
            tabs.forEach(tab => tab.classList.remove('active'));
            event.target.classList.add('active');
            
            cards.forEach(card => {{
                if (level === 'all' || card.dataset.level === level) {{
                    card.style.display = 'block';
                }} else {{
                    card.style.display = 'none';
                }}
            }});
        }}
        
        // Copy link
        function copyLink(link) {{
            navigator.clipboard.writeText(link);
            alert('Link copied to clipboard!');
        }}
    </script>
</body>
</html>
    """
    
    return html


def save_dashboard(jobs: List[Dict], user_profile: Dict, filename: str = "job_dashboard.html") -> str:
    """Save dashboard to HTML file."""
    html = generate_dashboard_html(jobs, user_profile)
    
    filepath = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        filename
    )
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
    
    return filepath