import streamlit as st
import requests
import json
import time
import folium
from streamlit_folium import st_folium

# --- Config ---
st.set_page_config(
    page_title="AI Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

BACKEND_URL = "http://127.0.0.1:8000"

# --- Custom CSS for premium mobile-friendly look ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * { font-family: 'Inter', sans-serif; }
    
    .main { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); }
    .stApp { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); }
    
    .block-container { max-width: 1200px; padding: 1rem 1rem; }
    
    /* Chat messages */
    .user-msg {
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white; padding: 12px 18px; border-radius: 18px 18px 4px 18px;
        margin: 8px 0; max-width: 80%; margin-left: auto; font-size: 14px;
    }
    .ai-msg {
        background: rgba(255,255,255,0.08); backdrop-filter: blur(20px);
        border: 1px solid rgba(255,255,255,0.15);
        color: #e0e0e0; padding: 12px 18px; border-radius: 18px 18px 18px 4px;
        margin: 8px 0; max-width: 85%; font-size: 14px;
    }
    
    /* Day cards */
    .day-card {
        background: rgba(255,255,255,0.06); backdrop-filter: blur(16px);
        border: 1px solid rgba(255,255,255,0.12); border-radius: 16px;
        padding: 20px; margin: 12px 0;
        transition: transform 0.2s; color: #e0e0e0;
    }
    .day-card:hover { transform: translateY(-2px); border-color: rgba(102,126,234,0.5); }
    
    .day-header {
        font-size: 18px; font-weight: 700; color: #667eea;
        margin-bottom: 12px; display: flex; align-items: center; gap: 8px;
    }
    
    .tier-badge {
        display: inline-block; padding: 3px 10px; border-radius: 12px;
        font-size: 11px; font-weight: 600; text-transform: uppercase;
    }
    .tier-luxury { background: linear-gradient(135deg, #f5af19, #f12711); color: white; }
    .tier-mid { background: linear-gradient(135deg, #667eea, #764ba2); color: white; }
    .tier-budget { background: linear-gradient(135deg, #11998e, #38ef7d); color: white; }
    
    .item-row {
        display: flex; justify-content: space-between; align-items: center;
        padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,0.06);
    }
    .item-name { font-weight: 500; color: #e0e0e0; }
    .item-price { color: #667eea; font-weight: 600; }
    
    .booking-badge {
        display: inline-block; padding: 2px 8px; border-radius: 8px;
        background: rgba(56,239,125,0.15); color: #38ef7d;
        font-size: 11px; font-weight: 600;
    }
    
    .budget-bar {
        background: rgba(255,255,255,0.08); border-radius: 8px; height: 8px;
        overflow: hidden; margin: 8px 0;
    }
    .budget-fill {
        height: 100%; border-radius: 8px;
        transition: width 0.5s ease;
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: rgba(15,12,41,0.95); backdrop-filter: blur(20px);
    }
    section[data-testid="stSidebar"] .stMarkdown { color: #c0c0c0; }
    
    h1, h2, h3 { color: #e0e0e0 !important; }
    .stChatMessage { background: transparent !important; }
    
    /* Mobile responsive */
    @media (max-width: 768px) {
        .block-container { padding: 0.5rem; }
        .day-card { padding: 12px; }
    }
</style>
""", unsafe_allow_html=True)

# --- Session State Init ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"st_{int(time.time())}"
if "itinerary" not in st.session_state:
    st.session_state.itinerary = None
if "budget" not in st.session_state:
    st.session_state.budget = 2000.0
if "profile_id" not in st.session_state:
    st.session_state.profile_id = "streamlit_user"

# --- Sidebar ---
with st.sidebar:
    st.markdown("## Settings")
    
    budget = st.slider(
        "Trip Budget ($)",
        min_value=200, max_value=10000, value=int(st.session_state.budget), step=100,
        help="Adjust your budget to see the itinerary change in real-time"
    )
    st.session_state.budget = float(budget)
    
    tier = "budget" if budget < 800 else ("mid" if budget < 2000 else "luxury")
    tier_colors = {"budget": "#38ef7d", "mid": "#667eea", "luxury": "#f5af19"}
    st.markdown(f"**Current Tier:** <span style='color:{tier_colors[tier]}'>{tier.upper()}</span>", unsafe_allow_html=True)
    
    st.divider()
    
    st.markdown("## Trip State")
    if st.session_state.itinerary:
        itin = st.session_state.itinerary
        summary = itin.get("summary", {})
        st.metric("Total Cost", f"${summary.get('total_cost', 0)}")
        st.metric("Tier", summary.get("tier", "N/A").upper())
        if summary.get("budget_limit"):
            remaining = summary["budget_limit"] - summary["total_cost"]
            st.metric("Remaining", f"${remaining:.0f}")
    else:
        st.info("Start chatting to generate an itinerary!")
    
    st.divider()
    if st.button("New Trip", use_container_width=True):
        st.session_state.messages = []
        st.session_state.itinerary = None
        st.session_state.thread_id = f"st_{int(time.time())}"
        st.rerun()

# --- Header ---
st.markdown("# AI Travel Planner")
st.markdown("*Plan your dream trip with AI-powered recommendations, real-time weather, and interactive maps.*")

# --- Main Layout ---
col_chat, col_itin = st.columns([1, 1])

# --- Chat Column ---
with col_chat:
    st.markdown("### Chat")
    
    # Display messages
    chat_container = st.container(height=400)
    with chat_container:
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown(f'<div class="user-msg">{msg["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="ai-msg">{msg["content"]}</div>', unsafe_allow_html=True)
    
    # Input
    user_input = st.chat_input("Where do you want to go?")
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        
        try:
            payload = {
                "thread_id": st.session_state.thread_id,
                "message": user_input,
                "budget": st.session_state.budget,
                "profile_id": st.session_state.profile_id
            }
            resp = requests.post(f"{BACKEND_URL}/graph/invoke", json=payload, timeout=120)
            data = resp.json()
            
            reply = data.get("reply", "Sorry, something went wrong.")
            st.session_state.messages.append({"role": "assistant", "content": reply})
            
            if data.get("itinerary"):
                st.session_state.itinerary = data["itinerary"]
            
        except Exception as e:
            st.session_state.messages.append({"role": "assistant", "content": f"Connection error: {e}"})
        
        st.rerun()

# --- Itinerary Column ---
with col_itin:
    st.markdown("### Your Journey")
    
    if st.session_state.itinerary:
        itin = st.session_state.itinerary
        summary = itin.get("summary", {})
        tier = summary.get("tier", "mid")
        tier_class = f"tier-{tier}"
        
        # Budget progress bar
        if summary.get("budget_limit") and summary.get("total_cost"):
            pct = min((summary["total_cost"] / summary["budget_limit"]) * 100, 100)
            bar_color = "#38ef7d" if pct < 70 else ("#f5af19" if pct < 90 else "#f12711")
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;color:#a0a0a0;font-size:12px;">
                <span>Spent: ${summary['total_cost']}</span>
                <span>Budget: ${summary['budget_limit']}</span>
            </div>
            <div class="budget-bar">
                <div class="budget-fill" style="width:{pct}%;background:{bar_color};"></div>
            </div>
            """, unsafe_allow_html=True)
        
        # Day cards
        for day in itin.get("days", []):
            st.markdown(f"""
            <div class="day-card">
                <div class="day-header">
                    Day {day['dayNumber']} - {day.get('city', 'Unknown')}
                    <span class="tier-badge {tier_class}">{tier}</span>
                </div>
            """, unsafe_allow_html=True)
            
            # Weather
            weather = day.get("weather", {})
            if weather:
                temp = weather.get("temp", "N/A")
                desc = weather.get("description", "")
                st.markdown(f"**Weather:** {temp} | {desc}")
            
            # Hotel
            hotel = day.get("hotel", {})
            if hotel:
                stars = "★" * hotel.get("stars", 0)
                st.markdown(f"""
                <div class="item-row">
                    <div>
                        <span class="item-name">{hotel.get('name', 'Hotel')}</span>
                        <span style="color:#f5af19;font-size:12px;margin-left:6px;">{stars}</span>
                        <br><span style="color:#888;font-size:12px;">{hotel.get('roomType', '')}</span>
                    </div>
                    <span class="item-price">${hotel.get('rate', 0)}/night</span>
                </div>
                """, unsafe_allow_html=True)
                
                if hotel.get("mapLink"):
                    st.link_button("View Hotel on Map", hotel["mapLink"], use_container_width=True)
            
            # Activities
            for act in day.get("activities", []):
                st.markdown(f"""
                <div class="item-row">
                    <span class="item-name">{act.get('name', 'Activity')}</span>
                    <span class="item-price">${act.get('price', 0)}</span>
                </div>
                """, unsafe_allow_html=True)
            
            # Meals
            for meal in day.get("meals", []):
                st.markdown(f"""
                <div class="item-row">
                    <div>
                        <span class="item-name">{meal.get('name', 'Restaurant')}</span>
                        <br><span style="color:#888;font-size:11px;">Famous for: {meal.get('specialty', '')}</span>
                    </div>
                    <span class="item-price">${meal.get('price', 0)}</span>
                </div>
                """, unsafe_allow_html=True)
            
            # Booking confirmations
            bookings = day.get("bookingConfirmations", {})
            if bookings:
                booking_badges = " ".join([
                    f'<span class="booking-badge">CONFIRMED: {k.upper()} {v}</span>'
                    for k, v in bookings.items()
                ])
                st.markdown(f"<div style='margin-top:8px;'>{booking_badges}</div>", unsafe_allow_html=True)
            
            # Daily cost
            st.markdown(f"""
                <div style="text-align:right;margin-top:8px;font-weight:600;color:#667eea;">
                    Daily Total: ${day.get('dailyCost', 0)}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        # Book All button
        st.markdown("")
        if st.button("Book Entire Trip", type="primary", use_container_width=True):
            booking_json = {
                "status": "CONFIRMED",
                "booking_id": f"BK-{int(time.time())}",
                "total_cost": summary.get("total_cost", 0),
                "tier": tier,
                "destination": itin["days"][0]["city"] if itin.get("days") else "Unknown",
                "confirmation_time": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            st.json(booking_json)
            st.success("Trip booked successfully! Check your email for confirmation.")
    else:
        st.markdown("""
        <div style="text-align:center;padding:60px 20px;color:#888;">
            <div style="font-size:48px;margin-bottom:12px;">✈️</div>
            <div style="font-size:16px;">Your itinerary will appear here</div>
            <div style="font-size:13px;margin-top:4px;">Start chatting to plan your dream trip</div>
        </div>
        """, unsafe_allow_html=True)
