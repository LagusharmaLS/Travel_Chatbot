import random

# Base components for replies
greetings = ["Hello!", "Hi there!", "Hey!", "Greetings!"]
intros = ["I can help with", "Let me assist you with", "Here’s some info on", "Check out"]
trip_types = ["beach", "mountain", "city", "forest", "desert"]
places = ["a scenic spot", "an amazing destination", "a hidden gem", "a popular place"]
tips = ["pack light", "bring sunscreen", "wear comfy shoes", "stay hydrated"]
hotels = ["a cozy hotel", "a luxury resort", "a budget hostel", "a boutique inn"]
costs = ["around $50/day", "about $100 total", "roughly $30/night", "varies by season"]
actions = ["explore", "visit", "relax at", "enjoy"]

# Generate 100,000 lines
with open("replies.txt", "w") as f:
    for _ in range(100000):
        reply = (
            f"{random.choice(greetings)} "
            f"{random.choice(intros)} "
            f"{random.choice(trip_types)} trips. "
            f"Try {random.choice(places)} with {random.choice(hotels)}, "
            f"{random.choice(tips)}, and expect {random.choice(costs)}. "
            f"You can {random.choice(actions)} it!"
        )
        f.write(reply + "\n")

print("Generated replies.txt with 100,000 lines.")