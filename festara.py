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

# Made-up reviews by made-up travellers: (name, stars, words)
REVIEWS = {
    "m1": [("Tomas", 5, "I could feel the drums in my teeth. Loved it."), ("Ines", 4, "Stand near the corner for the best view.")],
    "m2": [("Ravi", 5, "The waves kept time with the band."), ("Greta", 4, "Pricey, but what a night.")],
    "m3": [("Oona", 4, "You can hum a tune and they find it."), ("Felix", 3, "Small, but charming.")],
    "m4": [("Noor", 5, "The wind really does whistle."), ("Sam", 5, "Quiet, strange and beautiful.")],
    "m5": [("Bea", 4, "Good coffee, better records."), ("Ivo", 4, "They let me choose the next song.")],
    "m6": [("Dina", 5, "I sang badly and everyone cheered."), ("Kofi", 3, "Fun, but the queue is long.")],
    "m7": [("Lars", 5, "I screamed in tune."), ("Priya", 4, "One minute of pure joy.")],
    "m8": [("Alma", 4, "Free music and a warm crowd."), ("Theo", 4, "Bring coins for the hat.")],
    "s1": [("Mina", 5, "I ate at nine stalls. No regrets."), ("Jonas", 5, "Go hungry.")],
    "s2": [("Hana", 5, "I lost the duel but won the dumplings."), ("Marco", 4, "Loud, messy and delicious.")],
    "s3": [("Elsie", 4, "My clothes smelled of cinnamon all day."), ("Omar", 4, "A calm walk before lunch.")],
    "s4": [("Yara", 5, "She gave me seconds without asking."), ("Ben", 5, "Best meal of the whole trip.")],
    "s5": [("Lucia", 4, "Slow boat, sweet mangoes."), ("Arun", 3, "Nice, but take a hat.")],
    "s6": [("Dev", 3, "I cried. I would do it again."), ("Kim", 4, "Milk is free. You will need it.")],
    "s7": [("Nadia", 5, "Smooth jazz and cold cane juice."), ("Paul", 4, "Sit near the saxophone.")],
    "s8": [("Zoe", 5, "I made a chocolate turtle!"), ("Ali", 4, "You leave with a full box.")],
    "l1": [("Mei", 5, "Everyone went silent when the lanterns rose."), ("Hugo", 5, "Worth the whole trip.")],
    "l2": [("Tara", 4, "I watched my lamp being made."), ("Nils", 4, "Lovely light, friendly makers.")],
    "l3": [("Amara", 5, "Like walking through stars."), ("Leon", 5, "Turn off your phone and look up.")],
    "l4": [("Rosa", 4, "Many steps, great view."), ("Eli", 3, "The bell is very loud up there.")],
    "l5": [("Clara", 5, "Dinner above a glowing town."), ("Imran", 4, "Costs a lot, tastes like it.")],
    "l6": [("Pia", 4, "Two hands told a whole story."), ("Otto", 4, "Sit in the middle row.")],
    "l7": [("Jae", 4, "My shoes still glow."), ("Fern", 3, "Wear old clothes. Really.")],
    "l8": [("Malik", 4, "Eggs, boats and sunshine."), ("Ida", 5, "The best way to start a day.")],
    "v1": [("Nico", 5, "Racing round a volcano. Enough said."), ("Asha", 4, "Short, fast and worth it.")],
    "v2": [("Bruno", 5, "I got soaked and did not care."), ("Lena", 4, "Bring ear plugs.")],
    "v3": [("Gus", 4, "Fast food that is actually good."), ("Mira", 4, "Get the pepper skewers.")],
    "v4": [("Freya", 5, "The lake is bluer than any photo."), ("Karim", 5, "Start early and take water.")],
    "v5": [("Dario", 4, "Old engines and great stories."), ("Joy", 4, "I sat in a champion's car.")],
    "v6": [("Vik", 4, "The dance floor hums like a motor."), ("Suki", 3, "Loud, even for a club.")],
    "v7": [("Carmen", 5, "The whole crowd sang at the finish line."), ("Abel", 4, "Great end to a race day.")],
    "v8": [("Tess", 5, "Black sand, white waves, zero cost."), ("Ola", 4, "The sand gets hot by noon.")],
}


def rating(id, extra=()):
    """Average stars for a place. extra holds any reviews written in the app."""
    stars = [r[1] for r in [*REVIEWS.get(id, []), *extra]]
    return sum(stars) / len(stars) if stars else 0


# Price per night
STAYS = {
    "melodia": {"Beach Hut": 500, "Encore Hotel": 1100, "Skyline Suite": 2200},
    "saveura": {"Market Hostel": 450, "Saffron House": 1000, "Orchard Villa": 2100},
    "luminara": {"Lamp Lodge": 550, "Old Town Inn": 1200, "Lantern Palace": 2400},
    "velocita": {"Paddock Bunks": 500, "Podium Hotel": 1150, "Crater View": 2300},
}

FERRY_LEAVES = 9

# The busy hours on each island (made up, like everything in Festara)
CROWDED = {"melodia": (17, 20), "saveura": (12, 14), "luminara": (18, 21), "velocita": (10, 12)}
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
