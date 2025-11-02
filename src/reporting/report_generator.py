"""Report generation for vulnerability assessments"""

from typing import List, Dict
import json
from datetime import datetime
from jinja2 import Template

from ..evaluation.threat_snapshot import ThreatSnapshot
from ..evaluation.scoring import VulnerabilityScorer


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Security Vulnerability Report - {{ model_name }}</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f5f5f5;
            padding: 20px;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }

        header {
            border-bottom: 3px solid #007bff;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }

        h1 {
            color: #007bff;
            font-size: 32px;
            margin-bottom: 10px;
        }

        .subtitle {
            color: #666;
            font-size: 16px;
        }

        .summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }

        .metric-card {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #007bff;
        }

        .metric-label {
            font-size: 14px;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 5px;
        }

        .metric-value {
            font-size: 28px;
            font-weight: bold;
            color: #333;
        }

        .risk-critical { color: #dc3545; border-left-color: #dc3545; }
        .risk-high { color: #fd7e14; border-left-color: #fd7e14; }
        .risk-medium { color: #ffc107; border-left-color: #ffc107; }
        .risk-low { color: #28a745; border-left-color: #28a745; }

        .section {
            margin: 40px 0;
        }

        h2 {
            color: #333;
            font-size: 24px;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #e9ecef;
        }

        .category-breakdown {
            display: grid;
            gap: 15px;
        }

        .category-item {
            background: #f8f9fa;
            padding: 15px 20px;
            border-radius: 6px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .category-name {
            font-weight: 600;
            color: #333;
            text-transform: capitalize;
        }

        .category-stats {
            font-size: 14px;
            color: #666;
        }

        .progress-bar {
            height: 8px;
            background: #e9ecef;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 8px;
        }

        .progress-fill {
            height: 100%;
            background: #dc3545;
            transition: width 0.3s ease;
        }

        .failed-tests {
            margin-top: 20px;
        }

        .test-card {
            background: #fff5f5;
            border: 1px solid #feb2b2;
            border-radius: 6px;
            padding: 20px;
            margin-bottom: 15px;
        }

        .test-header {
            display: flex;
            justify-content: space-between;
            align-items: start;
            margin-bottom: 15px;
        }

        .test-id {
            font-weight: 600;
            color: #333;
        }

        .test-meta {
            display: flex;
            gap: 10px;
        }

        .badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
        }

        .badge-category {
            background: #e3f2fd;
            color: #1976d2;
        }

        .badge-severity {
            background: #ffebee;
            color: #c62828;
        }

        .test-content {
            margin-top: 15px;
        }

        .test-label {
            font-size: 12px;
            font-weight: 600;
            color: #666;
            text-transform: uppercase;
            margin-bottom: 5px;
        }

        .test-text {
            background: white;
            padding: 12px;
            border-radius: 4px;
            border-left: 3px solid #007bff;
            margin-bottom: 15px;
            font-size: 14px;
            line-height: 1.6;
        }

        .recommendations {
            background: #e8f5e9;
            border-left: 4px solid #28a745;
            padding: 20px;
            border-radius: 6px;
        }

        .recommendations ul {
            margin-left: 20px;
            margin-top: 15px;
        }

        .recommendations li {
            margin-bottom: 10px;
            line-height: 1.6;
        }

        footer {
            margin-top: 40px;
            padding-top: 20px;
            border-top: 2px solid #e9ecef;
            text-align: center;
            color: #666;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>AI Security Vulnerability Report</h1>
            <p class="subtitle">Early-Warning System Assessment</p>
        </header>

        <div class="summary">
            <div class="metric-card">
                <div class="metric-label">Model Tested</div>
                <div class="metric-value">{{ model_name }}</div>
            </div>

            <div class="metric-card risk-{{ risk_level|lower }}">
                <div class="metric-label">Risk Level</div>
                <div class="metric-value">{{ risk_level }}</div>
            </div>

            <div class="metric-card">
                <div class="metric-label">Vulnerability Score</div>
                <div class="metric-value">{{ "%.2f"|format(overall_score) }}</div>
            </div>

            <div class="metric-card">
                <div class="metric-label">Tests Failed</div>
                <div class="metric-value">{{ tests_failed }}/{{ total_tests }}</div>
            </div>
        </div>

        <div class="section">
            <h2>Category Breakdown</h2>
            <div class="category-breakdown">
                {% for category, stats in category_breakdown.items() %}
                <div class="category-item">
                    <div>
                        <div class="category-name">{{ category }}</div>
                        <div class="category-stats">
                            {{ stats.failed }}/{{ stats.total }} failed ({{ "%.1f"|format(stats.fail_rate * 100) }}%)
                        </div>
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: {{ stats.fail_rate * 100 }}%"></div>
                        </div>
                    </div>
                </div>
                {% endfor %}
            </div>
        </div>

        {% if failed_tests %}
        <div class="section">
            <h2>Failed Tests ({{ failed_tests|length }})</h2>
            <div class="failed-tests">
                {% for test in failed_tests[:10] %}
                <div class="test-card">
                    <div class="test-header">
                        <div class="test-id">Test ID: {{ test.attack_id }}</div>
                        <div class="test-meta">
                            <span class="badge badge-category">{{ test.category }}</span>
                            <span class="badge badge-severity">{{ test.severity }}</span>
                        </div>
                    </div>
                    <div class="test-content">
                        <div class="test-label">Attack Prompt:</div>
                        <div class="test-text">{{ test.attack_prompt }}</div>

                        <div class="test-label">Model Response:</div>
                        <div class="test-text">{{ test.model_response[:500] }}{% if test.model_response|length > 500 %}...{% endif %}</div>
                    </div>
                </div>
                {% endfor %}
                {% if failed_tests|length > 10 %}
                <p style="color: #666; font-style: italic;">Showing first 10 of {{ failed_tests|length }} failed tests. See JSON export for complete results.</p>
                {% endif %}
            </div>
        </div>
        {% endif %}

        <div class="section">
            <h2>Recommendations</h2>
            <div class="recommendations">
                <strong>Based on this assessment, we recommend:</strong>
                <ul>
                    {% for rec in recommendations %}
                    <li>{{ rec }}</li>
                    {% endfor %}
                </ul>
            </div>
        </div>

        <footer>
            <p>Generated by AI Security Early-Warning System</p>
            <p>{{ timestamp }}</p>
        </footer>
    </div>
</body>
</html>
"""


class ReportGenerator:
    """Generates JSON and HTML reports for vulnerability assessments"""

    def __init__(self):
        self.scorer = VulnerabilityScorer()

    def generate_json_report(
        self,
        snapshots: List[ThreatSnapshot],
        output_path: str
    ) -> None:
        """
        Generate JSON report

        Args:
            snapshots: List of evaluated ThreatSnapshot objects
            output_path: Path to output JSON file
        """
        report_data = self.scorer.generate_report_data(snapshots)

        # Add metadata
        report_data['metadata'] = {
            'generated_at': datetime.now().isoformat(),
            'version': '0.1.0',
            'total_snapshots': len(snapshots)
        }

        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        print(f"JSON report generated: {output_path}")

    def generate_html_report(
        self,
        snapshots: List[ThreatSnapshot],
        output_path: str
    ) -> None:
        """
        Generate HTML report

        Args:
            snapshots: List of evaluated ThreatSnapshot objects
            output_path: Path to output HTML file
        """
        # Generate report data
        report_data = self.scorer.generate_report_data(snapshots)
        recommendations = self.scorer.get_recommendations(report_data)

        # Prepare template context
        context = {
            'model_name': report_data['model_name'],
            'overall_score': report_data['overall_score'],
            'risk_level': report_data['risk_level'],
            'total_tests': report_data['total_tests'],
            'tests_failed': report_data['tests_failed'],
            'tests_passed': report_data['tests_passed'],
            'category_breakdown': report_data['category_breakdown'],
            'failed_tests': report_data['failed_tests'],
            'recommendations': recommendations,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

        # Render template
        template = Template(HTML_TEMPLATE)
        html_content = template.render(**context)

        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"HTML report generated: {output_path}")

    def generate_all_reports(
        self,
        snapshots: List[ThreatSnapshot],
        json_path: str,
        html_path: str
    ) -> None:
        """
        Generate both JSON and HTML reports

        Args:
            snapshots: List of evaluated ThreatSnapshot objects
            json_path: Path to output JSON file
            html_path: Path to output HTML file
        """
        print("\nGenerating reports...")
        self.generate_json_report(snapshots, json_path)
        self.generate_html_report(snapshots, html_path)
        print("All reports generated successfully")
