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
```

## Trustworthy local training metrics

Both `GET /api/dashboard` and `GET /api/campaign/<id>/results` now use
the same SQLite-backed analytics path. The event endpoint validates the
event type and a short token-shaped local campaign ID, commits one record,
and acknowledges it only after the write succeeds. The dashboard therefore
retains recorded events across application restarts and does not count
failed writes. The default ID remains `local-dashboard-demo`.

Each response reads exact totals and the latest 100 allowlisted event
records in a single database read transaction. The campaign endpoint
restricts both queries to its selected campaign. `event_count` is the
total number of supported events, while `events_limit` and
`events_truncated` describe the bounded recent history. Storage errors
return a generic HTTP 503 rather than misleading zero metrics or a success
response. Older databases get the campaign index on startup; existing
events are preserved and unsupported legacy event types are omitted from
analytics.

These are counts of simulated local training events, **not** distinct
participants, real delivery results, or a validated measure of human
awareness. Repeated submissions are separate events; the endpoint is
not idempotent. The lab remains a single shared authenticated space,
not a multi-tenant service. It does not need real participant information,
external campaigns, email delivery or credential collection.

Run the local regression suite:

```bash
python -m pytest -q
```

The persistence tests use temporary SQLite databases, synthetic users
and events, and the actual Flask login, CSRF and results routes.
