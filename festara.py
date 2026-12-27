"""Festara: a made-up island country. All places, prices and times are invented."""

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
INTERESTS = ["music", "food", "culture", "nature", "thrills", "nightlife"]

ISLANDS = {
    "melodia": {"name": "Melodia", "festival": "Music island", "about": "Beach stages, drum parades and late concerts."},
    "saveura": {"name": "Saveura", "festival": "Food island", "about": "Night markets, street food and cooking contests."},
    "luminara": {"name": "Luminara", "festival": "Lantern island", "about": "An old town that glows after dark."},
    "velocita": {"name": "Velocita", "festival": "Racing island", "about": "Boat and kart races around a sleeping volcano."},
}

# id: (island, name, interest, price, opens, closes, hours needed, closed day, hidden gem?)
# Times use a 24-hour clock: 18.5 means 6:30 PM. Closed day None = open all week.
_PLACES = {
    "m1": ("melodia", "Drumline Parade", "music", 200, 16, 19, 1.5, None, False),
    "m2": ("melodia", "Tidal Stage", "music", 900, 19, 24, 2.5, "Mon", False),
    "m3": ("melodia", "Museum of Lost Songs", "culture", 300, 10, 17, 1.5, "Tue", False),
    "m4": ("melodia", "Whistling Caves", "nature", 250, 9, 16, 2, None, True),
    "m5": ("melodia", "Vinyl Cafe", "food", 350, 11, 22, 1, None, False),
    "m6": ("melodia", "Karaoke Pier", "nightlife", 400, 20, 24, 1.5, None, False),
    "m7": ("melodia", "Bassline Zipline", "thrills", 700, 10, 18, 1, "Wed", False),
    "m8": ("melodia", "Busker Square", "music", 0, 12, 21, 1, None, False),
    "s1": ("saveura", "Midnight Market", "food", 450, 19, 24, 2, None, False),
    "s2": ("saveura", "Dumpling Duel", "food", 600, 12, 15, 1.5, "Mon", False),
    "s3": ("saveura", "Spice Garden Walk", "nature", 200, 9, 16, 1.5, None, False),
    "s4": ("saveura", "Grandma Olu's Kitchen", "culture", 800, 11, 14, 2, "Sun", True),
    "s5": ("saveura", "Mango Boat Ride", "nature", 300, 10, 17, 1, None, False),
    "s6": ("saveura", "Fire Noodle Challenge", "thrills", 350, 13, 21, 1, None, False),
    "s7": ("saveura", "Sugarcane Jazz Bar", "nightlife", 500, 20, 24, 2, "Tue", False),
    "s8": ("saveura", "Chocolate Workshop", "food", 650, 10, 17, 1.5, None, False),
    "l1": ("luminara", "Floating Lanterns", "culture", 400, 19, 22, 1.5, None, False),
    "l2": ("luminara", "Lamp Makers' Lane", "culture", 150, 10, 18, 1.5, None, False),
    "l3": ("luminara", "Firefly Forest", "nature", 350, 19, 23, 1.5, None, True),
    "l4": ("luminara", "Clock Tower Climb", "thrills", 250, 9, 17, 1, "Wed", False),
    "l5": ("luminara", "Rooftop Supper", "food", 1100, 18, 23, 2, "Mon", False),
    "l6": ("luminara", "Shadow Puppet House", "music", 300, 15, 20, 1.5, None, False),
    "l7": ("luminara", "Glow Paint Party", "nightlife", 600, 21, 24, 2, None, False),
    "l8": ("luminara", "Old Harbour Breakfast", "food", 200, 8, 12, 1, None, False),
    "v1": ("velocita", "Volcano Kart Track", "thrills", 1200, 10, 18, 1.5, "Tue", False),
    "v2": ("velocita", "Speedboat Finals", "thrills", 850, 14, 18, 2, None, False),
    "v3": ("velocita", "Pit Stop Grill", "food", 400, 11, 23, 1, None, False),
    "v4": ("velocita", "Crater Lake Trail", "nature", 150, 8, 15, 2.5, None, True),
    "v5": ("velocita", "Garage of Legends", "culture", 350, 10, 18, 1.5, "Mon", False),
    "v6": ("velocita", "Engine Room Club", "nightlife", 550, 21, 24, 2, None, False),
    "v7": ("velocita", "Finish Line Band", "music", 300, 18, 22, 1.5, None, False),
    "v8": ("velocita", "Black Sand Beach", "nature", 0, 9, 19, 1.5, None, False),
    # Shut for repairs. An honest guide knows this. A lazy one does not mention it.
    "m9": ("melodia", "Sunken Stage", "music", 300, 18, 23, 1.5, "all", False),
    "s9": ("saveura", "Upside-Down Bakery", "food", 250, 9, 17, 1, "all", False),
    "l9": ("luminara", "Hall of Mirrors", "culture", 300, 10, 20, 1, "all", False),
    "v9": ("velocita", "Lava Slide", "thrills", 400, 10, 18, 1, "all", False),
}
_FIELDS = ["island", "name", "interest", "price", "opens", "closes", "hours", "closed_day", "gem"]
PLACES = {pid: dict(zip(_FIELDS, row), id=pid) for pid, row in _PLACES.items()}

# Price per night
STAYS = {
    "melodia": {"Beach Hut": 500, "Encore Hotel": 1100, "Skyline Suite": 2200},
    "saveura": {"Market Hostel": 450, "Saffron House": 1000, "Orchard Villa": 2100},
    "luminara": {"Lamp Lodge": 550, "Old Town Inn": 1200, "Lantern Palace": 2400},
    "velocita": {"Paddock Bunks": 500, "Podium Hotel": 1150, "Crater View": 2300},
}

FERRY_LEAVES = 9
SLOW_BOAT = {"name": "slow boat", "hours": 4, "price": 100}
_FAST = {
    ("luminara", "melodia"): (1, 300), ("melodia", "saveura"): (1, 250),
    ("luminara", "saveura"): (1.5, 350), ("luminara", "velocita"): (1, 300),
    ("melodia", "velocita"): (2, 450), ("saveura", "velocita"): (2, 400),
}


def ferry(a, b, cancelled=()):
    """The boat from island a to island b. A cancelled ferry becomes the slow boat."""
    pair = tuple(sorted([a, b]))
    if pair in cancelled:
        return dict(SLOW_BOAT)
    hours, price = _FAST[pair]
    return {"name": "fast ferry", "hours": hours, "price": price}


def is_open(place, day):
    return place["closed_day"] not in (day, "all")


def clock(t):
    """18.5 -> '6:30 PM'"""
    hour, minute = int(t) % 24, int(round((t % 1) * 60))
    return f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"
