# Jiunge — Community Sports Clubs & Events via USSD

USSD/SMS platform connecting people in Nairobi to local running, walking, cycling,
yoga, and gym communities — plus featured events like the Standard Chartered
Marathon and Mater Heart Run. No smartphone or data required.

Built for the Africa's Talking Women in Tech Hackathon — Sports, Music &
Entertainment theme, July 2026.

## How it works

**USSD flow** (`*XXX#` once registered on AT sandbox):
1. **Find Clubs** — browse by sport category (Running, Walking, Cycling, Yoga, Gym)
   → view club details (area, meeting day/time, description) → subscribe
2. **Events** — view featured events (Standard Chartered Marathon, Mater Heart Run)
   → RSVP
3. **My Clubs** — see clubs you've already subscribed to

Every subscribe/RSVP action sends a real SMS confirmation via Africa's Talking.

## Local setup

1. Copy `.env.example` to `.env` and add your Africa's Talking sandbox credentials:
   ```
   cp .env.example .env
   ```
2. Create a virtual environment and install dependencies:
   ```
   python3 -m venv venv
   ./venv/bin/pip install -r requirements.txt
   ```
3. Seed the database with clubs and events:
   ```
   ./venv/bin/python seed.py
   ```
4. Run locally:
   ```
   ./venv/bin/python app.py
   ```
   App runs on http://localhost:5001

## Connecting to Africa's Talking sandbox

Same pattern as before:
1. Sign in at https://account.africastalking.com/, switch to **Sandbox**
2. **Settings → API Key** → copy into `.env`
3. Use `ngrok http 5001` (note: port 5001, not 5000, to avoid clashing with any
   other local project) to get a public URL
4. **USSD → Create Channel** → set callback URL to `<ngrok-url>/ussd`
5. Test via **Launch Simulator** in the AT dashboard

## Live dashboard

Visit `/admin` (e.g. `http://localhost:5001/admin` or your public ngrok URL + `/admin`)
to see clubs, events, and live subscriptions/RSVPs as they come in — refreshes
every 5 seconds automatically. Good for a live split-screen demo: USSD simulator
on one side, dashboard on the other.

## Endpoints

- `POST /ussd` — main USSD callback (menu logic)
- `GET /` — health check
- `GET /admin` — live HTML dashboard

## Team split (suggested)

- **Person A**: USSD flow (club discovery, browsing, subscribe/RSVP logic in `app.py`)
- **Person B**: SMS messaging content, seed data (`seed.py`), and dashboard polish
