from flask import Flask, request, jsonify, session
from flask_session import Session
import json
import random
import re
from datetime import datetime
import os
from werkzeug.utils import secure_filename
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import numpy as np

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('tokenizers/punkt_tab')
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('punkt')
    nltk.download('punkt_tab')
    nltk.download('stopwords')

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SESSION_TYPE'] = 'filesystem'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
Session(app)

# Fix: Corrected typo from 'UP Andalucía_FOLDER' to 'UPLOAD_FOLDER'
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

users = {}
chat_histories = {}

# Expanded travel data with more entries and questions
travel_data = {
    "categories": {
        "place": [
            "sri lanka", "sigiriya", "kandy", "yala", "galle", "ella", "anuradhapura", "dambulla",
            "nuwara eliya", "horton plains", "kandy lake", "mirissa", "polonnaruwa", "colombo",
            "bentota", "trincomalee", "hikkaduwa", "unawatuna", "adams peak", "udawalawe",
            "ratnapura", "kataragama", "matara", "negombo", "jaffna"
        ],
        "tip": [
            "sri lanka", "sigiriya", "kandy", "yala", "galle", "ella", "anuradhapura", "dambulla",
            "nuwara eliya", "horton plains", "kandy lake", "travel tips", "tips", "bentota",
            "trincomalee", "hikkaduwa", "unawatuna", "adams peak", "udawalawe", "ratnapura",
            "kataragama", "matara", "negombo", "jaffna"
        ],
        "hotel": [
            "ritz-carlton", "four seasons", "shangri-la", "st. regis", "raffles", "mandarin oriental",
            "belmond", "grand hyatt", "banyan tree", "intercontinental", "rosewood",
            "sigiriya village hotel", "earl’s regency hotel", "grand hotel nuwara eliya",
            "mirissa hills hotel", "amangalla resort galle", "cinnamon wild yala",
            "cinnamon grand colombo", "hotel sudu araliya", "jetwing lighthouse",
            "anilana nilaveli", "heritage hotel hikkaduwa", "thaproban pavilion unawatuna",
            "galway heights nuwara eliya", "jaffna heritage hotel"
        ],
        "cost": [
            "sri lanka", "sigiriya", "kandy", "nuwara eliya", "mirissa", "galle", "yala", "colombo",
            "polonnaruwa", "cost", "price", "budget", "bentota", "trincomalee", "hikkaduwa",
            "unawatuna", "adams peak", "udawalawe", "ratnapura", "kataragama", "matara",
            "negombo", "jaffna"
        ],
        "travel": ["sri lanka", "travel"],
        "quiz": ["quiz", "question", "sri lanka quiz", "travel quiz"]
    },
    "common_replies": {
        "hello": "Hello! Ready to explore the wonders of Sri Lanka? What's your dream destination?",
        "hi": "Hi there! Thinking of a trip to Sri Lanka? Where would you like to start?",
        "good morning": "Good morning! How about starting your day with some Sri Lankan travel inspiration? Any place in mind?",
        "hey": "Hey! Need help planning a Sri Lankan adventure? What's on your travel list?",
        "greetings": "Greetings! Let’s dive into Sri Lanka’s beauty together. Which spot are you curious about?",
        "welcome": "Welcome! Sri Lanka’s treasures await you. Where are you planning to go?",
        "good evening": "Good evening! Time to dream about Sri Lanka’s stunning landscapes? What's your next stop?",
        "howdy": "Howdy! What’s your next stop in Sri Lanka? Got a favorite place yet?",
        "thanks": "Thanks for your patience. Let’s make your Sri Lankan trip amazing! What's next on your plan?"
    },
    "reply_templates": {
        "place": [
            "Ever thought about Sri Lanka? A gem of history, culture, and natural splendor! Where would you like to explore first?",
            "Ready to climb Sigiriya Rock Fortress? This ancient marvel dazzles with frescoes and jaw-dropping views from its summit! <a href='https://whc.unesco.org/en/list/202/' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/6/6e/Sigiriya_Rock%2C_Sri_Lanka.jpg/800px-Sigiriya_Rock%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Sigiriya,+Sri+Lanka' target='_blank'>Map</a> Have you visited any ancient fortresses?",
            "Have you seen the Temple of the Sacred Tooth Relic in Kandy? It’s a sacred gem where Buddha’s tooth relic shines amid stunning architecture. <a href='https://www.lonelyplanet.com/sri-lanka/kandy/attractions/temple-of-the-sacred-tooth-relic/a/poi-sig/406135/356805' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/8/8e/Sri_Dalada_Maligawa_%28Temple_of_the_Sacred_Tooth_Relic%29%2C_Kandy%2C_Sri_Lanka.jpg/800px-Sri_Dalada_Maligawa_%28Temple_of_the_Sacred_Tooth_Relic%29%2C_Kandy%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Temple+of+the+Sacred+Tooth+Relic,+Kandy,+Sri+Lanka' target='_blank'>Map</a> Are you interested in Buddhist heritage?",
            "Fancy a safari in Yala National Park? Spot leopards, elephants, and more in this wildlife haven—nature at its wildest! <a href='http://www.srilankatourism.org/yala-national-park' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/4/4d/Leopard_in_Yala_National_Park.jpg/800px-Leopard_in_Yala_National_Park.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Yala+National+Park,+Sri+Lanka' target='_blank'>Map</a> Have you been on a wildlife safari before?",
            "Ever explored Galle Fort? Wander through colonial streets and soak in ocean vistas at this historic coastal treasure. <a href='https://whc.unesco.org/en/list/451/' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/8/8b/Galle_Fort%2C_Sri_Lanka.jpg/800px-Galle_Fort%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Galle+Fort,+Galle,+Sri+Lanka' target='_blank'>Map</a> Do you enjoy colonial history?",
            "How does Ella sound? This hill country gem offers epic train rides and hikes with views that’ll take your breath away! <a href='https://www.lonelyplanet.com/sri-lanka/ella' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/6/6f/Ella_Rock%2C_Sri_Lanka.jpg/800px-Ella_Rock%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Ella,+Sri+Lanka' target='_blank'>Map</a> Are you a fan of scenic hikes?",
            "Curious about Anuradhapura? Step back in time at this ancient capital, where stupas and ruins whisper tales of Sri Lanka’s past. <a href='https://www.lonelyplanet.com/sri-lanka/anuradhapura' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/5/5e/Ruwanwelisaya%2C_Anuradhapura%2C_Sri_Lanka.jpg/800px-Ruwanwelisaya%2C_Anuradhapura%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Anuradhapura,+Sri+Lanka' target='_blank'>Map</a> Do you love exploring ancient cities?",
            "How about Dambulla Cave Temple? Discover five caves filled with vibrant Buddhist art—it’s a hidden masterpiece! <a href='http://www.srilankatourism.org/dambulla-cave-temple' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/0/0e/Dambulla_Cave_Temple%2C_Sri_Lanka.jpg/800px-Dambulla_Cave_Temple%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Dambulla+Cave+Temple,+Sri+Lanka' target='_blank'>Map</a> Have you visited cave temples?",
            "Dreaming of Nuwara Eliya? Escape to this cool hill retreat with tea plantations and colonial charm galore! <a href='https://www.lonelyplanet.com/sri-lanka/nuwara-eliya' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/0/0f/Nuwara_Eliya_Tea_Plantation%2C_Sri_Lanka.jpg/800px-Nuwara_Eliya_Tea_Plantation%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Nuwara+Eliya,+Sri+Lanka' target='_blank'>Map</a> Are you a tea enthusiast?",
            "Ready for Horton Plains National Park? Hike through misty forests to World’s End for a view that’s pure magic! <a href='http://www.srilankatourism.org/horton-plains-national-park' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/7/7c/World%27s_End%2C_Horton_Plains%2C_Sri_Lanka.jpg/800px-World%27s_End%2C_Horton_Plains%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Horton+Plains+National+Park,+Sri+Lanka' target='_blank'>Map</a> Do you enjoy trekking?",
            "Fancy a stroll by Kandy Lake? This serene spot in Kandy is perfect for a peaceful walk with stunning views! <a href='https://www.lonelyplanet.com/sri-lanka/kandy/attractions/kandy-lake/a/poi-sig/406137/356805' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/9/9b/Kandy_Lake%2C_Sri_Lanka.jpg/800px-Kandy_Lake%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Kandy+Lake,+Kandy,+Sri+Lanka' target='_blank'>Map</a> Do you like lakeside strolls?",
            "Mirissa is calling! Famous for its white sand beaches and whale watching, it’s a coastal paradise. <a href='https://www.lonelyplanet.com/sri-lanka/mirissa' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/9/9e/Mirissa_Beach%2C_Sri_Lanka.jpg/800px-Mirissa_Beach%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Mirissa,+Sri+Lanka' target='_blank'>Map</a> Have you tried whale watching?",
            "Polonnaruwa awaits! Explore ancient royal ruins and archaeological wonders in this historic city. <a href='https://whc.unesco.org/en/list/201/' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/2/2e/Gal_Vihara%2C_Polonnaruwa%2C_Sri_Lanka.jpg/800px-Gal_Vihara%2C_Polonnaruwa%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Polonnaruwa,+Sri+Lanka' target='_blank'>Map</a> Are you into archaeology?",
            "Colombo, the bustling capital, blends history and modernity with forts, temples, and vibrant markets! <a href='https://www.lonelyplanet.com/sri-lanka/colombo' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/7/7b/Colombo_Skyline%2C_Sri_Lanka.jpg/800px-Colombo_Skyline%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Colombo,+Sri+Lanka' target='_blank'>Map</a> Do you prefer city adventures?",
            "Bentota is a beach lover’s dream with golden sands and water sports galore! <a href='https://www.lonelyplanet.com/sri-lanka/bentota' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Bentota_Beach%2C_Sri_Lanka.jpg/800px-Bentota_Beach%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Bentota,+Sri+Lanka' target='_blank'>Map</a> Are you into water sports?",
            "Trincomalee offers pristine beaches and historic temples like Koneswaram. Perfect for a coastal getaway! <a href='https://www.lonelyplanet.com/sri-lanka/trincomalee' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/2/2a/Trincomalee_Beach%2C_Sri_Lanka.jpg/800px-Trincomalee_Beach%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Trincomalee,+Sri+Lanka' target='_blank'>Map</a> Do you enjoy temple visits?",
            "Hikkaduwa is a surfer’s paradise with vibrant coral reefs and lively nightlife! <a href='https://www.lonelyplanet.com/sri-lanka/hikkaduwa' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/5/5c/Hikkaduwa_Beach%2C_Sri_Lanka.jpg/800px-Hikkaduwa_Beach%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Hikkaduwa,+Sri+Lanka' target='_blank'>Map</a> Have you tried surfing?",
            "Unawatuna’s crescent beach is perfect for swimming and relaxing under palm trees. <a href='https://www.lonelyplanet.com/sri-lanka/unawatuna' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/8/8d/Unawatuna_Beach%2C_Sri_Lanka.jpg/800px-Unawatuna_Beach%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Unawatuna,+Sri+Lanka' target='_blank'>Map</a> Do you love beach relaxation?",
            "Climb Adams Peak for a spiritual sunrise hike revered by multiple faiths. <a href='https://www.lonelyplanet.com/sri-lanka/adams-peak' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/1/1e/Adams_Peak%2C_Sri_Lanka.jpg/800px-Adams_Peak%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Adams+Peak,+Sri+Lanka' target='_blank'>Map</a> Are you up for a spiritual trek?",
            "Udawalawe National Park is famous for its elephant herds and birdlife. A must for wildlife lovers! <a href='https://www.lonelyplanet.com/sri-lanka/udawalawe-national-park' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/9/9a/Udawalawe_Elephants%2C_Sri_Lanka.jpg/800px-Udawalawe_Elephants%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Udawalawe+National+Park,+Sri+Lanka' target='_blank'>Map</a> Do you love spotting elephants?",
            "Ratnapura, the city of gems, offers gem mining tours and stunning waterfalls. <a href='https://www.lonelyplanet.com/sri-lanka/ratnapura' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/4/4e/Ratnapura_Gem_Mine%2C_Sri_Lanka.jpg/800px-Ratnapura_Gem_Mine%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Ratnapura,+Sri+Lanka' target='_blank'>Map</a> Are you interested in gemstones?",
            "Kataragama is a sacred pilgrimage site for Buddhists, Hindus, and Muslims alike. <a href='https://www.lonelyplanet.com/sri-lanka/kataragama' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/7/7f/Kataragama_Temple%2C_Sri_Lanka.jpg/800px-Kataragama_Temple%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Kataragama,+Sri+Lanka' target='_blank'>Map</a> Do you enjoy visiting religious sites?",
            "Matara’s beaches and historic fort make it a charming southern stop. <a href='https://www.lonelyplanet.com/sri-lanka/matara' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/3/3b/Matara_Fort%2C_Sri_Lanka.jpg/800px-Matara_Fort%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Matara,+Sri+Lanka' target='_blank'>Map</a> Do you like coastal towns?",
            "Negombo’s fish markets and Dutch canals offer a unique coastal vibe. <a href='https://www.lonelyplanet.com/sri-lanka/negombo' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/6/6d/Negombo_Canal%2C_Sri_Lanka.jpg/800px-Negombo_Canal%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Negombo,+Sri+Lanka' target='_blank'>Map</a> Have you explored Dutch heritage?",
            "Jaffna’s vibrant Tamil culture and historic forts are a northern gem. <a href='https://www.lonelyplanet.com/sri-lanka/jaffna' target='_blank'>More Info</a> | <a href='https://upload.wikimedia.org/wikipedia/commons/thumb/9/9c/Jaffna_Fort%2C_Sri_Lanka.jpg/800px-Jaffna_Fort%2C_Sri_Lanka.jpg' target='_blank'>Image</a> | <a href='https://maps.google.com/?q=Jaffna,+Sri+Lanka' target='_blank'>Map</a> Are you curious about Tamil culture?"
        ],
        "tip": [
            "Heading to Sri Lanka? Grab your ETA online first—it’s quick and saves headaches at the border! Have you applied for a visa yet?",
            "At sacred spots like the Temple of the Sacred Tooth, cover up—shoulders and knees are a sign of respect. Are you familiar with temple etiquette?",
            "Explore Sri Lanka by bus or train—cheap, scenic, and oh-so-easy to hop around! Have you tried local transport?",
            "Pack insect repellent and a water bottle for Sri Lanka’s rural gems—stay comfy and hydrated! What’s in your travel kit?",
            "Swap cash to Sri Lankan Rupees (LKR) at the airport—small bills are gold in local markets! Do you prefer cash or card?",
            "Stay savvy in Sri Lanka—keep an eye on local news and steer clear of crowded protests. How do you stay informed while traveling?",
            "For Sigiriya, start early—beat the heat and crowds for the best climb! When do you prefer to explore?",
            "In Kandy, visit the Temple during a ceremony—drums and chants make it unforgettable. Do you enjoy cultural events?",
            "At Yala, book a dawn safari—wildlife’s most active when the sun rises! Have you planned a safari?",
            "Wander Galle Fort at sunset—the ocean views are pure magic. What time of day do you love sightseeing?",
            "Hike Ella Rock in the morning—cooler temps and stunning sunrise vibes! Are you a morning hiker?",
            "In Anuradhapura, rent a bike—cruising ancient ruins is the way to go. Have you biked through ruins?",
            "Visit Dambulla Caves early—fewer tourists, more peace to soak in the art. When do you visit temples?",
            "In Nuwara Eliya, sip fresh tea at a plantation—it’s the real deal! Are you a tea lover?",
            "For Horton Plains, wear sturdy shoes—World’s End is worth the trek! What’s your hiking gear?",
            "Stroll Kandy Lake in the evening—cool breezes and golden light are perfect. Do you enjoy evening walks?",
            "Best Time to Visit: The west and south coasts shine from December to March; the cultural triangle (Sigiriya, Polonnaruwa) from May to September. When are you planning your trip?",
            "Travel Insurance: Get coverage for health, accidents, and lost baggage before your trip. Do you have insurance sorted?",
            "Currency: Use Sri Lankan Rupees (LKR). Carry cash for rural areas. How do you manage money abroad?",
            "Language: Sinhala and Tamil are official, but English works in tourist spots. Are you learning local phrases?",
            "Dress Modestly: Cover shoulders and knees at religious sites. What’s your travel wardrobe?",
            "Local Transport: Tuk-tuks or buses are great for short trips—agree on prices first! Have you ridden a tuk-tuk?",
            "Safety Tips: Watch your belongings in crowded areas. How do you stay safe while traveling?",
            "Water: Stick to bottled water—tap water isn’t always safe. Do you carry a reusable bottle?",
            "Respect Local Culture: Greet with a smile and a gentle handshake. How do you connect with locals?",
            "Avoid Plastic: Sri Lanka bans single-use plastics, so bring reusable bottles and bags. Are you eco-conscious?",
            "In Bentota, try river safaris on the Bentota River for a unique adventure. Have you explored rivers?",
            "Trincomalee’s beaches are best from April to September—avoid the monsoon! When are you visiting?",
            "Hikkaduwa’s coral reefs are perfect for snorkeling—bring your own gear. Do you enjoy snorkeling?",
            "Unawatuna is great for yoga retreats—check out local studios. Are you into yoga?",
            "Climbing Adams Peak? Start at midnight for the sunrise. Ready for a night hike?",
            "In Udawalawe, book an evening safari to see elephants at dusk. Have you seen elephants in the wild?",
            "Visit Ratnapura’s gem markets early to snag the best deals. Interested in gem shopping?",
            "In Kataragama, attend evening rituals for a spiritual experience. Do you enjoy religious ceremonies?",
            "Matara’s beaches are less crowded—perfect for a quiet escape. Do you prefer secluded beaches?",
            "Negombo’s fish market is liveliest at dawn—bring your camera! Are you a morning explorer?",
            "In Jaffna, try local Tamil cuisine like dosai for an authentic taste. Have you tried Tamil food?"
        ],
        "hotel": [
            "Stay at the Ritz-Carlton in Colombo—a luxurious retreat with stunning city views. Have you stayed in luxury hotels?",
            "Book the Four Seasons in Sri Lanka for exceptional luxury and service. What’s your hotel style?",
            "Stay at Shangri-La Colombo—a serene escape with oceanfront charm. Do you love ocean views?",
            "Book the St. Regis for elegance and comfort in the heart of Sri Lanka. Planning a city stay?",
            "Stay at Raffles for a blend of heritage and luxury in Colombo. Do you like heritage hotels?",
            "Book the Mandarin Oriental for elite luxury near Sri Lanka’s coast. What’s your dream hotel?",
            "Stay at Belmond in Galle—a historic retreat with modern flair. Are you into historic stays?",
            "Book the Grand Hyatt in Colombo for a sophisticated stay. Do you prefer urban hotels?",
            "Stay at Banyan Tree for eco-friendly luxury in Sri Lanka’s nature. Are you eco-conscious?",
            "Book the Intercontinental in Colombo for international elegance. What’s your go-to hotel brand?",
            "Stay at Rosewood for a refined retreat in Sri Lanka’s capital. Do you like boutique hotels?",
            "Sigiriya Village Hotel offers a cozy stay near the Rock Fortress for Rs. 10,000/night. Visiting Sigiriya?",
            "Earl’s Regency Hotel in Kandy provides luxury near the Temple of the Tooth for Rs. 12,000/night. Heading to Kandy?",
            "Grand Hotel Nuwara Eliya is a colonial gem amidst tea plantations for Rs. 14,000/night. Love colonial charm?",
            "Mirissa Hills Hotel offers beachside charm for Rs. 8,000/night. Planning a Mirissa trip?",
            "Amangalla Resort Galle blends history and luxury for Rs. 20,000/night. Exploring Galle Fort?",
            "Cinnamon Wild Yala is perfect for safari lovers at Rs. 18,000/night. Booking a Yala safari?",
            "Cinnamon Grand Colombo offers urban sophistication for Rs. 15,000/night. Visiting Colombo?",
            "Hotel Sudu Araliya in Polonnaruwa is a budget-friendly stay near ruins for Rs. 9,000/night. Exploring Polonnaruwa?",
            "Jetwing Lighthouse in Galle offers coastal luxury for Rs. 16,000/night. Love seaside hotels?",
            "Anilana Nilaveli in Trincomalee provides beachfront serenity for Rs. 11,000/night. Heading to Trincomalee?",
            "Heritage Hotel in Hikkaduwa is great for surfers at Rs. 7,000/night. Hitting the waves in Hikkaduwa?",
            "Thaproban Pavilion in Unawatuna offers beachfront bliss for Rs. 9,000/night. Planning an Unawatuna getaway?",
            "Galway Heights in Nuwara Eliya provides cozy comfort for Rs. 10,000/night. Visiting tea country?",
            "Jaffna Heritage Hotel offers cultural immersion for Rs. 8,000/night. Exploring Jaffna’s culture?"
        ],
        "cost": [
            "For Sri Lanka, budget around Rs. 6,000/day. Breakdown: Accommodation (Rs. 2,500), Food (Rs. 1,500), Transport (Rs. 1,000), Sightseeing (Rs. 1,000). What’s your travel budget?",
            "Sigiriya: Hotel (Sigiriya Village Hotel, Rs. 10,000/night), Food (Local Cuisine, Rs. 500-1000/meal), Travel (Tuk Tuk, Rs. 500-2000), Highlights: UNESCO site, Rock Fortress. <a href='https://maps.google.com/?q=Sigiriya,+Sri+Lanka' target='_blank'>Map</a> Planning a Sigiriya visit?",
            "Kandy: Hotel (Earl’s Regency, Rs. 12,000/night), Food (Traditional Dishes, Rs. 800-1500/meal), Travel (Train, Rs. 300-1000), Highlights: Temple of the Tooth, Kandy Lake. <a href='https://maps.google.com/?q=Kandy,+Sri+Lanka' target='_blank'>Map</a> Is Kandy on your list?",
            "Nuwara Eliya: Hotel (Grand Hotel, Rs. 14,000/night), Food (British-inspired, Rs. 600-1200/meal), Travel (Train, Rs. 350-1200), Highlights: Tea Plantations, Gregory Lake. <a href='https://maps.google.com/?q=Nuwara+Eliya,+Sri+Lanka' target='_blank'>Map</a> Love tea plantations?",
            "Mirissa: Hotel (Mirissa Hills, Rs. 8,000/night), Food (Seafood, Rs. 1000-1800/meal), Travel (Taxi, Rs. 1000-2500), Highlights: Whale Watching, Beaches. <a href='https://maps.google.com/?q=Mirissa,+Sri+Lanka' target='_blank'>Map</a> Are you a beach lover?",
            "Galle: Hotel (Amangalla Resort, Rs. 20,000/night), Food (Fusion Cuisine, Rs. 1500-2500/meal), Travel (Bus, Rs. 500-1200), Highlights: Galle Fort, Dutch Architecture. <a href='https://maps.google.com/?q=Galle,+Sri+Lanka' target='_blank'>Map</a> Interested in colonial history?",
            "Yala: Hotel (Cinnamon Wild, Rs. 18,000/night), Food (Local Dishes, Rs. 800-1500/meal), Travel (Safari Jeep, Rs. 2000-5000), Highlights: Leopards, Elephants. <a href='https://maps.google.com/?q=Yala+National+Park,+Sri+Lanka' target='_blank'>Map</a> Planning a safari?",
            "Colombo: Hotel (Cinnamon Grand, Rs. 15,000/night), Food (International, Rs. 1000-2500/meal), Travel (Taxi, Rs. 500-1500), Highlights: Fort, Temples. <a href='https://maps.google.com/?q=Colombo,+Sri+Lanka' target='_blank'>Map</a> Enjoy city vibes?",
            "Polonnaruwa: Hotel (Sudu Araliya, Rs. 9,000/night), Food (Rice and Curry, Rs. 500-1200/meal), Travel (Tuk Tuk, Rs. 500-1500), Highlights: Ancient City, Gal Vihara. <a href='https://maps.google.com/?q=Polonnaruwa,+Sri+Lanka' target='_blank'>Map</a> Into ancient ruins?",
            "Bentota: Hotel (Jetwing Lighthouse, Rs. 16,000/night), Food (Seafood, Rs. 800-1500/meal), Travel (Taxi, Rs. 1000-2000), Highlights: Beaches, River Safaris. <a href='https://maps.google.com/?q=Bentota,+Sri+Lanka' target='_blank'>Map</a> Love water adventures?",
            "Trincomalee: Hotel (Anilana Nilaveli, Rs. 11,000/night), Food (Local Cuisine, Rs. 700-1200/meal), Travel (Tuk Tuk, Rs. 500-1500), Highlights: Koneswaram Temple, Beaches. <a href='https://maps.google.com/?q=Trincomalee,+Sri+Lanka' target='_blank'>Map</a> Visiting Trincomalee?",
            "Hikkaduwa: Hotel (Heritage Hotel, Rs. 7,000/night), Food (Seafood, Rs. 800-1500/meal), Travel (Bus, Rs. 300-1000), Highlights: Coral Reefs, Surfing. <a href='https://maps.google.com/?q=Hikkaduwa,+Sri+Lanka' target='_blank'>Map</a> Are you a surfer?",
            "Unawatuna: Hotel (Thaproban Pavilion, Rs. 9,000/night), Food (Fusion Cuisine, Rs. 700-1500/meal), Travel (Tuk Tuk, Rs. 500-1000), Highlights: Beaches, Yoga Retreats. <a href='https://maps.google.com/?q=Unawatuna,+Sri+Lanka' target='_blank'>Map</a> Into yoga retreats?",
            "Adams Peak: Hotel (Slightly Chilled Guesthouse, Rs. 5,000/night), Food (Local Dishes, Rs. 500-1000/meal), Travel (Bus, Rs. 300-800), Highlights: Sunrise Hike, Sacred Site. <a href='https://maps.google.com/?q=Adams+Peak,+Sri+Lanka' target='_blank'>Map</a> Up for a spiritual hike?",
            "Udawalawe: Hotel (Kalametiya Eco Resort, Rs. 10,000/night), Food (Rice and Curry, Rs. 600-1200/meal), Travel (Safari Jeep, Rs. 2000-4000), Highlights: Elephants, Birdlife. <a href='https://maps.google.com/?q=Udawalawe+National+Park,+Sri+Lanka' target='_blank'>Map</a> Love wildlife?",
            "Ratnapura: Hotel (Ratnaloka Tour Inns, Rs. 7,000/night), Food (Local Cuisine, Rs. 500-1000/meal), Travel (Tuk Tuk, Rs. 400-1200), Highlights: Gem Mines, Waterfalls. <a href='https://maps.google.com/?q=Ratnapura,+Sri+Lanka' target='_blank'>Map</a> Interested in gem mining?",
            "Kataragama: Hotel (Mandara Rosen, Rs. 8,000/night), Food (Traditional Dishes, Rs. 600-1200/meal), Travel (Bus, Rs. 300-1000), Highlights: Pilgrimage Sites, Festivals. < a href='https://maps.google.com/?q=Kataragama,+Sri+Lanka' target='_blank'>Map</a> Visiting sacred sites?",
            "Matara: Hotel (Polhena Beach Resort, Rs. 6,000/night), Food (Seafood, Rs. 700-1400/meal), Travel (Tuk Tuk, Rs. 400-1000), Highlights: Beaches, Matara Fort. <a href='https://maps.google.com/?q=Matara,+Sri+Lanka' target='_blank'>Map</a> Love quiet beaches?",
            "Negombo: Hotel (Jetwing Blue, Rs. 12,000/night), Food (Seafood, Rs. 800-1500/meal), Travel (Taxi, Rs. 500-1500), Highlights: Fish Market, Dutch Canals. <a href='https://maps.google.com/?q=Negombo,+Sri+Lanka' target='_blank'>Map</a> Exploring Dutch history?",
            "Jaffna: Hotel (Jaffna Heritage Hotel, Rs. 8,000/night), Food (Tamil Cuisine, Rs. 600-1200/meal), Travel (Tuk Tuk, Rs. 400-1000), Highlights: Jaffna Fort, Nallur Temple. <a href='https://maps.google.com/?q=Jaffna,+Sri+Lanka' target='_blank'>Map</a> Curious about Tamil culture?"
        ],
        "travel": [
            "Plan a cultural adventure to Sri Lanka with ancient ruins, tea plantations, and beaches! Where do you want to start?",
            "Sri Lanka offers safaris, beaches, and cultural gems. What kind of trip are you planning?"
        ],
        "quiz": [
            "1. What is the capital city of Sri Lanka? **Answer:** Sri Jayawardenepura Kotte.",
            "2. Which Sri Lankan city is famous for its ancient rock fortress, Sigiriya? **Answer:** Sigiriya.",
            "3. What is the name of the world-famous beach in the South of Sri Lanka, known for surfing? **Answer:** Mirissa.",
            "4. In which district is the famous Kandy Temple of the Tooth located? **Answer:** Kandy District.",
            "5. Which river is the longest in Sri Lanka? **Answer:** Mahaweli River.",
            "6. What UNESCO World Heritage site is known for its giant Buddha statue, the “Dambulla Cave Temple”? **Answer:** Dambulla.",
            "7. What is Sri Lanka’s national flower? **Answer:** Water Lily (Nymphaea nouchali).",
            "8. Which national park in Sri Lanka is famous for its wild elephants? **Answer:** Udawalawe National Park.",
            "9. What is the highest mountain in Sri Lanka? **Answer:** Pidurutalagala (Mount Pedro).",
            "10. Which Sri Lankan city is known as the “City of Light”? **Answer:** Anuradhapura.",
            "11. What is Sri Lanka’s main export crop? **Answer:** Tea.",
            "12. Which region of Sri Lanka is renowned for its tea plantations? **Answer:** Nuwara Eliya.",
            "13. In which part of Sri Lanka would you find the famous Yala National Park? **Answer:** Southern Province.",
            "14. What is the name of the white sand beach in Mirissa? **Answer:** Mirissa Beach.",
            "15. Which ancient city of Sri Lanka is home to the royal ruins and archaeological sites, including Polonnaruwa? **Answer:** Polonnaruwa.",
            "16. Name the famous garden in Colombo that is known for its wide variety of plants. **Answer:** Royal Botanical Gardens, Peradeniya (near Colombo).",
            "17. Which Sri Lankan island is popular for snorkeling and diving? **Answer:** Pigeon Island.",
            "18. What is the name of the railway journey that takes you from Kandy to Ella in Sri Lanka? **Answer:** Kandy-Ella Train.",
            "19. Which beach is known for being the place where the annual whale watching festival is held? **Answer:** Mirissa.",
            "20. What is the official name of Sri Lanka? **Answer:** Democratic Socialist Republic of Sri Lanka.",
            "21. Which Sri Lankan city is known for its spice gardens and Ayurveda treatments? **Answer:** Matale.",
            "22. In which Sri Lankan province is the famous Galle Fort located? **Answer:** Southern Province.",
            "23. What is the name of the sacred tree that is considered the oldest living tree in the world? **Answer:** Sri Maha Bodhi.",
            "24. Name the Sri Lankan city where you can visit the famous botanical gardens. **Answer:** Peradeniya (near Kandy).",
            "25. Which is the most popular festival in Sri Lanka, held annually in Kandy? **Answer:** Esala Perahera.",
            "26. What is the name of the Sri Lankan temple that houses one of the Buddha’s teeth? **Answer:** Temple of the Sacred Tooth Relic.",
            "27. Name the Sri Lankan wildlife sanctuary that houses several rare bird species. **Answer:** Sinharaja Forest Reserve.",
            "28. Which city is known for its religious significance to Buddhists and Hindus in Sri Lanka? **Answer:** Kataragama.",
            "29. Which Sri Lankan province is famous for its cinnamon production? **Answer:** Southern Province.",
            "30. What is the largest beach town on the south coast of Sri Lanka? **Answer:** Galle.",
            "31. Which ancient rock fortification is a UNESCO World Heritage Site and was the capital of Sri Lanka for centuries? **Answer:** Sigiriya.",
            "32. What is the name of the tea-producing region located in the central highlands of Sri Lanka? **Answer:** Nuwara Eliya.",
            "33. Which Sri Lankan city is known for its Dutch colonial architecture and fortifications? **Answer:** Galle.",
            "34. What is the primary language spoken by the majority of people in Sri Lanka? **Answer:** Sinhala.",
            "35. Name a famous Sri Lankan lake near the city of Kandy. **Answer:** Kandy Lake.",
            "36. In which Sri Lankan city is the famous Pettah market located? **Answer:** Colombo.",
            "37. Name the Sri Lankan festival held in January, featuring cultural events and parades. **Answer:** Duruthu Perahera.",
            "38. What is the name of the large national park located near Colombo, home to a variety of wildlife? **Answer:** Wilpattu National Park.",
            "39. Which beach is popular for its clear waters and coral reefs, ideal for scuba diving? **Answer:** Hikkaduwa.",
            "40. What is the name of the popular rock pool located in Sri Lanka, near the city of Colombo? **Answer:** Mount Lavinia Rock Pool.",
            "41. Which national park is known for its stunning leopard population in Sri Lanka? **Answer:** Yala National Park.",
            "42. Which Sri Lankan temple has historical importance due to its association with the Mahavamsa? **Answer:** Ruwanwelisaya.",
            "43. What is the name of the Buddhist stupa located in Anuradhapura? **Answer:** Ruwanwelisaya.",
            "44. Which island off the coast of Sri Lanka is known for its turtle conservation project? **Answer:** Kosgoda.",
            "45. Which famous Sri Lankan monument was built by King Parakramabahu the Great? **Answer:** Parakrama Samudra.",
            "46. What is the name of the small, charming town in the central highlands of Sri Lanka known for its cooler climate? **Answer:** Nuwara Eliya.",
            "47. Which Sri Lankan city is known for being the gateway to the island’s famous hill stations? **Answer:** Hatton.",
            "48. In which Sri Lankan region can you find the famous Sigiriya Lion Rock? **Answer:** Central Province.",
            "49. What is the name of the large, deep lake in Nuwara Eliya, popular with tourists? **Answer:** Gregory Lake.",
            "50. What is the capital city of Sri Lanka’s Western Province? **Answer:** Colombo.",
            "51. Which Sri Lankan festival celebrates the harvest with traditional dances? **Answer:** Aluth Avurudda.",
            "52. What is the name of the famous lighthouse in Galle? **Answer:** Galle Lighthouse.",
            "53. Which Sri Lankan beach is known for its turtle hatcheries? **Answer:** Bentota.",
            "54. What is the name of the ancient irrigation system in Anuradhapura? **Answer:** Tissa Wewa.",
            "55. Which Sri Lankan city is famous for its Ayurvedic spas? **Answer:** Beruwala.",
            "56. What is the name of the northernmost peninsula in Sri Lanka? **Answer:** Jaffna Peninsula.",
            "57. Which Sri Lankan city is known as the 'City of Gems'? **Answer:** Ratnapura.",
            "58. What is the name of the sacred mountain in Sri Lanka climbed by pilgrims? **Answer:** Adams Peak.",
            "59. Which southern coastal town is known for its star-shaped fort? **Answer:** Matara.",
            "60. What is the name of the Dutch-built canal system in Negombo? **Answer:** Hamilton Canal."
        ]
    },
    "replies": [
        "Let’s plan an amazing Sri Lankan trip! Where are you headed?",
        "Sri Lanka is the best way to unwind! What’s your vacation vibe?",
        "Where in Sri Lanka are you dreaming of going? Got a favorite spot?",
        "I’ve got some great Sri Lankan travel ideas for you! What’s next?",
        "Exploring Sri Lanka is my specialty! Which place is on your mind?"
    ]
}

# Parse quiz questions into a structured format
quiz_questions = []
for quiz_item in travel_data["reply_templates"]["quiz"]:
    question_match = re.match(r"(\d+\.\s*.*?)\s*\*\*Answer:\*\*\s*(.*)", quiz_item)
    if question_match:
        question, answer = question_match.groups()
        quiz_questions.append({"question": question.strip(), "answer": answer.strip()})

# Expanded training data for ML model with new entries
training_data = [
    # Greetings
    ("hello", "greeting"), ("hi there", "greeting"), ("good morning", "greeting"), ("hey", "greeting"),
    ("greetings", "greeting"), ("welcome", "greeting"), ("good evening", "greeting"), ("howdy", "greeting"),
    # Places
    ("tell me about sigiriya", "place"), ("what's in kandy", "place"), ("yala national park", "place"),
    ("galle fort", "place"), ("things to do in ella", "place"), ("anuradhapura ruins", "place"),
    ("dambulla cave temple", "place"), ("nuwara eliya tea", "place"), ("horton plains hike", "place"),
    ("kandy lake walk", "place"), ("mirissa beach", "place"), ("polonnaruwa ruins", "place"),
    ("colombo city", "place"), ("bentota beach", "place"), ("trincomalee temples", "place"),
    ("hikkaduwa surfing", "place"), ("unawatuna beach", "place"), ("adams peak hike", "place"),
    ("udawalawe elephants", "place"), ("ratnapura gems", "place"), ("kataragama pilgrimage", "place"),
    ("matara fort", "place"), ("negombo canals", "place"), ("jaffna culture", "place"),
    # Tips
    ("travel tips for sri lanka", "tip"), ("sigiriya climbing tips", "tip"), ("kandy temple visit", "tip"),
    ("yala safari tips", "tip"), ("galle fort walking", "tip"), ("ella hiking tips", "tip"),
    ("anuradhapura biking", "tip"), ("dambulla cave visit", "tip"), ("nuwara eliya tea tasting", "tip"),
    ("horton plains trekking", "tip"), ("kandy lake evening", "tip"), ("best time to visit sri lanka", "tip"),
    ("bentota river safari", "tip"), ("trincomalee monsoon", "tip"), ("hikkaduwa snorkeling", "tip"),
    ("unawatuna yoga", "tip"), ("adams peak night hike", "tip"), ("udawalawe evening safari", "tip"),
    ("ratnapura gem markets", "tip"), ("kataragama rituals", "tip"), ("matara beaches", "tip"),
    ("negombo fish market", "tip"), ("jaffna tamil cuisine", "tip"),
    # Hotels
    ("hotels in colombo", "hotel"), ("sigiriya village hotel", "hotel"), ("earl’s regency kandy", "hotel"),
    ("grand hotel nuwara eliya", "hotel"), ("mirissa hills hotel", "hotel"), ("amangalla resort galle", "hotel"),
    ("cinnamon wild yala", "hotel"), ("hotel sudu araliya", "hotel"), ("jetwing lighthouse galle", "hotel"),
    ("anilana nilaveli trincomalee", "hotel"), ("heritage hotel hikkaduwa", "hotel"),
    ("thaproban pavilion unawatuna", "hotel"), ("galway heights nuwara eliya", "hotel"),
    ("jaffna heritage hotel", "hotel"),
    # Costs
    ("cost of trip to sri lanka", "cost"), ("sigiriya trip budget", "cost"), ("kandy travel cost", "cost"),
    ("nuwara eliya expenses", "cost"), ("mirissa trip cost", "cost"), ("galle travel budget", "cost"),
    ("yala safari cost", "cost"), ("colombo trip expenses", "cost"), ("polonnaruwa travel cost", "cost"),
    ("bentota travel budget", "cost"), ("trincomalee expenses", "cost"), ("hikkaduwa trip cost", "cost"),
    ("unawatuna budget", "cost"), ("adams peak expenses", "cost"), ("udawalawe safari cost", "cost"),
    ("ratnapura trip cost", "cost"), ("kataragama travel budget", "cost"), ("matara expenses", "cost"),
    ("negombo trip cost", "cost"), ("jaffna travel budget", "cost"),
    # Travel
    ("plan a trip to sri lanka", "travel"), ("sri lanka travel itinerary", "travel"),
    # Quiz
    ("start a quiz", "quiz"), ("sri lanka quiz", "quiz"), ("travel quiz questions", "quiz")
]

# Split training data
X_train, y_train = zip(*training_data)

# Create ML pipeline
stop_words = set(stopwords.words('english'))
def preprocess_text(text):
    tokens = word_tokenize(text.lower())
    tokens = [t for t in tokens if t.isalnum() and t not in stop_words]
    return ' '.join(tokens)

# Preprocess training data
X_train_processed = [preprocess_text(text) for text in X_train]

# Train ML model
pipeline = Pipeline([
    ('tfidf', TfidfVectorizer(max_features=500)),
    ('clf', LogisticRegression(multi_class='multinomial', solver='lbfgs'))
])
pipeline.fit(X_train_processed, y_train)

def predict_intent(message):
    processed_message = preprocess_text(message)
    probabilities = pipeline.predict_proba([processed_message])[0]
    predicted_intent = pipeline.classes_[np.argmax(probabilities)]
    confidence = max(probabilities)
    return predicted_intent, confidence

def match_keywords(text, keywords):
    text = text.lower()
    return any(re.search(r'\b' + re.escape(keyword.lower()) + r'\b', text) for keyword in keywords)

def get_response(message):
    message_lower = message.lower().strip()

    # ML-based intent prediction
    predicted_intent, confidence = predict_intent(message)
    CONFIDENCE_THRESHOLD = 0.7

    # Check for exact matches in common_replies (non-sequential)
    for greeting, reply in travel_data['common_replies'].items():
        if message_lower in greeting or greeting in message_lower:
            return [reply]

    # Check for exact matches across all reply_templates (non-sequential)
    for category, replies in travel_data['reply_templates'].items():
        for reply in replies:
            if category == 'quiz':
                question_text = re.sub(r'\s*\*\*Answer:\*\*\s*.*$', '', reply).strip()
                if message_lower in question_text.lower() or question_text.lower() in message_lower:
                    answer_match = re.search(r'\*\*Answer:\*\*\s*(.*)', reply)
                    if answer_match:
                        return [answer_match.group(1).strip()]
            else:
                reply_text = re.sub(r'<a.*?>.*?</a>', '', reply).strip()
                if message_lower in reply_text.lower() or reply_text.lower() in message_lower:
                    return [reply]

    # Sequential quiz mode
    if 'quiz' in session:
        quiz_state = session['quiz']
        if message_lower in ['start quiz', 'next']:
            if quiz_state['current_question'] >= len(quiz_questions):
                session.pop('quiz')
                return ["Quiz completed! Your final score is {}/{}. Want to start again? Type 'start quiz'.".format(quiz_state['score'], len(quiz_questions))]
            question = quiz_questions[quiz_state['current_question']]['question']
            quiz_state['current_question'] += 1
            session['quiz'] = quiz_state
            return [f"Question {quiz_state['current_question']}: {question}"]
        else:
            prev_question_idx = quiz_state['current_question'] - 1
            if prev_question_idx < 0:
                return ["Please start the quiz by typing 'start quiz'."]
            correct_answer = quiz_questions[prev_question_idx]['answer'].lower()
            if message_lower.strip() == correct_answer:
                quiz_state['score'] += 1
                response = f"Correct! Score: {quiz_state['score']}/{quiz_state['current_question']}. Type 'next' for the next question."
            else:
                response = f"Wrong! The answer was '{correct_answer}'. Score: {quiz_state['score']}/{quiz_state['current_question']}. Type 'next' for the next question."
            session['quiz'] = quiz_state
            return [response]
    elif message_lower == 'start quiz':
        session['quiz'] = {'current_question': 0, 'score': 0}
        question = quiz_questions[0]['question']
        session['quiz']['current_question'] = 1
        return [f"Question 1: {question}"]

    # Use ML prediction if confidence is high
    if confidence >= CONFIDENCE_THRESHOLD:
        if predicted_intent == 'greeting':
            return [random.choice(list(travel_data['common_replies'].values()))]
        elif predicted_intent in travel_data['reply_templates']:
            return [random.choice(travel_data['reply_templates'][predicted_intent])]

    # Fallback to keyword-based matching
    responses = []
    for category, keywords in travel_data['categories'].items():
        if match_keywords(message_lower, keywords):
            category_replies = travel_data['reply_templates'].get(category, [])
            if category_replies:
                responses.append(random.choice(category_replies))
    if not responses:
        responses = [random.choice(travel_data['replies'])]
    return responses

@app.route('/')
def index():
    return app.send_static_file('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    if 'file' in request.files:
        file = request.files['file']
        message = request.form.get('message', '').strip()
        if file and file.filename:
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            file_url = f"/static/uploads/{filename}"
            response_message = f"Received your file: <a href='{file_url}' target='_blank'>{filename}</a>"
            if message:
                response_message += f"<br>Processing your message: {message}"
                responses = get_response(message)
                responses.insert(0, response_message)
                return jsonify({'messages': responses})
            return jsonify({'messages': [response_message]})
        else:
            return jsonify({'messages': ['No valid file uploaded!']}), 400
    else:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({'messages': ['Please enter a message!']}), 400
        message = data.get('message', '').strip()
        if not message:
            return jsonify({'messages': ['Please enter a message!']}), 400
        responses = get_response(message)
        return jsonify({'messages': responses})

@app.route('/auth', methods=['POST'])
def auth():
    data = request.get_json()
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    auth_type = data.get('type')
    if not all([username, email, password, auth_type]):
        return jsonify({'error': 'Missing fields'}), 400
    if auth_type == 'signup':
        if email in users:
            return jsonify({'error': 'Email already registered'}), 400
        users[email] = {'username': username, 'password': password}
        session['user'] = email
        return jsonify({'message': 'Signup successful'}), 200
    elif auth_type == 'login':
        if email not in users or users[email]['password'] != password:
            return jsonify({'error': 'Invalid credentials'}), 401
        session['user'] = email
        return jsonify({'message': 'Login successful'}), 200
    else:
        return jsonify({'error': 'Invalid auth type'}), 400

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    email = session['user']
    if request.method == 'GET':
        user_data = users.get(email, {})
        return jsonify({
            'name': user_data.get('username', 'Guest'),
            'email': email,
            'picture': user_data.get('picture', '')
        })
    elif request.method == 'POST':
        data = request.get_json()
        users[email].update({
            'username': data.get('name', users[email]['username']),
            'picture': data.get('picture', '')
        })
        return jsonify({'message': 'Profile updated'}), 200

@app.route('/logout', methods=['POST'])
def logout():
    if 'user' in session:
        session.pop('user')
        if 'quiz' in session:
            session.pop('quiz')
    return jsonify({'message': 'Logged out'}), 200

@app.route('/chat-history', methods=['GET', 'POST', 'DELETE'])
def chat_history():
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    email = session['user']
    if email not in chat_histories:
        chat_histories[email] = []
    if request.method == 'GET':
        return jsonify(chat_histories[email])
    elif request.method == 'POST':
        data = request.get_json()
        if not isinstance(data, list):
            return jsonify({'error': 'Invalid data format, expected a list'}), 400
        chat_histories[email] = data
        return jsonify({'message': 'Chat history synced'}), 200
    elif request.method == 'DELETE':
        data = request.get_json()
        chat_id = data.get('id')
        if not chat_id:
            return jsonify({'error': 'Chat ID required'}), 400
        chat_histories[email] = [chat for chat in chat_histories[email] if chat['id'] != chat_id]
        return jsonify({'message': 'Chat deleted'}), 200

if __name__ == '__main__':
    app.run(debug=True, port=5001)