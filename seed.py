"""
Seed data for Jiunge - realistic Nairobi sports clubs and featured events.
Run once: python seed.py
"""

from db import init_db, seed_club, seed_event

init_db()

clubs = [
    ("Nairobi Runners Club", "Running", "Karura Forest", "Saturday", "6:00 AM",
     "Community running group meeting weekly at Karura Forest gate for all levels."),
    ("Ngong Road Walkers", "Walking", "Ngong Road", "Sunday", "7:00 AM",
     "Friendly walking group along Ngong Road, great for beginners and families."),
    ("CBD Cycling Crew", "Cycling", "CBD", "Saturday", "5:30 AM",
     "Early morning cycling group covering CBD to Karen loop, all bike types welcome."),
    ("Karura Yoga Circle", "Yoga", "Karura Forest", "Wednesday", "6:30 PM",
     "Outdoor yoga sessions in Karura Forest, open to all experience levels."),
    ("Westlands Fitness Squad", "Gym", "Westlands", "Monday", "6:00 PM",
     "Group strength training and bootcamp sessions in Westlands."),
]

events = [
    ("Standard Chartered Marathon", "2026-10-25", "Nyayo Stadium, Nairobi",
     "Standard Chartered Bank", "Nairobi's biggest annual marathon - full, half, and fun run categories."),
    ("Mater Heart Run", "2026-05-10", "KICC Grounds, Nairobi",
     "Mater Hospital", "Annual charity run supporting children's heart surgeries in Kenya."),
]

for c in clubs:
    club_id = seed_club(*c)
    print(f"Seeded club: {c[0]} ({club_id})")

for e in events:
    event_id = seed_event(*e)
    print(f"Seeded event: {e[0]} ({event_id})")

print("\nSeeding complete.")
