from flask import Flask, render_template, jsonify, request, session, redirect, url_for
import os
from dotenv import load_dotenv
from functools import wraps
from flask_talisman import Talisman
from database.db import (
    initialize_database,
    save_campaign,
    get_campaign as get_campaign_from_db,
    get_campaigns,
    save_training_event,
    get_training_events,
    authenticate_user,
)
from ai.results import ResultCollector
from ai.analyzer import AwarenessAnalyzer
from ai.campaign import CampaignBuilder
from ai.scenario_generator import generate_scenario
from ai.llm_client import MockLLMClient

load_dotenv()
from flask import Flask
from flask_wtf.csrf import CSRFProtect
app = Flask(__name__)
csrf = CSRFProtect(app)
from flask_wtf.csrf import generate_csrf
app.secret_key = os.environ["FLASK_SECRET_KEY"]

Talisman(
    app,
    content_security_policy=False,
    force_https=False,
)


app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
)

initialize_database()


def login_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({
                "status": "error",
                "message": "Authentication required"
            }), 401

        return view_function(*args, **kwargs)

    return wrapped_view

@app.route("/api/csrf-token")
@login_required
def csrf_token():
    return jsonify({
        "csrf_token": generate_csrf()
    })
# ---------------------------------------------------------
# Local dashboard data
# ---------------------------------------------------------

collector = ResultCollector()
analyzer = AwarenessAnalyzer()

campaign_builder = CampaignBuilder()
llm_client = MockLLMClient()

# Phase 11 temporary in-memory campaign storage.
# Database will be introduced in Phase 14.
campaigns = {}
# ---------------------------------------------------------

# PHASE 15 — LOGIN

# ---------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET":
          token = generate_csrf()
          return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>PhishGuard AI — Login</title>

        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;

                background:
                    radial-gradient(
                        circle at 50% 30%,
                        rgba(0, 255, 170, 0.08),
                        transparent 35%
                    ),
                    #050807;

                color: #d8ffe9;
                font-family:
                    "Courier New",
                    monospace;

                overflow: hidden;
            }

            /* Hacker-style background grid */

            body::before {
                content: "";
                position: fixed;
                inset: 0;

                background-image:
                    linear-gradient(
                        rgba(0, 255, 170, 0.035) 1px,
                        transparent 1px
                    ),
                    linear-gradient(
                        90deg,
                        rgba(0, 255, 170, 0.035) 1px,
                        transparent 1px
                    );

                background-size: 45px 45px;
                pointer-events: none;
            }

            .login-container {
                width: 100%;
                max-width: 430px;
                padding: 25px;
                position: relative;
                z-index: 1;
            }

            .brand {
                text-align: center;
                margin-bottom: 28px;
            }

            .brand-icon {
                font-size: 42px;
                margin-bottom: 10px;

                color: #00ff9c;

                text-shadow:
                    0 0 10px rgba(0, 255, 156, 0.8),
                    0 0 25px rgba(0, 255, 156, 0.4);
            }

            .brand h1 {
                font-size: 28px;
                letter-spacing: 4px;
                color: #00ff9c;

                text-shadow:
                    0 0 8px rgba(0, 255, 156, 0.7);
            }

            .brand p {
                margin-top: 8px;
                font-size: 11px;
                letter-spacing: 2px;
                color: #78a98d;
            }

            .login-card {
                padding: 32px;

                background:
                    linear-gradient(
                        145deg,
                        rgba(10, 25, 20, 0.97),
                        rgba(5, 12, 10, 0.97)
                    );

                border: 1px solid rgba(0, 255, 156, 0.35);
                border-radius: 10px;

                box-shadow:
                    0 0 25px rgba(0, 255, 156, 0.08),
                    inset 0 0 30px rgba(0, 255, 156, 0.025);
            }

            .terminal-header {
                display: flex;
                align-items: center;
                gap: 7px;
                margin-bottom: 25px;

                color: #5f8f76;
                font-size: 11px;
                letter-spacing: 1px;
            }

            .dot {
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background: #00ff9c;

                box-shadow:
                    0 0 8px rgba(0, 255, 156, 0.8);
            }

            .form-group {
                margin-bottom: 20px;
            }

            label {
                display: block;
                margin-bottom: 8px;

                color: #8cc9a5;
                font-size: 11px;
                letter-spacing: 1.5px;
                text-transform: uppercase;
            }

            input {
                width: 100%;
                padding: 13px 14px;

                background: #020504;

                border: 1px solid #204c38;
                border-radius: 5px;

                color: #d8ffe9;

                font-family: "Courier New", monospace;
                font-size: 14px;

                outline: none;

                transition:
                    border-color 0.2s,
                    box-shadow 0.2s;
            }

            input:focus {
                border-color: #00ff9c;

                box-shadow:
                    0 0 0 2px rgba(0, 255, 156, 0.08),
                    0 0 15px rgba(0, 255, 156, 0.12);
            }

            input::placeholder {
                color: #416653;
            }

            .login-button {
                width: 100%;
                margin-top: 8px;

                padding: 14px;

                border: 1px solid #00ff9c;
                border-radius: 5px;

                background:
                    rgba(0, 255, 156, 0.08);

                color: #00ff9c;

                font-family: "Courier New", monospace;
                font-size: 13px;
                font-weight: bold;
                letter-spacing: 2px;

                cursor: pointer;

                transition:
                    background 0.2s,
                    box-shadow 0.2s,
                    transform 0.2s;
            }

            .login-button:hover {
                background: rgba(0, 255, 156, 0.16);

                box-shadow:
                    0 0 20px rgba(0, 255, 156, 0.25);

                transform: translateY(-1px);
            }

            .security-status {
                margin-top: 22px;
                padding-top: 18px;

                border-top: 1px solid rgba(0, 255, 156, 0.12);

                display: flex;
                justify-content: space-between;

                color: #547a65;
                font-size: 10px;
                letter-spacing: 1px;
            }

            .online {
                color: #00ff9c;
            }

            .footer {
                margin-top: 22px;
                text-align: center;

                color: #355342;
                font-size: 9px;
                letter-spacing: 1px;
            }

            @media (max-width: 500px) {
                .login-container {
                    padding: 18px;
                }

                .login-card {
                    padding: 25px;
                }

                .brand h1 {
                    font-size: 23px;
                }
            }
        </style>
    </head>

    <body>

        <div class="login-container">

            <div class="brand">

                <div class="brand-icon">⌁</div>

                <h1>PHISHGUARD AI</h1>

                <p>SECURITY AWARENESS PLATFORM</p>

            </div>


            <div class="login-card">

                <div class="terminal-header">
                    <span class="dot"></span>
                    AUTHENTICATION TERMINAL
                </div>


                <form method="POST">
                   <input type="hidden" name="csrf_token" value="CSRF_TOKEN_PLACEHOLDER">
                    <div class="form-group">

                        <label for="username">
                            Username
                        </label>

                        <input
                            type="text"
                            id="username"
                            name="username"
                            placeholder="Enter username"
                            autocomplete="username"
                            required
                        >

                    </div>


                    <div class="form-group">

                        <label for="password">
                            Password
                        </label>

                        <input
                            type="password"
                            id="password"
                            name="password"
                            placeholder="Enter password"
                            autocomplete="current-password"
                            required
                        >

                    </div>


                    <button
                        type="submit"
                        class="login-button"
                    >
                        [ AUTHENTICATE ]
                    </button>

                </form>


                <div class="security-status">

                    <span>
                        LOCAL LAB
                    </span>

                    <span class="online">
                        ● SYSTEM READY
                    </span>

                </div>

            </div>


            <div class="footer">
                PHISHGUARD AI // SECURITY AWARENESS // AUTHORIZED ACCESS ONLY
            </div>

        </div>

    </body>
    </html>
    """.replace("CSRF_TOKEN_PLACEHOLDER", generate_csrf())
    username = request.form.get(
        "username",
        ""
    ).strip()

    password = request.form.get(
        "password",
        ""
    )

    user = authenticate_user(
        username,
        password
    )
    print("LOGIN DEBUG:", repr(username), "USER FOUND:", user is not None, flush=True)


    if user is None:
        return """
        <h3>Login failed</h3>
        <a href="/login">Try again</a>
        """, 401

    session["user_id"] = user["id"]
    session["username"] = user["username"]

    return redirect(
        url_for("dashboard")
    )


def build_dashboard_data():
    """
    Build dashboard metrics from the local ResultCollector.

    This dashboard only displays security-awareness training
    metrics. It does not send emails or collect credentials.
    """

    metrics = collector.get_metrics()

    analysis = analyzer.analyze(metrics)

    return {
        "status": "online",
        "service": "AI Phishing Simulator",

        "metrics": metrics,

        "awareness": {
            "score": analysis["awareness_score"],
            "risk_level": analysis["risk_level"],
            "recommendation": analysis["recommendation"],
        },

        "events": collector.get_events(),

        "campaigns": list(campaigns.values()),
    }


# ---------------------------------------------------------
# Dashboard
# ---------------------------------------------------------

@app.route("/")
def dashboard():

    if "user_id" not in session:
        return redirect(
            url_for("login")
        )

    return render_template(
        "dashboard.html"
    )


# ---------------------------------------------------------

# PHASE 15 — LOGOUT

# ---------------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )


@app.route("/health")
def health():
    return {
        "status": "online",
        "service": "AI Phishing Simulator"
    }


# ---------------------------------------------------------
# Dashboard API
# ---------------------------------------------------------

@app.route("/api/dashboard")
@login_required
def dashboard_api():
    return jsonify(build_dashboard_data())


# ---------------------------------------------------------
# Record local training event
# ---------------------------------------------------------

@app.route("/api/event/<event_type>", methods=["POST"])
@login_required
def record_event(event_type):
    """
    Record a local security-awareness training event.

    The campaign ID can be supplied as a query parameter:
        /api/event/reported?campaign_id=<id>

    If no campaign ID is supplied, the event is assigned to
    the local dashboard demo campaign.
    """

    campaign_id = request.args.get(
        "campaign_id",
        "local-dashboard-demo"
    )

    try:

        event = collector.record_event(
            campaign_id,
            event_type
        )

        save_training_event(
            campaign_id,
            event_type,
            event["timestamp"]
        )

        return jsonify({
            "status": "success",
            "event": event
        })

    except ValueError as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400
# ---------------------------------------------------------
# Create Campaign
# ---------------------------------------------------------

@app.route("/api/campaign", methods=["POST"])
@login_required
def create_campaign():

    try:

        data = request.get_json(silent=True) or {}

        campaign_name = str(
            data.get("name", "")
        ).strip()

        role = str(
            data.get("role", "Finance Employee")
        ).strip()

        topic = str(
            data.get("topic", "Invoice notification")
        ).strip()

        difficulty = str(
            data.get("difficulty", "Beginner")
        ).strip()

        # -------------------------------------------------
        # Input validation
        # -------------------------------------------------

        if not campaign_name:
            return jsonify({
                "status": "error",
                "message": "Campaign name is required"
            }), 400

        if len(campaign_name) > 100:
            return jsonify({
                "status": "error",
                "message": "Campaign name is too long"
            }), 400

        if len(role) > 100:
            return jsonify({
                "status": "error",
                "message": "Role is too long"
            }), 400

        if len(topic) > 200:
            return jsonify({
                "status": "error",
                "message": "Topic is too long"
            }), 400

        allowed_difficulties = {
            "Beginner",
            "Intermediate",
            "Advanced"
        }

        if difficulty not in allowed_difficulties:
            return jsonify({
                "status": "error",
                "message": "Invalid difficulty"
            }), 400

        # -------------------------------------------------
        # Generate awareness scenario
        # -------------------------------------------------

        scenario = generate_scenario(
            llm_client,
            role,
            topic,
            difficulty,
        )

        # -------------------------------------------------
        # Build campaign
        # -------------------------------------------------

        campaign = campaign_builder.create_campaign(
            scenario,
            campaign_name,
        )

        # -------------------------------------------------
        # Persist campaign in SQLite
        # -------------------------------------------------

        save_campaign(campaign)

        return jsonify({
            "status": "success",
            "campaign": campaign,
        }), 201

    except ValueError as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except Exception:

        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500
# ---------------------------------------------------------
# List Campaigns
# ---------------------------------------------------------

@app.route("/api/campaigns", methods=["GET"])
@login_required
def list_campaigns():
    stored_campaigns = get_campaigns()

    return jsonify({
        "status": "success",
        "count": len(stored_campaigns),
        "campaigns": stored_campaigns,
    })

# ---------------------------------------------------------
# Get Campaign Details
# ---------------------------------------------------------

@app.route("/api/campaign/<campaign_id>", methods=["GET"])
@login_required
def get_campaign(campaign_id):
    campaign = get_campaign_from_db(campaign_id)

    if campaign is None:
        return jsonify({
            "status": "error",
            "message": "Campaign not found"
        }), 404

    return jsonify({
        "status": "success",
        "campaign": campaign,
    })

# ---------------------------------------------------------
# Application start
# ---------------------------------------------------------
# ---------------------------------------------------------
# Campaign-specific results
# ---------------------------------------------------------

@app.route("/api/campaign/<campaign_id>/results")
@login_required
def campaign_results(campaign_id):
    campaign_events = get_training_events(campaign_id)

    metrics = {
        "delivered": 0,
        "opened": 0,
        "reported": 0,
        "training_completed": 0,
        "training_page_visited": 0,
    }

    for event in campaign_events:

        event_type = event.get("event")

        if event_type in metrics:
            metrics[event_type] += 1

    analysis = analyzer.analyze(metrics)

    return jsonify({
        "status": "success",
        "campaign_id": campaign_id,
        "metrics": metrics,
        "awareness": {
            "score": analysis["awareness_score"],
            "risk_level": analysis["risk_level"],
            "recommendation": analysis["recommendation"],
        },
        "events": campaign_events,
    })


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
