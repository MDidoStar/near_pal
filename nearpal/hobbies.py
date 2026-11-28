"""The built-in hobby list. Missing ones are added to the database on startup.

Hobbies in ADULT_ONLY are only shown to people aged 18+ (never to kids or teens).
"""

HOBBIES = [
    # original list
    "Arts & Crafts", "Basketball", "Board Games", "Chess", "Coding", "Cycling", "Dancing", "Drawing",
    "Football", "Gymnastics", "Lego & Building", "Martial Arts", "Music", "Photography", "Reading",
    "Robotics", "Science Experiments", "Swimming", "Tennis", "Video Games",
    # A
    "Astrology", "Acroyoga", "Acting", "Animation", "Auto Maintenance", "Ant-Keeping", "Axe Throwing",
    "Art Collecting", "Archery", "Astronomy", "Antiquing", "Airsoft", "Adult Sport Leagues", "ATVing",
    # B
    "Bouldering", "Badminton", "Backpacking", "Barbecuing", "Bass Guitar", "Banjo", "Boxing",
    "Bodybuilding", "Bonsai", "Bocce Ball", "Baking", "BASE Jumping", "Blogging", "Bowling",
    "Bread Making", "Breakdancing", "Billiards", "Bingo", "Bushcraft", "Beach-combing", "Beekeeping",
    "Birdwatching", "Beat Making", "Beatboxing",
    # C
    "Calligraphy", "Candle Making", "Canoeing", "Canyoneering", "Cardistry", "Caving", "Cheese Making",
    "Coloring", "Collage", "Collecting", "Computer Programming", "Composting", "Cookouts", "Cosplay",
    "Couponing", "Crafting", "Crocheting", "Cross-Stitch", "Cross-Word Puzzles", "Camping",
    # D
    "Darts", "Disc Golf", "Diorama Making", "DJing", "Dog Training", "Dominoes", "Drone Flying", "Drums",
    # E
    "Equestrianism", "Embroidery", "Engraving", "Exercise",
    # F
    "Fantasy Sports", "Falconry", "Fat Tire Biking", "Fish Keeping", "Fishing", "Fly Tying",
    "Flying Model Planes", "Furniture Building", "Foraging", "Film-Making", "Fencing",
    # G
    "Gaming", "Genealogy", "Geocaching", "Gardening", "Glass Blowing", "Graphic Design", "Graffiti",
    "Golf", "Guitar",
    # H
    "Hula Hooping", "Hacking", "Hang Gliding", "Harmonica", "Handball", "Hammocking", "Homebrewing",
    "Heliskiing", "Hobby Horsing", "Hydroponics", "Hiking", "Hunting", "Horseshoes", "Hockey",
    # I
    "Ice Skating", "Inventing", "Ice Fishing",
    # J
    "Jigsaw Puzzles", "Journaling", "Juggling", "Jaw Harp", "Jewelry Making", "Jet Skiing",
    "Jump Roping", "Jujitsu", "Judo",
    # K
    "Karaoke", "Karate", "Knife Making", "Knitting", "Knot Tying", "Kombucha Brewing", "Kayaking",
    "Kubb", "Kickboxing", "Kite Flying", "Kite Surfing",
    # L
    "Lapidary", "Lacrosse", "Landboarding", "Languages", "Leather Crafting", "Learn an Instrument",
    "Live Streaming", "Listen to Music", "Listen to Podcasts", "Lego Building", "Lock Picking",
    "LARPing", "Long Boarding",
]

# Shown only to people aged 18+ (dangerous, alcohol, weapons, or adults-only by name)
ADULT_ONLY = {
    "Axe Throwing", "Airsoft", "Adult Sport Leagues", "ATVing", "BASE Jumping", "Heliskiing",
    "Homebrewing", "Kombucha Brewing", "Hunting", "Knife Making", "Lock Picking", "Hacking",
}
