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
    "Gaming", "Genealogy", "Geocaching", "Gardening", "Glass Blowing", "Graphic Design",
    "Golf", "Guitar",
    # H
    "Hula Hooping", "Hang Gliding", "Harmonica", "Handball", "Hammocking", "Homebrewing",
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
    "Live Streaming", "Listen to Music", "Listen to Podcasts", "Lego Building",
    "LARPing", "Long Boarding",
    # M
    "Macrame", "Magic Tricks", "Mahjong", "Makeup Artistry", "Meditation", "Metal Detecting",
    "Metalworking", "Microscopy", "Mixology", "Model Building", "Model Railroading", "Motorcycling",
    "Mountain Biking", "Mountaineering", "Musical Theatre",
    # N
    "Nail Art", "Nature Walks", "Needlepoint", "Netball",
    # O
    "Origami", "Orienteering",
    # P
    "Paddleboarding", "Painting", "Paintball", "Parkour", "Pet Care", "Piano", "Pickleball", "Pilates",
    "Podcasting", "Poetry", "Pottery", "Puppetry", "Puzzles",
    # Q
    "Quilling", "Quilting",
    # R
    "Radio-Controlled Cars", "Rafting", "Rapping", "Rock Climbing", "Rock Collecting", "Roller Skating",
    "Rowing", "Rubik's Cube", "Rugby", "Running",
    # S
    "Sailing", "Scrapbooking", "Scuba Diving", "Sculpting", "Sewing", "Shooting Sports", "Singing",
    "Skateboarding", "Sketching", "Skiing", "Skydiving", "Slacklining", "Snorkeling", "Snowboarding",
    "Soap Making", "Songwriting", "Squash", "Stamp Collecting", "Stand-up Comedy", "Stargazing",
    "Storytelling", "Sudoku", "Surfing",
    # T
    "Table Tennis", "Taekwondo", "Tai Chi", "Tattooing", "Theater", "Thrifting", "Trail Running",
    "Traveling", "Triathlon", "Trivia",
    # U
    "Ukulele", "Unicycling", "Upcycling",
    # V
    "Video Editing", "Violin", "Vlogging", "Volleyball", "Volunteering",
    # W
    "Wakeboarding", "Walking", "Watercolor Painting", "Weightlifting", "Whittling", "Wine Tasting",
    "Woodworking", "Wrestling", "Writing",
    # X, Y, Z
    "Xylophone", "Yoga", "Yo-Yo Tricks", "Zine Making", "Zumba",
]

# Hobbies shown only to people older than 17 (18+): dangerous, alcohol, weapons,
# gambling, or adults-only by name. Everyone 17 and under never sees them.
ADULT_ONLY = {
    # A-L
    "Axe Throwing", "Airsoft", "Adult Sport Leagues", "ATVing", "BASE Jumping", "Heliskiing",
    "Homebrewing", "Kombucha Brewing", "Hunting", "Knife Making",
    # M-Z
    "Mixology", "Motorcycling", "Shooting Sports", "Skydiving", "Tattooing",
    "Wine Tasting",
}

# Hobbies that are wrong for NearPal (illegal, harmful or gambling). They are never offered,
# are deleted from the database on startup, and removed from every profile that has them.
REMOVED = {"Hacking", "Lock Picking", "Graffiti", "Urban Exploring", "Poker"}
