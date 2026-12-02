
import streamlit as st
import requests
import sqlite3
import pandas as pd
import json
import os
from datetime import datetime
from urllib.parse import quote
import html

# ============================================================
# JAIPUR EXPLORER - SMART TOURISM GUIDE
# Python + Streamlit + SQLite
# ============================================================

st.set_page_config(
    page_title="Jaipur Explorer | Smart Tourism Guide",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# 1. CONFIGURATION AND DESIGN
# ============================================================

PINK = "#D66B91"
DARK_PINK = "#A63D68"
LIGHT_PINK = "#FFF0F5"
PALE_PINK = "#FCE4EC"

st.markdown("""
<style>
/* MAIN APP BACKGROUND */
.stApp,
[data-testid="stAppViewContainer"] {
    background-color: #FFF5F8 !important;
}

/* SIDEBAR */
[data-testid="stSidebar"] {
    background-color: #FCE4EC !important;
}

/* HEADINGS */
h1, h2, h3, h4 {
    color: #A63D68 !important;
}

/* NORMAL TEXT */
p, label, li {
    color: #49343E;
}

/* BUTTONS */
.stButton > button {
    background-color: #D66B91 !important;
    color: white !important;
    border-radius: 12px;
    border: none;
    font-weight: bold;
    padding: 10px 18px;
}

.stButton > button:hover {
    background-color: #A63D68 !important;
    color: white !important;
}

/* GENERATE MY TRIP BUTTON - PASTEL PINK */
div[data-testid="stFormSubmitButton"] button {
    background-color: #F8BBD0 !important;
    color: #8E315B !important;
    border: 1px solid #F4A6C1 !important;
    border-radius: 12px !important;
    font-weight: bold !important;
    padding: 10px 18px !important;
}

/* HOVER EFFECT */
div[data-testid="stFormSubmitButton"] button:hover {
    background-color: #F48FB1 !important;
    color: white !important;
    border: 1px solid #F48FB1 !important;
}

/* METRIC CARDS */
div[data-testid="stMetric"] {
    background-color: #FCE4EC !important;
    border: 1px solid #F2B8CD !important;
    padding: 15px;
    border-radius: 12px;
}

/* INFO AND WARNING BOXES */
div[data-testid="stAlert"],
div[data-testid="stAlert"] > div,
div[data-baseweb="notification"] {
    background-color: #FFE4ED !important;
    background: #FFE4ED !important;
    border: 1px solid #F2B8CD !important;
    border-radius: 12px !important;
    color: #49343E !important;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] strong {
    color: #49343E !important;
}

div[data-testid="stAlert"] svg {
    color: #D66B91 !important;
    fill: #D66B91 !important;
}

/* EXPANDERS */
div[data-testid="stExpander"] {
    background-color: #FFF0F5 !important;
    border: 1px solid #F2B8CD !important;
    border-radius: 10px;
}

/* INPUT FIELDS */
input, textarea {
    border-radius: 8px !important;
}

/* MAP AND LINK BUTTONS */
div[data-testid="stLinkButton"] a {
    background-color: #FFE4ED !important;
    color: #A63D68 !important;
    border: 1px solid #E8A1B5 !important;
    border-radius: 10px !important;
    font-weight: bold !important;
}

div[data-testid="stLinkButton"] a:hover {
    background-color: #F8C9D9 !important;
    color: #8E3158 !important;
    border-color: #D66B91 !important;
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# 2. DATABASE
# ============================================================

DB_NAME = "jaipur_explorer.db"


def initialize_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS saved_trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            traveler_name TEXT,
            budget REAL,
            days INTEGER,
            interests TEXT,
            itinerary TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_trip(name, budget, days, interests, itinerary):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO saved_trips
        (traveler_name, budget, days, interests, itinerary, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        name,
        budget,
        days,
        ", ".join(interests),
        json.dumps(itinerary),
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))

    conn.commit()
    conn.close()


def get_saved_trips():
    conn = sqlite3.connect(DB_NAME)

    df = pd.read_sql_query(
        "SELECT * FROM saved_trips ORDER BY id DESC",
        conn
    )

    conn.close()
    return df


initialize_database()


# ============================================================
# 3. JAIPUR TOURISM DATABASE
# Entry fees are indicative Indian-adult prices.
# Verify current ticket rates before visiting.
# ============================================================

PLACES = [
    {
        "name": "Hawa Mahal",
        "category": "Historical",
        "duration": 1.0,
        "fee": 100,
        "interest": ["History", "Architecture", "Photography"],
        "description": "The Palace of Winds is a five-storey pink sandstone structure built in 1799 by Sawai Pratap Singh.",
        "best_time": "Morning",
        "location": "Hawa Mahal, Jaipur, Rajasthan, India",
        "wikipedia": "Hawa_Mahal",
        "indoor": False
    },
    {
        "name": "Amber Fort",
        "category": "Historical",
        "duration": 2.5,
        "fee": 200,
        "interest": ["History", "Architecture", "Photography"],
        "description": "A magnificent hilltop fort known for Rajput and Mughal architecture, courtyards and mirror work.",
        "best_time": "Morning",
        "location": "Amber Fort, Amer, Jaipur, Rajasthan, India",
        "wikipedia": "Amber_Fort",
        "indoor": False
    },
    {
        "name": "City Palace",
        "category": "Historical",
        "duration": 2.0,
        "fee": None,
        "interest": ["History", "Architecture", "Culture"],
        "description": "A royal palace complex featuring courtyards, museums, traditional costumes and royal artefacts.",
        "best_time": "Morning",
        "location": "City Palace, Jaipur, Rajasthan, India",
        "wikipedia": "City_Palace,_Jaipur",
        "indoor": True
    },
    {
        "name": "Jantar Mantar",
        "category": "Educational",
        "duration": 1.5,
        "fee": 100,
        "interest": ["Science", "History", "Architecture"],
        "description": "An astronomical observatory built by Sawai Jai Singh II and recognized as a UNESCO World Heritage Site.",
        "best_time": "Morning",
        "location": "Jantar Mantar, Jaipur, Rajasthan, India",
        "wikipedia": "Jantar_Mantar,_Jaipur",
        "indoor": False
    },
    {
        "name": "Nahargarh Fort",
        "category": "Historical",
        "duration": 2.0,
        "fee": 100,
        "interest": ["History", "Photography", "Nature"],
        "description": "A historic fort on the Aravalli hills offering panoramic views of Jaipur.",
        "best_time": "Evening",
        "location": "Nahargarh Fort, Jaipur, Rajasthan, India",
        "wikipedia": "Nahargarh_Fort",
        "indoor": False
    },
    {
        "name": "Albert Hall Museum",
        "category": "Museum",
        "duration": 1.5,
        "fee": 100,
        "interest": ["History", "Culture", "Art"],
        "description": "A museum displaying historical objects, artworks, crafts and cultural collections.",
        "best_time": "Afternoon",
        "location": "Albert Hall Museum, Jaipur, Rajasthan, India",
        "wikipedia": "Albert_Hall_Museum",
        "indoor": True
    },
    {
        "name": "Jal Mahal",
        "category": "Nature",
        "duration": 0.75,
        "fee": 0,
        "interest": ["Nature", "Photography"],
        "description": "A picturesque palace situated in the middle of Man Sagar Lake. The usual lakeside viewpoint is free.",
        "best_time": "Sunrise",
        "location": "Jal Mahal, Jaipur, Rajasthan, India",
        "wikipedia": "Jal_Mahal",
        "indoor": False
    },
    {
        "name": "Jaigarh Fort",
        "category": "Historical",
        "duration": 2.0,
        "fee": None,
        "interest": ["History", "Architecture", "Photography"],
        "description": "A hilltop fort famous for its military architecture and the Jaivana cannon.",
        "best_time": "Morning",
        "location": "Jaigarh Fort, Jaipur, Rajasthan, India",
        "wikipedia": "Jaigarh_Fort",
        "indoor": False
    },
    {
        "name": "Birla Mandir",
        "category": "Religious",
        "duration": 1.0,
        "fee": 0,
        "interest": ["Culture", "Architecture"],
        "description": "A beautiful white marble temple dedicated to Lakshmi Narayan.",
        "best_time": "Evening",
        "location": "Birla Mandir, Jaipur, Rajasthan, India",
        "wikipedia": "Birla_Mandir,_Jaipur",
        "indoor": False
    },
    {
        "name": "Galtaji Temple",
        "category": "Religious",
        "duration": 1.5,
        "fee": 0,
        "interest": ["Culture", "Nature", "Photography"],
        "description": "An ancient temple complex set among hills, temples and natural water tanks.",
        "best_time": "Morning",
        "location": "Galtaji Temple, Jaipur, Rajasthan, India",
        "wikipedia": "Galtaji",
        "indoor": False
    }
]


# ============================================================
# 4. COST AND LOCAL INFORMATION DATABASE
# ============================================================

COSTS = {
    "Budget": {
        "hotel": 1200,
        "food": 400,
        "transport": 250
    },
    "Standard": {
        "hotel": 3000,
        "food": 800,
        "transport": 500
    },
    "Premium": {
        "hotel": 7000,
        "food": 1500,
        "transport": 1200
    }
}

FOOD_PLACES = [
    {
        "name": "Lassiwala",
        "food": "Traditional lassi",
        "cost": "₹50–₹100 (indicative)",
        "type": "Local food"
    },
    {
        "name": "Rawat Mishtan Bhandar",
        "food": "Pyaaz Kachori and Rajasthani snacks",
        "cost": "₹50–₹200 (indicative)",
        "type": "Local food"
    },
    {
        "name": "LMB (Laxmi Misthan Bhandar)",
        "food": "Dal Baati Churma and traditional sweets",
        "cost": "₹150–₹500 (indicative)",
        "type": "Restaurant"
    },
    {
        "name": "Local Rajasthani Restaurants",
        "food": "Dal Baati Churma, Gatte ki Sabzi and Thali",
        "cost": "₹150–₹400 (indicative)",
        "type": "Rajasthani cuisine"
    }
]

SHOPPING = [
    {
        "place": "Johari Bazaar",
        "items": "Jewellery, gemstones and traditional accessories"
    },
    {
        "place": "Bapu Bazaar",
        "items": "Mojari footwear, textiles and handicrafts"
    },
    {
        "place": "Tripolia Bazaar",
        "items": "Lac bangles, metalwork and traditional products"
    },
    {
        "place": "Chandpole Bazaar",
        "items": "Handicrafts, marble sculptures and artwork"
    }
]


# ============================================================
# 5. WIKIPEDIA INFORMATION
# ============================================================

@st.cache_data(ttl=86400, show_spinner=False)
def get_wikipedia_info(title):
    url = (
        "https://en.wikipedia.org/api/rest_v1/page/summary/"
        + quote(title)
    )

    try:
        response = requests.get(
            url,
            headers={
                "User-Agent": "JaipurExplorer/1.0 (tourism student project)"
            },
            timeout=8
        )

        if response.status_code == 200:
            data = response.json()

            return {
                "title": data.get("title", title.replace("_", " ")),
                "description": data.get("extract", ""),
                "url": data.get("content_urls", {})
                    .get("desktop", {})
                    .get(
                        "page",
                        f"https://en.wikipedia.org/wiki/{quote(title)}"
                    ),
                "image": data.get("thumbnail", {}).get("source")
            }

    except requests.RequestException:
        pass

    return None


# ============================================================
# 6. WEATHER INFORMATION
# ============================================================

def get_weather(city):
    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()

    if not api_key:
        return None, "Weather API key not configured."

    url = "https://api.openweathermap.org/data/2.5/weather"

    try:
        response = requests.get(
            url,
            params={
                "q": city,
                "appid": api_key,
                "units": "metric"
            },
            timeout=10
        )

        if response.status_code == 200:
            return response.json(), None

        return None, "Weather service could not retrieve information."

    except requests.RequestException:
        return None, "Unable to connect to the weather service."


def weather_advice(weather):
    if not weather:
        return "Check the local weather forecast before travelling."

    temperature = weather["main"]["temp"]
    condition = weather["weather"][0]["main"]

    if condition in ["Rain", "Drizzle", "Thunderstorm"]:
        return (
            "Rainy weather detected. Prefer indoor attractions such as "
            "Albert Hall Museum and City Palace. Carry an umbrella."
        )

    if temperature >= 38:
        return (
            "Very hot weather. Visit attractions early in the morning "
            "or after sunset. Stay hydrated."
        )

    if temperature >= 32:
        return (
            "Warm weather. Carry water, sunscreen and a hat. "
            "Prefer indoor activities during midday."
        )

    if condition in ["Clear", "Clouds"] and temperature < 32:
        return "Weather looks suitable for sightseeing. Enjoy Jaipur!"

    return "Check local conditions and plan your sightseeing accordingly."



# ============================================================
# 7. LANGUAGE TRANSLATOR
# ============================================================

def translate_text(text):

    if not text or not text.strip():
        return None, "Please enter some English text."

    try:
        url = "https://api.mymemory.translated.net/get"

        response = requests.get(
            url,
            params={
                "q": text.strip(),
                "langpair": "en|hi"
            },
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if data.get("responseStatus") != 200:
            return None, "Translation service is temporarily unavailable. Please try again later."

        translated = data.get(
            "responseData", {}
        ).get("translatedText", "")

        translated = html.unescape(translated).strip()

        if not translated:
            return None, "No Hindi translation was received."

        return translated, None

    except requests.exceptions.Timeout:
        return None, "Translation request timed out. Please try again."

    except requests.exceptions.RequestException:
        return None, "Unable to connect to the translation service."

    except Exception:
        return None, "Something went wrong during translation."



# ============================================================
# 8. PERSONALIZED ITINERARY GENERATOR
# ============================================================

def generate_itinerary(days, interests, max_hours, budget):
    selected = [
        place for place in PLACES
        if any(interest in place["interest"] for interest in interests)
    ]

    if not selected:
        selected = PLACES.copy()

    selected.sort(
        key=lambda place: (
            place["fee"] if place["fee"] is not None else 150,
            -len(set(place["interest"]) & set(interests))
        )
    )

    itinerary = []
    remaining = selected.copy()

    for day in range(1, days + 1):
        day_places = []
        used_hours = 0

        for place in remaining[:]:
            if used_hours + place["duration"] <= max_hours:
                day_places.append(place)
                used_hours += place["duration"]
                remaining.remove(place)

        if day_places:
            itinerary.append({
                "day": day,
                "places": day_places,
                "hours": used_hours
            })

        if not remaining:
            break

    return itinerary


def calculate_entry_cost(itinerary):
    total = 0

    for day in itinerary:
        for place in day["places"]:
            if place["fee"] is not None:
                total += place["fee"]

    return total


# ============================================================
# 9. BUDGET CALCULATOR
# ============================================================

def calculate_budget(days, travelers, category, entry_fee):
    rates = COSTS[category]

    accommodation = rates["hotel"] * days
    food = rates["food"] * days * travelers
    transport = rates["transport"] * days * travelers

    total = accommodation + food + transport + entry_fee

    return {
        "accommodation": accommodation,
        "food": food,
        "transport": transport,
        "sightseeing": entry_fee,
        "total": total,
        "per_person": total / travelers
    }


# ============================================================
# 10. AI TRAVEL ASSISTANT
# ============================================================

def ai_response(question, context):
    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    if api_key:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=api_key)

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are Jaipur Explorer, a helpful Jaipur "
                            "tourism assistant. Give concise, practical "
                            "answers. Never invent current ticket prices, "
                            "opening hours, availability or live information. "
                            "Clearly identify estimates."
                        )
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Travel context: {context}\n"
                            f"Question: {question}"
                        )
                    }
                ],
                temperature=0.5,
                max_tokens=500
            )

            return response.choices[0].message.content

        except Exception:
            return (
                "AI service is unavailable. "
                "Please use the travel guide below."
            )

    # Offline/basic FAQ fallback
    q = question.lower()

    if "hawa mahal" in q:
        return (
            "Hawa Mahal, the Palace of Winds, was constructed in 1799. "
            "It is famous for its five-storey facade and 953 small windows."
        )

    if "amber" in q or "amer fort" in q:
        return (
            "Amber Fort is a historic hilltop palace complex known for "
            "its Rajput architecture, courtyards and mirror work."
        )

    if "food" in q:
        return (
            "Try Dal Baati Churma, Pyaaz Kachori, Ghevar, "
            "Gatte ki Sabzi and traditional Rajasthani thalis."
        )

    if "shopping" in q or "market" in q:
        return (
            "Explore Johari Bazaar for jewellery, Bapu Bazaar for textiles "
            "and mojari footwear, and Tripolia Bazaar for lac bangles."
        )

    if "transport" in q or "travel" in q:
        return (
            "Jaipur offers metro, city buses, auto-rickshaws, taxis "
            "and app-based cabs. Compare fares before booking."
        )

    if "budget" in q or "cheap" in q:
        return (
            "Choose budget accommodation, local food, public transport "
            "and group nearby attractions together to reduce costs."
        )

    return (
        "I can help with Jaipur attractions, history, food, shopping, "
        "transport, sightseeing and budget planning. "
        "For personalized recommendations, use the Trip Planner."
    )


# ============================================================
# 11. SIDEBAR NAVIGATION
# ============================================================

with st.sidebar:
    st.markdown(
        "<h1 style='text-align:center;'>🌸 Jaipur Explorer</h1>",
        unsafe_allow_html=True
    )

    st.caption("Your Smart Travel Companion")
    st.divider()

    page = st.radio(
        "MAIN MENU",
        [
            "🏠 Home",
            "🏰 Explore Places",
            "🗓️ Trip Planner",
            "💰 Budget Calculator",
            "🌦️ Weather Guide",
            "🍛 Food Guide",
            "🛍️ Shopping Guide",
            "🌐 Language Translator",
            "🤖 AI Travel Assistant",
            "❤️ Saved Trips",
            "ℹ️ About"
        ]
    )

    st.divider()
    st.markdown("**📍 Destination**")
    st.write("Jaipur, Rajasthan, India")
    st.caption("The Pink City")


# ============================================================
# 12. HOME PAGE
# ============================================================

if page == "🏠 Home":

    st.markdown(
        "<h1 style='text-align:center;'>🌸 Welcome to Jaipur Explorer</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<h4 style='text-align:center;color:#A63D68;'>"
        "Discover the Pink City in a smarter way!"
        "</h4>",
        unsafe_allow_html=True
    )

    if os.path.exists("im.jpg"):
        st.image("im.jpg", width="stretch")
    else:
        st.warning(
            "Home image not found. Place your image named im.jpg "
            "in the same folder as app.py."
        )

    st.markdown("## ✨ Explore Jaipur Your Way")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Tourist Attractions", len(PLACES))

    with col2:
        st.metric("Travel Categories", "5+")

    with col3:
        st.metric("Travel Assistance", "24/7*")

    st.caption(
        "*The app is accessible anytime; live services depend on API availability."
    )

    st.markdown("## 🌺 What can you do here?")

    a, b = st.columns(2)

    with a:
        st.info(
            "🏰 **Discover Places**\n\n"
            "Explore historical forts, palaces, temples and museums."
        )

        st.info(
            "🗓️ **Plan Your Journey**\n\n"
            "Generate itineraries based on your interests and available time."
        )

        st.info(
            "💰 **Manage Your Budget**\n\n"
            "Calculate accommodation, transport, food and sightseeing costs."
        )

    with b:
        st.info(
            "🌦️ **Check Weather**\n\n"
            "Get weather-based travel recommendations."
        )

        st.info(
            "🍛 **Discover Local Food**\n\n"
            "Find popular Rajasthani dishes and food destinations."
        )

        st.info(
            "🤖 **Ask the AI Guide**\n\n"
            "Get assistance with travel-related questions."
        )

    st.markdown("---")
    st.markdown("### 📍 Start Exploring")

    if st.button("Explore Jaipur Attractions", width="stretch"):
        st.session_state["home_explore"] = True

    if st.session_state.get("home_explore"):
        st.success(
            "Choose 'Explore Places' from the sidebar to begin!"
        )


# ============================================================
# 13. EXPLORE PLACES
# ============================================================

elif page == "🏰 Explore Places":

    st.title("🏰 Explore the Pink City")
    st.write("Discover Jaipur's famous attractions and heritage.")

    categories = sorted(set(p["category"] for p in PLACES))

    selected_category = st.selectbox(
        "Select attraction category",
        ["All"] + categories
    )

    search = st.text_input("🔍 Search for a place")

    filtered = PLACES.copy()

    if selected_category != "All":
        filtered = [
            p for p in filtered
            if p["category"] == selected_category
        ]

    if search:
        filtered = [
            p for p in filtered
            if search.lower() in p["name"].lower()
        ]

    if not filtered:
        st.warning("No attractions match your search.")

    for place in filtered:

        with st.container(border=True):

            col1, col2 = st.columns([3, 1])

            with col1:
                st.subheader("📍 " + place["name"])
                st.caption(place["category"])
                st.write(place["description"])

                st.write(
                    "**⏱ Suggested visit duration:**",
                    str(place["duration"]) + " hours"
                )

                st.write(
                    "**🕒 Suggested visit time:**",
                    place["best_time"]
                )

                if place["fee"] is None:
                    st.write(
                        "**🎟 Entry fee:** Verify at the official ticket counter"
                    )
                elif place["fee"] == 0:
                    st.write(
                        "**🎟 Entry fee:** Free at the listed public viewpoint/site"
                    )
                else:
                    st.write(
                        "**🎟 Indicative Indian adult entry fee:** ₹",
                        place["fee"]
                    )

            with col2:
                map_url = (
                    "https://www.google.com/maps/search/?api=1&query="
                    + quote(place["location"])
                )

                st.link_button("📍 Open Map", map_url)

                wiki_button_key = "read_facts_" + place["name"]
                wiki_info_key = "wiki_info_" + place["name"]

                if st.button(
                    "📖 Read Facts",
                    key=wiki_button_key
                ):
                    info = get_wikipedia_info(place["wikipedia"])

                    if info and info["description"]:
                        st.session_state[wiki_info_key] = info
                    else:
                        st.warning(
                            "Wikipedia information is temporarily unavailable."
                        )

            info = st.session_state.get(wiki_info_key)

            if info:
                st.markdown("**Wikipedia information**")
                st.write(info["description"])

                st.markdown(
                    f"[Read full Wikipedia article]({info['url']})"
                )

                if info["image"]:
                    st.image(info["image"], width=300)

            else:
                st.caption(
                    "Descriptions above are the app's curated starter facts. "
                    "Use Read Facts to retrieve the Wikipedia summary."
                )


# ============================================================
# 14. TRIP PLANNER
# ============================================================

elif page == "🗓️ Trip Planner":

    st.title("🗓️ Personalized Trip Planner")

    st.write(
        "Tell us your preferences. Jaipur Explorer will create "
        "a suggested sightseeing itinerary."
    )

    with st.form("trip_form"):

        name = st.text_input("**Traveler name**")

        days = st.slider(
            "**Number of travel days**",
            1, 7, 2
        )

        travelers = st.number_input(
            "**Number of travelers**",
            min_value=1,
            max_value=20,
            value=2
        )

        budget = st.number_input(
            "**Total trip budget (₹)**",
            min_value=1000,
            max_value=1000000,
            value=10000,
            step=500
        )

        interests = st.multiselect(
            "**Choose your interests**",
            [
                "History",
                "Architecture",
                "Photography",
                "Culture",
                "Nature",
                "Science",
                "Art"
            ],
            default=["History", "Architecture"]
        )

        max_hours = st.slider(
            "**Maximum sightseeing hours per day**",
            2, 10, 6
        )

        accommodation_type = st.selectbox(
            "**Accommodation preference**",
            ["Budget", "Standard", "Premium"]
        )

        submitted = st.form_submit_button(
            "✨ Generate My Trip",
            width="stretch"
        )

    if submitted:

        if not name.strip():
            st.error("Please enter your name.")

        elif not interests:
            st.error("Please select at least one interest.")

        else:
            itinerary = generate_itinerary(
                days,
                interests,
                max_hours,
                budget
            )

            if not itinerary:
                st.warning(
                    "No attractions fit the selected duration. "
                    "Increase your sightseeing hours."
                )

            else:
                entry_cost = calculate_entry_cost(itinerary)

                costs = calculate_budget(
                    days,
                    travelers,
                    accommodation_type,
                    entry_cost
                )

                st.session_state["itinerary"] = itinerary
                st.session_state["trip_costs"] = costs
                st.session_state["trip_name"] = name
                st.session_state["trip_days"] = days
                st.session_state["trip_travelers"] = travelers
                st.session_state["trip_category"] = accommodation_type
                st.session_state["trip_budget"] = budget
                st.session_state["trip_interests"] = interests

    if "itinerary" in st.session_state:

        itinerary = st.session_state["itinerary"]
        costs = st.session_state["trip_costs"]

        st.markdown("---")
        st.success("Your personalized itinerary is ready!")

        st.markdown("## 🗺️ Your Travel Schedule")

        for day in itinerary:

            with st.expander(
                f"DAY {day['day']} – {len(day['places'])} Attractions",
                expanded=True
            ):

                for index, place in enumerate(day["places"], 1):

                    st.markdown(
                        f"**{index}. {place['name']}** "
                        f"({place['duration']} hours)"
                    )

                    st.caption(place["description"])

                    st.link_button(
                        "View Location",
                        "https://www.google.com/maps/search/?api=1&query="
                        + quote(place["location"]),
                        key=f"map_{day['day']}_{index}"
                    )

                st.write(
                    "**Total sightseeing time:**",
                    day["hours"],
                    "hours"
                )

        st.markdown("## 💰 Estimated Trip Expenses")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Estimated Cost",
            f"₹{costs['total']:,.0f}"
        )

        col2.metric(
            "Cost Per Person",
            f"₹{costs['per_person']:,.0f}"
        )

        col3.metric(
            "Your Budget",
            f"₹{st.session_state['trip_budget']:,.0f}"
        )

        st.dataframe(
            pd.DataFrame({
                "Expense": [
                    "Accommodation",
                    "Food",
                    "Local Transport",
                    "Sightseeing"
                ],
                "Estimated Amount (₹)": [
                    costs["accommodation"],
                    costs["food"],
                    costs["transport"],
                    costs["sightseeing"]
                ]
            }),
            hide_index=True,
            width="stretch"
        )

        if costs["total"] <= st.session_state["trip_budget"]:
            st.success(
                "Your estimated trip cost is within your budget."
            )
        else:
            st.warning(
                "Your estimated trip cost exceeds your budget. "
                "Try reducing accommodation costs or sightseeing expenses."
            )

        if st.button("❤️ Save My Trip"):
            save_trip(
                st.session_state["trip_name"],
                st.session_state["trip_budget"],
                st.session_state["trip_days"],
                st.session_state["trip_interests"],
                itinerary
            )

            st.success("Your trip has been saved successfully!")


# ============================================================
# 15. BUDGET CALCULATOR
# ============================================================

elif page == "💰 Budget Calculator":

    st.title("💰 Smart Travel Budget Calculator")

    st.write(
        "Estimate the cost of your Jaipur holiday before you travel."
    )

    days = st.number_input(
        "Number of days",
        min_value=1,
        max_value=30,
        value=3
    )

    travelers = st.number_input(
        "Number of travelers",
        min_value=1,
        max_value=20,
        value=2
    )

    category = st.selectbox(
        "Hotel category",
        ["Budget", "Standard", "Premium"]
    )

    extra = st.number_input(
        "Other sightseeing / ticket expenses (₹)",
        min_value=0,
        value=500
    )

    if st.button("Calculate Total Budget"):

        costs = calculate_budget(
            days,
            travelers,
            category,
            extra
        )

        st.markdown("## Your Estimated Expenses")

        for label, key in [
            ("Accommodation", "accommodation"),
            ("Food", "food"),
            ("Transportation", "transport"),
            ("Sightseeing", "sightseeing")
        ]:
            st.write(f"**{label}:** ₹{costs[key]:,.0f}")

        st.markdown("---")

        st.metric(
            "TOTAL TRIP COST",
            f"₹{costs['total']:,.0f}"
        )

        st.metric(
            "COST PER PERSON",
            f"₹{costs['per_person']:,.0f}"
        )

        chart = pd.DataFrame({
            "Expense": [
                "Accommodation",
                "Food",
                "Transport",
                "Sightseeing"
            ],
            "Cost": [
                costs["accommodation"],
                costs["food"],
                costs["transport"],
                costs["sightseeing"]
            ]
        })

        st.bar_chart(chart, x="Expense", y="Cost")

    st.markdown("---")
    st.markdown("### 📋 Indicative Price Guide")

    price_data = pd.DataFrame([
        ["Budget hotel", "₹800–₹2,500", "Per room/night"],
        ["Standard hotel", "₹2,500–₹6,000", "Per room/night"],
        ["Premium hotel", "₹6,000–₹15,000+", "Per room/night"],
        ["Budget food", "₹250–₹500", "Per person/day"],
        ["Standard food", "₹500–₹1,000", "Per person/day"],
        ["Budget local travel", "₹150–₹350", "Per person/day"],
        ["Standard local travel", "₹350–₹800", "Per person/day"],
        ["City bus", "₹10–₹30", "Planning estimate per ride"],
        ["Jaipur Metro", "₹10–₹25+", "Depends on stations travelled"],
        ["Auto / cab", "Variable", "Confirm fare before booking"]
    ], columns=["Service", "Estimated Cost", "Unit"])

    st.dataframe(
        price_data,
        hide_index=True,
        width="stretch"
    )

    st.warning(
        "These are planning estimates, not live hotel quotations or "
        "guaranteed market rates. Hotel prices depend on dates, "
        "availability, location, taxes and room type. Food and transport "
        "costs also vary."
    )


# ============================================================
# 16. WEATHER GUIDE
# ============================================================

elif page == "🌦️ Weather Guide":

    st.title("🌦️ Jaipur Weather Guide")

    st.write(
        "Check current weather and receive suitable travel suggestions."
    )

    city = st.text_input("City", value="Jaipur")

    if st.button("Check Current Weather"):

        with st.spinner("Fetching weather information..."):

            weather, error = get_weather(city)

            if error:
                st.warning(error)
                st.info(
                    "Add your OpenWeather API key to enable live weather."
                )

            elif weather:

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Temperature",
                    f"{weather['main']['temp']} °C"
                )

                col2.metric(
                    "Humidity",
                    f"{weather['main']['humidity']}%"
                )

                col3.metric(
                    "Wind Speed",
                    f"{weather['wind']['speed']} m/s"
                )

                st.subheader(
                    weather["weather"][0]["description"].title()
                )

                st.info(weather_advice(weather))

                st.caption(
                    "Source: OpenWeather. Live readings are subject "
                    "to the API's update frequency."
                )


# ============================================================
# 17. FOOD GUIDE
# ============================================================

elif page == "🍛 Food Guide":

    st.title("🍛 Taste the Flavours of Rajasthan")

    st.write(
        "Discover traditional Rajasthani cuisine and popular "
        "food destinations in Jaipur."
    )

    dishes = [
        (
            "Dal Baati Churma",
            "A traditional combination of baked wheat "
            "balls, lentils and sweet churma."
        ),
        (
            "Pyaaz Kachori",
            "A crispy pastry filled with spicy onion filling."
        ),
        (
            "Ghevar",
            "A traditional disc-shaped Rajasthani sweet."
        ),
        (
            "Gatte ki Sabzi",
            "A popular curry made using gram flour dumplings."
        ),
        (
            "Laal Maas",
            "A traditional spicy Rajasthani meat curry."
        ),
        (
            "Mawa Kachori",
            "A sweet kachori filled with rich mawa."
        ),
        (
            "Ker Sangri",
            "A traditional Rajasthani preparation made using "
            "desert beans and berries."
        )
    ]

    for name, description in dishes:
        with st.expander("🍽️ " + name):
            st.write(description)

    st.markdown("---")
    st.subheader("📍 Popular Food Destinations")

    for item in FOOD_PLACES:

        with st.container(border=True):

            st.markdown(f"**{item['name']}**")
            st.write(item["food"])
            st.write("**Indicative price:**", item["cost"])

            st.link_button(
                "Find on Map",
                "https://www.google.com/maps/search/?api=1&query="
                + quote(item["name"] + ", Jaipur, India")
            )


# ============================================================
# 18. SHOPPING GUIDE
# ============================================================

elif page == "🛍️ Shopping Guide":

    st.title("🛍️ Jaipur Shopping Guide")

    st.write(
        "Explore Jaipur's colourful traditional markets and handicrafts."
    )

    for shop in SHOPPING:

        with st.container(border=True):

            st.subheader("🛒 " + shop["place"])

            st.write("**Popular products:**", shop["items"])

            st.link_button(
                "Explore Market",
                "https://www.google.com/maps/search/?api=1&query="
                + quote(shop["place"] + ", Jaipur, India")
            )

    st.markdown("---")
    st.subheader("🎨 Famous Jaipur Handicrafts")

    st.markdown("""
- **Blue Pottery:** Traditional decorative ceramic art.
- **Block Printing:** Famous Bagru and Sanganeri textiles.
- **Mojari:** Traditional embroidered footwear.
- **Lac Bangles:** Colourful traditional accessories.
- **Gemstones:** Jaipur is well known for gemstone trading.
- **Marble Handicrafts:** Traditional decorative sculptures.
""")

    st.info(
        "Prices depend on material, workmanship and bargaining. "
        "Compare products and request a bill before purchasing."
    )


# ============================================================
# 19. LANGUAGE TRANSLATOR
# ============================================================




elif page == "🌐 Language Translator":

    st.title("🌐 English to Hindi Translator")

    st.write(
        "Enter any English sentence and translate it into Hindi "
        "for easier communication during your Jaipur trip."
    )

    source_text = st.text_area(
        "Enter English text",
        placeholder="Example: Where is the nearest bus station?"
    )

    if st.button("Translate to Hindi"):

        if source_text.strip():

            with st.spinner("Translating into Hindi..."):

                result, error = translate_text(source_text)

            if error:
                st.error(error)

            else:
                st.markdown("### हिंदी अनुवाद")
                st.success(result)

        else:
            st.warning("Please enter some English text first.")

    st.markdown("---")

    st.subheader("💬 Useful Travel Phrases")

    phrases = {
        "Where is the hotel?": "होटल कहाँ है?",
        "How much does this cost?": "इसकी कीमत कितनी है?",
        "Please help me.": "कृपया मेरी मदद करें।",
        "Where is the railway station?": "रेलवे स्टेशन कहाँ है?",
        "Thank you.": "धन्यवाद।"
    }

    for english, hindi in phrases.items():

        with st.container(border=True):
            st.write("**English:**", english)
            st.write("**Hindi:**", hindi)



# ============================================================
# 20. AI TRAVEL ASSISTANT
# ============================================================

elif page == "🤖 AI Travel Assistant":

    st.title("🤖 Jaipur Explorer – Virtual Travel Guide")

    st.write(
        "Ask questions about Jaipur attractions, food, "
        "transportation, shopping and trip planning."
    )

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    for message in st.session_state["chat_history"]:

        with st.chat_message(message["role"]):
            st.write(message["content"])

    question = st.chat_input(
        "Ask your Jaipur travel question..."
    )

    if question:

        st.session_state["chat_history"].append({
            "role": "user",
            "content": question
        })

        context = (
            "Destination: Jaipur. "
            "This is a tourism guide application."
        )

        with st.spinner("Your travel assistant is thinking..."):

            answer = ai_response(question, context)

        st.session_state["chat_history"].append({
            "role": "assistant",
            "content": answer
        })

        st.rerun()

    if st.button("Clear Conversation"):
        st.session_state["chat_history"] = []
        st.rerun()

    st.caption(
        "The AI assistant uses OpenAI when configured. Otherwise, "
        "a built-in FAQ assistant provides basic answers."
    )


# ============================================================
# 21. SAVED TRIPS
# ============================================================

elif page == "❤️ Saved Trips":

    st.title("❤️ Your Saved Travel Plans")

    df = get_saved_trips()

    if df.empty:

        st.info(
            "You haven't saved any trips yet. "
            "Create an itinerary using the Trip Planner."
        )

    else:

        st.dataframe(
            df.drop(columns=["itinerary"]),
            width="stretch",
            hide_index=True
        )

        selected_id = st.selectbox(
            "Select a trip to view its itinerary",
            df["id"].tolist()
        )

        selected_trip = df[df["id"] == selected_id].iloc[0]

        st.subheader(
            f"Trip by {selected_trip['traveler_name']}"
        )

        saved_itinerary = json.loads(
            selected_trip["itinerary"]
        )

        for day in saved_itinerary:

            st.markdown(f"### Day {day['day']}")

            for place in day["places"]:
                st.write(
                    f"📍 **{place['name']}** – "
                    f"{place['duration']} hours"
                )


# ============================================================
# 22. ABOUT PAGE
# ============================================================

elif page == "ℹ️ About":

    st.title("ℹ️ About Jaipur Explorer")

    st.markdown("""
### 🌸 Smart Tourism Guide Application

Jaipur Explorer is an intelligent tourism application designed
to make travelling in Jaipur easier, affordable and personalized.

### 🎯 Main Objectives

1. Provide personalized tourist recommendations.
2. Help tourists plan affordable trips.
3. Provide language translation assistance.
4. Offer weather-based travel suggestions.
5. Provide an AI-powered virtual travel guide.

### 🛠 Technologies Used

- Python
- Streamlit
- SQLite
- Pandas
- OpenWeather API
- Wikipedia REST API
- Google Translate library
- OpenAI API

### 📚 Information Sources

- Wikipedia: https://www.wikipedia.org/
- Rajasthan Tourism: https://www.tourism.rajasthan.gov.in/
- Jaipur Development Authority: https://jda.rajasthan.gov.in/
- Jaipur Metro: https://transport.rajasthan.gov.in/

### ⚠️ Travel Information Disclaimer

Attraction fees, hotel prices, food prices, opening hours and
transport charges may change.

Always verify current prices, availability and operating
information with the relevant official provider before travelling.

### 🌺 Our Goal

To make Jaipur tourism smarter, more accessible,
affordable and enjoyable for everyone.
""")

    st.success(
        "Thank you for exploring Jaipur with Jaipur Explorer! 🌸"
    )


# ============================================================
# 23. FOOTER
# ============================================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center; color:#A63D68;">
        <h4>🌸 JAIPUR EXPLORER 🌸</h4>
        <p>Your Smart Travel Companion</p>
        <p>Made with ❤️ using Python and Streamlit</p>
        <small>Tourism • Technology • Personalization</small>
    </div>
    """,
    unsafe_allow_html=True
)
