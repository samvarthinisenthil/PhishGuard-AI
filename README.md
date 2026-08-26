# PhishGuard AI — AI Phishing Simulator

## Overview

PhishGuard AI is a local cybersecurity awareness and phishing-simulation platform designed for controlled security training and defensive research.

The application allows users to create simulated security-awareness campaigns, generate training scenarios, record awareness events, analyze training activity, and view campaign metrics through a Flask-based web dashboard.

The platform is designed for local laboratory and educational use only.

## Features

- User authentication and session management
- CSRF-protected API requests
- Security headers using Flask-Talisman
- AI-assisted security-awareness scenario generation
- Campaign creation and management
- SQLite database persistence
- Training-event collection
- Awareness analysis
- Dashboard metrics
- Campaign results
- Automated testing with Pytest

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3 |
| Web Framework | Flask |
| Database | SQLite |
| Frontend | HTML / CSS / JavaScript |
| CSRF Protection | Flask-WTF |
| Security Headers | Flask-Talisman |
| Configuration | python-dotenv |
| AI Client | MockLLMClient / OpenAI client |
| Testing | Pytest |

## Project Structure

```text
ai-phishing-simulator/
├── ai/
│   ├── analyzer.py
│   ├── campaign.py
│   ├── llm_client.py
│   ├── results.py
│   ├── safety.py
│   ├── scenario_generator.py
│   └── workflow.py
├── database/
│   └── db.py
├── data/
│   └── phishguard.db
├── tests/
│   ├── test_analyzer.py
│   ├── test_campaign.py
│   ├── test_results.py
│   ├── test_scenario_generator.py
│   └── test_workflow.py
├── web/
│   ├── app.py
│   └── templates/
├── docs/
├── requirements.txt
├── pytest.ini
└── README.md
