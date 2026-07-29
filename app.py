"""
Jiunge - USSD-based community sports club discovery and event platform
Africa's Talking Women in Tech Hackathon - Sports, Music & Entertainment - Nairobi, July 2026
"""

import os
import re
import logging
from flask import Flask, request, redirect
import africastalking
from dotenv import load_dotenv

from db import (
    init_db, get_categories, get_clubs_by_category, get_club,
    all_clubs, all_events, get_event, subscribe, get_subscriptions,
    all_subscriptions, rsvp, all_rsvps,
)

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("jiunge")

AT_USERNAME = os.getenv("AT_USERNAME", "sandbox")
AT_API_KEY = os.getenv("AT_API_KEY", "")

if not AT_API_KEY:
    logger.warning("AT_API_KEY not set - SMS sending will be simulated only.")

africastalking.initialize(AT_USERNAME, AT_API_KEY)
sms = africastalking.SMS

app = Flask(__name__)
init_db()

PHONE_RE = re.compile(r"^\+?254\d{9}$|^0\d{9}$")


def normalize_phone(phone_number: str) -> str:
    phone_number = phone_number.strip()
    if phone_number.startswith("0"):
        return "+254" + phone_number[1:]
    if phone_number.startswith("254"):
        return "+" + phone_number
    return phone_number


def is_valid_phone(phone_number: str) -> bool:
    return bool(PHONE_RE.match(phone_number))


def send_sms(phone_number, message):
    try:
        if AT_API_KEY:
            resp = sms.send(message, [phone_number])
            logger.info("SMS send response for %s: %s", phone_number, resp)
        else:
            logger.info("[SMS SIMULATED] to %s: %s", phone_number, message)
    except Exception:
        logger.exception("SMS send failed for %s", phone_number)


@app.route("/ussd", methods=["POST"])
def ussd_callback():
    session_id = request.values.get("sessionId", "")
    raw_phone = request.values.get("phoneNumber", "")
    text = request.values.get("text", "")

    if not raw_phone:
        logger.error("USSD request missing phoneNumber, session=%s", session_id)
        return "END Hitilafu. Jaribu tena baadaye.", 200, {"Content-Type": "text/plain"}

    phone_number = normalize_phone(raw_phone)
    if not is_valid_phone(phone_number):
        logger.warning("Invalid phone number format: %s", raw_phone)
        return "END Nambari ya simu si sahihi.", 200, {"Content-Type": "text/plain"}

    steps = text.split("*") if text else [""]
    response = ""

    try:
        # MAIN MENU
        if text == "":
            response = (
                "CON Karibu Jiunge - Vikundi vya Michezo\n"
                "1. Tafuta Vikundi (Find Clubs)\n"
                "2. Matukio (Events)\n"
                "3. Vikundi Vyangu (My Clubs)\n"
            )

        # --- FIND CLUBS FLOW: 1 -> category -> club -> subscribe ---
        elif steps[0] == "1":
            categories = get_categories()
            if len(steps) == 1:
                if not categories:
                    response = "END Hakuna vikundi kwa sasa. Jaribu tena baadaye."
                else:
                    menu = "\n".join(f"{i+1}. {cat}" for i, cat in enumerate(categories))
                    response = f"CON Chagua Aina ya Mchezo:\n{menu}\n"
            elif len(steps) == 2:
                try:
                    cat_index = int(steps[1]) - 1
                    category = categories[cat_index]
                except (ValueError, IndexError):
                    response = "END Chaguo batili. Jaribu tena."
                else:
                    clubs = get_clubs_by_category(category)
                    if not clubs:
                        response = "END Hakuna vikundi katika kundi hili."
                    else:
                        menu = "\n".join(f"{i+1}. {c['name']} ({c['area']})" for i, c in enumerate(clubs))
                        response = f"CON Vikundi vya {category}:\n{menu}\n"
            elif len(steps) == 3:
                try:
                    cat_index = int(steps[1]) - 1
                    category = categories[cat_index]
                    clubs = get_clubs_by_category(category)
                    club_index = int(steps[2]) - 1
                    club = clubs[club_index]
                except (ValueError, IndexError):
                    response = "END Chaguo batili. Jaribu tena."
                else:
                    response = (
                        f"CON {club['name']}\n"
                        f"Eneo: {club['area']}\n"
                        f"Siku: {club['meeting_day']} saa {club['meeting_time']}\n"
                        f"{club['description'][:60]}\n"
                        f"1. Jiunge (Subscribe)\n"
                        f"2. Rudi nyuma\n"
                    )
            elif len(steps) == 4:
                try:
                    cat_index = int(steps[1]) - 1
                    category = categories[cat_index]
                    clubs = get_clubs_by_category(category)
                    club_index = int(steps[2]) - 1
                    club = clubs[club_index]
                    confirm = steps[3]
                except (ValueError, IndexError):
                    response = "END Chaguo batili. Jaribu tena."
                else:
                    if confirm == "1":
                        sub_id = subscribe(phone_number, club["club_id"])
                        if sub_id:
                            send_sms(
                                phone_number,
                                f"Jiunge: Umejiunga na {club['name']}! "
                                f"Mkutano: {club['meeting_day']} saa {club['meeting_time']}, {club['area']}. "
                                f"Karibu!"
                            )
                            response = f"END Umejiunga na {club['name']}! Tutakutumia SMS ukumbusho."
                        else:
                            response = f"END Ulishajiunga na {club['name']} awali."
                    else:
                        response = "END Imeghairiwa."
            else:
                response = "END Chaguo batili. Anza upya."

        # --- EVENTS FLOW: 2 -> event -> rsvp ---
        elif steps[0] == "2":
            events = all_events()
            if len(steps) == 1:
                if not events:
                    response = "END Hakuna matukio kwa sasa."
                else:
                    menu = "\n".join(f"{i+1}. {e['name']} ({e['date']})" for i, e in enumerate(events))
                    response = f"CON Matukio Yajayo:\n{menu}\n"
            elif len(steps) == 2:
                try:
                    event_index = int(steps[1]) - 1
                    event = events[event_index]
                except (ValueError, IndexError):
                    response = "END Chaguo batili. Jaribu tena."
                else:
                    response = (
                        f"CON {event['name']}\n"
                        f"Tarehe: {event['date']}\n"
                        f"Mahali: {event['venue']}\n"
                        f"Mratibu: {event['organizer']}\n"
                        f"1. Jisajili (RSVP)\n"
                        f"2. Rudi nyuma\n"
                    )
            elif len(steps) == 3:
                try:
                    event_index = int(steps[1]) - 1
                    event = events[event_index]
                    confirm = steps[2]
                except (ValueError, IndexError):
                    response = "END Chaguo batili. Jaribu tena."
                else:
                    if confirm == "1":
                        rsvp_id = rsvp(phone_number, event["event_id"])
                        if rsvp_id:
                            send_sms(
                                phone_number,
                                f"Jiunge: Umesajiliwa kwa {event['name']} - {event['date']} "
                                f"mahali {event['venue']}. Tutakukumbusha karibu na tarehe!"
                            )
                            response = f"END Umesajiliwa kwa {event['name']}! Tutakutumia SMS ukumbusho."
                        else:
                            response = f"END Ulishasajiliwa kwa {event['name']} awali."
                    else:
                        response = "END Imeghairiwa."
            else:
                response = "END Chaguo batili. Anza upya."

        # --- MY CLUBS ---
        elif steps[0] == "3":
            subs = get_subscriptions(phone_number)
            if not subs:
                response = "END Bado hujajiunga na kikundi chochote. Piga tena kuchagua kikundi."
            else:
                lines = "\n".join(f"- {s['name']} ({s['meeting_day']})" for s in subs[:5])
                response = f"END Vikundi Vyako:\n{lines}"

        else:
            response = "END Chaguo batili. Anza upya."

    except Exception:
        logger.exception("Unhandled error in USSD flow, session=%s", session_id)
        response = "END Kuna hitilafu ya mfumo. Tafadhali jaribu tena baadaye."

    return response, 200, {"Content-Type": "text/plain"}


@app.route("/", methods=["GET"])
def health_check():
    return {
        "status": "ok",
        "service": "Jiunge Sports Community USSD",
        "total_clubs": len(all_clubs()),
        "total_events": len(all_events()),
        "total_subscriptions": len(all_subscriptions()),
        "total_rsvps": len(all_rsvps()),
    }


@app.route("/admin", methods=["GET"])
def admin_ui():
    """Live dashboard - clubs, events, subscriptions, RSVPs. Refreshes every 5s for demo."""
    clubs = all_clubs()
    events = all_events()
    subs = all_subscriptions()
    rsvps = all_rsvps()

    club_rows = "".join(
        f"<tr><td>{c['name']}</td><td>{c['category']}</td><td>{c['area']}</td>"
        f"<td>{c['meeting_day']} {c['meeting_time']}</td></tr>"
        for c in clubs
    )
    sub_rows = "".join(
        f"<tr><td>{s['phone_number']}</td><td>{s['club_name']}</td><td>{s['subscribed_at'][:19]}</td></tr>"
        for s in subs
    )
    event_rows = "".join(
        f"<tr><td>{e['name']}</td><td>{e['date']}</td><td>{e['venue']}</td></tr>"
        for e in events
    )
    rsvp_rows = "".join(
        f"<tr><td>{r['phone_number']}</td><td>{r['event_name']}</td><td>{r['rsvped_at'][:19]}</td></tr>"
        for r in rsvps
    )

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Jiunge - Live Dashboard</title>
        <meta http-equiv="refresh" content="5">
        <style>
            body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif; background: #F4F7F5; margin: 0; padding: 24px; color: #1C1C1C; }}
            h1 {{ color: #0B6E4F; margin-bottom: 2px; }}
            .tagline {{ color: #2E86AB; font-style: italic; margin-top: 0; margin-bottom: 20px; }}
            .stats {{ display: flex; gap: 16px; margin-bottom: 24px; }}
            .stat-card {{ background: white; border-radius: 10px; padding: 16px 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); flex: 1; }}
            .stat-card .num {{ font-size: 28px; font-weight: 700; color: #0B6E4F; }}
            .stat-card .label {{ font-size: 13px; color: #666; }}
            table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 10px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.08); margin-bottom: 24px;}}
            th {{ background: #0B6E4F; color: white; text-align: left; padding: 10px 12px; font-size: 13px; }}
            td {{ padding: 10px 12px; border-bottom: 1px solid #eee; font-size: 13px; }}
            h2 {{ color: #0B6E4F; margin-top: 32px; }}
        </style>
    </head>
    <body>
        <h1>Jiunge &mdash; Live Dashboard</h1>
        <p class="tagline">Community Sports Clubs &amp; Events &middot; refreshes every 5s</p>

        <div class="stats">
            <div class="stat-card"><div class="num">{len(clubs)}</div><div class="label">Clubs Listed</div></div>
            <div class="stat-card"><div class="num">{len(events)}</div><div class="label">Featured Events</div></div>
            <div class="stat-card"><div class="num">{len(subs)}</div><div class="label">Subscriptions</div></div>
            <div class="stat-card"><div class="num">{len(rsvps)}</div><div class="label">Event RSVPs</div></div>
        </div>

        <h2>Clubs</h2>
        <table><tr><th>Name</th><th>Category</th><th>Area</th><th>Meets</th></tr>{club_rows}</table>

        <h2>Live Subscriptions</h2>
        <table><tr><th>Phone</th><th>Club</th><th>Subscribed At</th></tr>{sub_rows if sub_rows else '<tr><td colspan="3" style="text-align:center;color:#999;">No subscriptions yet</td></tr>'}</table>

        <h2>Events</h2>
        <table><tr><th>Name</th><th>Date</th><th>Venue</th></tr>{event_rows}</table>

        <h2>Live RSVPs</h2>
        <table><tr><th>Phone</th><th>Event</th><th>RSVPed At</th></tr>{rsvp_rows if rsvp_rows else '<tr><td colspan="3" style="text-align:center;color:#999;">No RSVPs yet</td></tr>'}</table>
    </body>
    </html>
    """
    return html


if __name__ == "__main__":
    app.run(debug=True, port=5001)
