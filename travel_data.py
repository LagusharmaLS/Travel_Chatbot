def get_destination_suggestions(user_input):
    destinations = {
        "beach": "1. Bali - Beautiful beaches and vibrant culture.\n2. Maldives - Crystal-clear waters and luxury resorts.\n3. Hawaii - Stunning coastlines and adventure activities.",
        "mountain": "1. Switzerland - Breathtaking Alps and skiing.\n2. Colorado - Rocky Mountains and hiking trails.\n3. Nepal - Home to the Himalayas and trekking.",
        "city": "1. Paris - Romantic vibes and iconic landmarks.\n2. New York - Bustling streets and skyscrapers.\n3. Tokyo - Futuristic city with rich history."
    }
    for key in destinations:
        if key in user_input:
            return destinations[key]
    return "Try specifying a type like 'beach', 'mountain', or 'city'!"

def get_travel_tips(user_input):
    tips = {
        "beach": "Pack sunscreen, swimsuits, flip-flops, and a beach towel!",
        "mountain": "Bring warm layers, hiking boots, and a water bottle.",
        "city": "Comfortable shoes, a city map, and a portable charger are must-haves."
    }
    for key in tips:
        if key in user_input:
            return tips[key]
    return "Tell me your trip type (e.g., beach, mountain, city) for packing tips!"

def get_itinerary(user_input):
    itineraries = {
        "paris": "Day 1: Visit the Eiffel Tower and enjoy a Seine River cruise.\nDay 2: Explore the Louvre and Notre-Dame.\nDay 3: Stroll through Montmartre and relax at a café.",
        "rome": "Day 1: Tour the Colosseum and Roman Forum.\nDay 2: Visit the Vatican and St. Peter’s Basilica.\nDay 3: Enjoy pasta and gelato in Trastevere.",
        "bali": "Day 1: Relax at Kuta Beach.\nDay 2: Explore Ubud’s rice fields and monkey forest.\nDay 3: Visit Tanah Lot Temple."
    }
    for key in itineraries:
        if key in user_input:
            return itineraries[key]
    return "Tell me a destination and number of days (e.g., '3-day itinerary for Paris')!"