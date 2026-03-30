"""
SeaSense - The Ocean, Explained
Streamlit Frontend Demo
Simple web interface for testing the SeaSense system
"""

import os
import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
from geopy.geocoders import Nominatim

# Page configuration
st.set_page_config(
    page_title="SeaSense - The Ocean, Explained",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Disable Streamlit's automatic rerun behavior
if 'initialized' not in st.session_state:
    st.session_state.initialized = True

# Constants
API_BASE_URL = "http://localhost:8000/api/v1"
WEATHER_API_KEY = "cd80d08c50c273be8cd4a84073963926"  # Get free key from openweathermap.org

# Custom CSS for stunning Earth background and metrics display
def inject_custom_css():
    st.markdown("""
    <script>
        // Prevent any automatic page refreshes
        window.addEventListener('load', function() {
            const style = document.createElement('style');
            style.textContent = '* { animation-play-state: paused !important; }';
            document.head.appendChild(style);
        });
    </script>
    <style>
        /* Main background with static stars (no animation) */
        .stApp {
            background: #0a1628;
            background-image: 
                radial-gradient(2px 2px at 20% 30%, white, transparent),
                radial-gradient(2px 2px at 60% 70%, white, transparent),
                radial-gradient(1px 1px at 50% 50%, white, transparent),
                radial-gradient(1px 1px at 80% 10%, white, transparent),
                radial-gradient(2px 2px at 90% 60%, white, transparent),
                radial-gradient(1px 1px at 33% 90%, white, transparent),
                radial-gradient(1px 1px at 70% 40%, white, transparent),
                linear-gradient(to bottom, #000000 0%, #0a1628 50%, #000000 100%);
            background-size: 200% 200%, 200% 200%, 200% 200%, 200% 200%, 200% 200%, 200% 200%, 200% 200%, 100% 100%;
            background-position: center;
            background-attachment: fixed;
        }
        
        /* Static Earth in background (no animation) */
        .earth-container {
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            width: 600px;
            height: 600px;
            opacity: 0.15;
            z-index: 0;
            pointer-events: none;
        }
        
        /* Main content area */
        .main .block-container {
            position: relative;
            z-index: 1;
            padding-top: 2rem;
        }
        
        /* Glass morphism effect for containers */
        .glass-container {
            background: rgba(10, 25, 47, 0.7);
            backdrop-filter: blur(20px);
            border-radius: 20px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            padding: 25px;
            box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.5);
            transition: all 0.3s ease;
        }
        
        .glass-container:hover {
            box-shadow: 0 12px 40px 0 rgba(31, 38, 135, 0.7);
            transform: translateY(-5px);
        }
        
        /* Weather widget styling - Enhanced */
        .weather-widget {
            background: linear-gradient(135deg, rgba(20, 50, 93, 0.9) 0%, rgba(8, 28, 57, 0.9) 100%);
            backdrop-filter: blur(20px);
            border-radius: 25px;
            padding: 30px;
            color: white;
            box-shadow: 0 15px 45px 0 rgba(0, 0, 0, 0.4);
            border: 2px solid rgba(100, 200, 255, 0.3);
            margin-bottom: 20px;
            position: relative;
            overflow: hidden;
        }
        
        .weather-widget::before {
            content: '';
            position: absolute;
            top: -50%;
            right: -50%;
            width: 200%;
            height: 200%;
            background: radial-gradient(circle, rgba(100, 200, 255, 0.1) 0%, transparent 70%);
            animation: float 8s ease-in-out infinite;
        }
        
        .weather-temp {
            font-size: 4.5rem;
            font-weight: 800;
            text-shadow: 3px 3px 6px rgba(0,0,0,0.5);
            background: linear-gradient(135deg, #fff 0%, #64b5f6 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .weather-location {
            font-size: 1.8rem;
            font-weight: 600;
            opacity: 1;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .weather-time {
            font-size: 1.3rem;
            opacity: 0.9;
            font-weight: 300;
            letter-spacing: 0.5px;
        }
        
        /* Metrics styling - Enhanced */
        .metric-card {
            background: linear-gradient(135deg, rgba(30, 60, 114, 0.6) 0%, rgba(15, 35, 70, 0.6) 100%);
            backdrop-filter: blur(15px);
            border-radius: 18px;
            padding: 20px;
            margin: 8px 0;
            border: 2px solid rgba(100, 200, 255, 0.2);
            color: white;
            text-align: center;
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }
        
        .metric-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: -100%;
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255,255,255,0.1), transparent);
            transition: left 0.5s;
        }
        
        .metric-card:hover {
            transform: translateY(-8px) scale(1.05);
            box-shadow: 0 15px 40px rgba(100, 200, 255, 0.3);
            border-color: rgba(100, 200, 255, 0.5);
        }
        
        .metric-card:hover::before {
            left: 100%;
        }
        
        .metric-value {
            font-size: 2.5rem;
            font-weight: 800;
            background: linear-gradient(135deg, #4fc3f7 0%, #00e5ff 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            text-shadow: 0 0 20px rgba(79, 195, 247, 0.5);
            margin: 10px 0;
        }
        
        .metric-label {
            font-size: 1rem;
            opacity: 0.9;
            text-transform: uppercase;
            letter-spacing: 2px;
            font-weight: 600;
            margin-bottom: 8px;
        }
        
        .metric-icon {
            font-size: 2.5rem;
            margin-bottom: 10px;
            filter: drop-shadow(0 0 10px rgba(100, 200, 255, 0.5));
        }
        
        /* Header styling - Enhanced */
        h1 {
            color: white !important;
            text-shadow: 3px 3px 6px rgba(0,0,0,0.7);
            font-weight: 800 !important;
            background: linear-gradient(135deg, #fff 0%, #64b5f6 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        h2, h3 {
            color: #64b5f6 !important;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
            font-weight: 700 !important;
        }
        
        /* Make all text visible on dark background */
        p, span, div, label {
            color: rgba(255, 255, 255, 0.9) !important;
        }
        
        /* Sidebar styling - Compact & Enhanced */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, rgba(10, 20, 40, 0.98) 0%, rgba(5, 15, 30, 0.98) 100%);
            backdrop-filter: blur(15px);
            border-right: 1px solid rgba(100, 200, 255, 0.2);
            width: """ + str(st.session_state.get('sidebar_width', 200)) + """px !important;
            max-width: """ + str(st.session_state.get('sidebar_width', 200)) + """px !important;
            min-width: """ + str(st.session_state.get('sidebar_width', 200)) + """px !important;
        }
        
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3 {
            color: #64b5f6 !important;
            font-size: 1rem !important;
        }
        
        section[data-testid="stSidebar"] .stMetric {
            font-size: 0.85rem !important;
        }
        
        /* Sample Query Chips - Horizontal */
        .sample-chips-container {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            padding: 15px 0;
            margin-bottom: 20px;
        }
        
        .sample-chip {
            display: inline-block;
            background: linear-gradient(135deg, rgba(102, 126, 234, 0.3) 0%, rgba(118, 75, 162, 0.3) 100%);
            border: 1px solid rgba(100, 200, 255, 0.3);
            border-radius: 20px;
            padding: 8px 16px;
            color: #fff;
            font-size: 0.9rem;
            cursor: pointer;
            transition: all 0.3s ease;
            backdrop-filter: blur(10px);
        }
        
        .sample-chip:hover {
            background: linear-gradient(135deg, rgba(102, 126, 234, 0.6) 0%, rgba(118, 75, 162, 0.6) 100%);
            border-color: rgba(100, 200, 255, 0.6);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
        
        /* Tabbed Interface */
        .stTabs {
            background: rgba(10, 25, 47, 0.6);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 10px;
        }
        
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background: transparent;
        }
        
        .stTabs [data-baseweb="tab"] {
            background: rgba(30, 60, 114, 0.4);
            backdrop-filter: blur(10px);
            border-radius: 10px;
            color: rgba(255, 255, 255, 0.8);
            padding: 12px 24px;
            border: 1px solid rgba(100, 200, 255, 0.2);
            font-weight: 600;
        }
        
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white !important;
            border-color: rgba(100, 200, 255, 0.5);
        }
        
        /* Answer Display Area */
        .answer-container {
            background: rgba(10, 25, 47, 0.7);
            backdrop-filter: blur(20px);
            border-radius: 20px;
            border: 2px solid rgba(100, 200, 255, 0.3);
            padding: 25px;
            margin-top: 20px;
            min-height: 400px;
        }
        
        /* Query Input Area */
        .query-section {
            background: rgba(10, 25, 47, 0.7);
            backdrop-filter: blur(20px);
            border-radius: 20px;
            border: 2px solid rgba(100, 200, 255, 0.2);
            padding: 20px;
            margin-bottom: 15px;
        }
        
        /* Button styling - Enhanced */
        .stButton>button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 12px;
            padding: 12px 28px;
            font-weight: 700;
            font-size: 1rem;
            box-shadow: 0 6px 20px 0 rgba(102, 126, 234, 0.5);
            transition: all 0.3s ease;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .stButton>button:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 30px 0 rgba(102, 126, 234, 0.8);
            background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
        }
        
        /* Text input styling - Enhanced */
        .stTextInput>div>div>input, 
        .stTextArea>div>div>textarea {
            background: rgba(10, 25, 47, 0.7);
            backdrop-filter: blur(10px);
            border: 2px solid rgba(100, 200, 255, 0.3);
            border-radius: 12px;
            color: white;
            padding: 12px;
            font-size: 1rem;
        }
        
        .stTextInput>div>div>input:focus,
        .stTextArea>div>div>textarea:focus {
            border-color: rgba(100, 200, 255, 0.6);
            box-shadow: 0 0 20px rgba(100, 200, 255, 0.3);
        }
        
        /* Chat message styling */
        .stChatMessage {
            background: rgba(10, 25, 47, 0.6);
            backdrop-filter: blur(15px);
            border-radius: 15px;
            border: 1px solid rgba(100, 200, 255, 0.2);
            padding: 15px;
            margin: 10px 0;
        }
        
        /* Expander styling */
        .streamlit-expanderHeader {
            background: rgba(10, 25, 47, 0.6);
            backdrop-filter: blur(10px);
            border-radius: 10px;
            color: white;
        }
        
        /* Tabs styling */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
        }
        
        .stTabs [data-baseweb="tab"] {
            background: rgba(10, 25, 47, 0.6);
            backdrop-filter: blur(10px);
            border-radius: 10px;
            color: white;
            padding: 10px 20px;
        }
        
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
    </style>
    """, unsafe_allow_html=True)

def get_user_location():
    """Get user's location - Default set to Chennai, India"""
    # Return Chennai as default location
    return {
        'city': 'Chennai',
        'region': 'Tamil Nadu',
        'country': 'India',
        'lat': 13.0827,
        'lon': 80.2707,
        'timezone': 'Asia/Kolkata'
    }

def get_weather_data(lat, lon, api_key):
    """Fetch weather data from OpenWeatherMap"""
    try:
        # Current weather
        weather_url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric"
        weather_response = requests.get(weather_url, timeout=5)
        
        # Air pollution
        pollution_url = f"https://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={api_key}"
        pollution_response = requests.get(pollution_url, timeout=5)
        
        weather_data = None
        pollution_data = None
        
        if weather_response.status_code == 200:
            weather_data = weather_response.json()
        
        if pollution_response.status_code == 200:
            pollution_data = pollution_response.json()
        
        return weather_data, pollution_data
    except:
        return None, None

def get_weather_icon(weather_id):
    """Get weather emoji based on OpenWeatherMap condition code"""
    if 200 <= weather_id < 300:
        return "⛈️"
    elif 300 <= weather_id < 400:
        return "🌦️"
    elif 500 <= weather_id < 600:
        return "🌧️"
    elif 600 <= weather_id < 700:
        return "❄️"
    elif 700 <= weather_id < 800:
        return "🌫️"
    elif weather_id == 800:
        return "☀️"
    elif 801 <= weather_id < 900:
        return "☁️"
    return "🌍"

def get_aqi_info(aqi):
    """Get AQI description and color"""
    if aqi == 1:
        return "Good", "#00e400"
    elif aqi == 2:
        return "Fair", "#ffff00"
    elif aqi == 3:
        return "Moderate", "#ff7e00"
    elif aqi == 4:
        return "Poor", "#ff0000"
    elif aqi == 5:
        return "Very Poor", "#8f3f97"
    return "Unknown", "#808080"

def display_weather_widget(location, weather_data, pollution_data):
    """Display beautiful weather widget with comprehensive metrics"""
    current_time = datetime.now()
    
    # Add animated Earth background
    st.markdown("""
    <div class="earth-container">
        <img src="https://upload.wikimedia.org/wikipedia/commons/9/97/The_Earth_seen_from_Apollo_17.jpg" 
             style="width: 100%; height: 100%; object-fit: cover; border-radius: 50%; filter: blur(3px);">
    </div>
    """, unsafe_allow_html=True)
    
    # Weather Widget HTML
    if weather_data:
        temp = weather_data['main']['temp']
        feels_like = weather_data['main']['feels_like']
        humidity = weather_data['main']['humidity']
        pressure = weather_data['main']['pressure']
        wind_speed = weather_data['wind']['speed']
        visibility = weather_data.get('visibility', 0) / 1000  # Convert to km
        cloudiness = weather_data['clouds']['all']
        weather_desc = weather_data['weather'][0]['description'].title()
        weather_id = weather_data['weather'][0]['id']
        weather_icon = get_weather_icon(weather_id)
        
        # Calculate AQI for condition
        if pollution_data and 'list' in pollution_data:
            aqi = pollution_data['list'][0]['main']['aqi']
            aqi_text, aqi_color = get_aqi_info(aqi)
            components = pollution_data['list'][0]['components']
            pm25 = components.get('pm2_5', 0)
        else:
            aqi_text = "N/A"
            aqi_color = "#808080"
            pm25 = 0
        
        # Weather widget matching reference format - Fixed HTML rendering
        st.markdown(f"""
        <div class="weather-widget" style="padding: 25px;">
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 25px;">
                <div style="flex: 1;">
                    <div style="display: flex; align-items: center; gap: 15px;">
                        <div style="font-size: 3.5rem;">🌊</div>
                        <div>
                            <div style="font-size: 2.5rem; font-weight: 800; line-height: 1; margin-bottom: 5px; color: #fff;">SeaSense</div>
                            <div style="font-size: 1rem; opacity: 0.8; color: rgba(255,255,255,0.8);">The Ocean, Explained</div>
                        </div>
                    </div>
                </div>
                <div style="text-align: right;">
                    <div style="font-size: 1.5rem; margin-bottom: 8px; color: #fff;">📍 {location['city']}, {location['country']}</div>
                    <div style="font-size: 1rem; opacity: 0.8; margin-bottom: 8px;">🕐 {current_time.strftime('%A, %B %d, %Y - %I:%M %p')}</div>
                    <div class="weather-temp" style="font-size: 3.5rem; line-height: 1; margin-bottom: 8px;">{weather_icon} {temp:.1f}°C</div>
                    <div style="font-size: 1rem; opacity: 0.8;">{weather_desc} • Feels like {feels_like:.1f}°C</div>
                </div>
            </div>
            <div style="display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-top: 20px;">
                <div style="text-align: center; padding: 18px 10px; background: rgba(30, 60, 114, 0.4); border-radius: 12px; border: 1px solid rgba(100, 200, 255, 0.2);">
                    <div style="font-size: 2rem; margin-bottom: 8px;">💧</div>
                    <div style="font-size: 0.7rem; opacity: 0.8; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 5px;">Humidity</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: #4fc3f7;">{humidity}%</div>
                </div>
                <div style="text-align: center; padding: 18px 10px; background: rgba(30, 60, 114, 0.4); border-radius: 12px; border: 1px solid rgba(100, 200, 255, 0.2);">
                    <div style="font-size: 2rem; margin-bottom: 8px;">🌪️</div>
                    <div style="font-size: 0.7rem; opacity: 0.8; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 5px;">Wind Speed</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: #4fc3f7;">{wind_speed:.1f} m/s</div>
                </div>
                <div style="text-align: center; padding: 18px 10px; background: rgba(30, 60, 114, 0.4); border-radius: 12px; border: 1px solid rgba(100, 200, 255, 0.2);">
                    <div style="font-size: 2rem; margin-bottom: 8px;">🌡️</div>
                    <div style="font-size: 0.7rem; opacity: 0.8; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 5px;">Pressure</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: #4fc3f7;">{pressure}</div>
                    <div style="font-size: 0.6rem; opacity: 0.7;">hPa</div>
                </div>
                <div style="text-align: center; padding: 18px 10px; background: rgba(30, 60, 114, 0.4); border-radius: 12px; border: 1px solid rgba(100, 200, 255, 0.2);">
                    <div style="font-size: 2rem; margin-bottom: 8px;">👁️</div>
                    <div style="font-size: 0.7rem; opacity: 0.8; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 5px;">Visibility</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: #4fc3f7;">{visibility:.1f}</div>
                    <div style="font-size: 0.6rem; opacity: 0.7;">km</div>
                </div>
                <div style="text-align: center; padding: 18px 10px; background: rgba(30, 60, 114, 0.4); border-radius: 12px; border: 1px solid rgba(100, 200, 255, 0.2);">
                    <div style="font-size: 2rem; margin-bottom: 8px;">☁️</div>
                    <div style="font-size: 0.7rem; opacity: 0.8; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 5px;">Cloudiness</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: #4fc3f7;">{cloudiness}%</div>
                </div>
                <div style="text-align: center; padding: 18px 10px; background: rgba(30, 60, 114, 0.4); border-radius: 12px; border: 1px solid rgba(100, 200, 255, 0.2);">
                    <div style="font-size: 2rem; margin-bottom: 8px;">🍃</div>
                    <div style="font-size: 0.7rem; opacity: 0.8; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 5px;">Air Quality</div>
                    <div style="font-size: 1.3rem; font-weight: 700; color: {aqi_color};">{aqi_text}</div>
                    <div style="font-size: 0.6rem; opacity: 0.7;">PM2.5: {pm25:.1f}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    else:
        # Fallback if weather API fails
        st.markdown(f"""
        <div class="weather-widget">
            <div style="display: flex; align-items: center; justify-content: space-between;">
                <div style="flex: 1;">
                    <div style="font-size: 1.2rem; opacity: 0.8;">🕐 {current_time.strftime('%A, %B %d - %I:%M %p')}</div>
                </div>
                <div style="text-align: right;">
                    <div class="weather-location">📍 {location['city']}, {location['country']}</div>
                </div>
            </div>
            <hr style="border-color: rgba(100, 200, 255, 0.3); margin: 15px 0;">
            <div style="text-align: right;">
                <div class="weather-temp">🌍 SeaSense</div>
                <div style="font-size: 1.5rem; opacity: 0.9; margin-top: 10px;">The Ocean, Explained</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

def check_backend_health_auto(api_url: str):
    """Automatically check backend health on app load"""
    try:
        response = requests.get(f"{api_url.replace('/api/v1', '')}/health", timeout=5)
        if response.status_code == 200:
            health_data = response.json()
            return {"status": "healthy", "data": health_data}
        else:
            return {"status": "error", "message": f"HTTP {response.status_code}"}
    except requests.exceptions.RequestException as e:
        return {"status": "offline", "message": str(e)}


def main():
    """Main Streamlit application"""
    
    # Inject custom CSS
    inject_custom_css()
    
    # Initialize error state
    if 'current_error' not in st.session_state:
        st.session_state.current_error = None
    
    # Initialize sidebar width
    if 'sidebar_width' not in st.session_state:
        st.session_state.sidebar_width = 350
    
    # Auto-check backend health on first load
    if 'backend_health' not in st.session_state:
        st.session_state.backend_health = check_backend_health_auto(API_BASE_URL)
    
    # Get user location and weather
    if 'location' not in st.session_state:
        st.session_state.location = get_user_location()
    
    location = st.session_state.location
    
    # Fetch weather data with caching (refresh every 10 minutes)
    weather_data, pollution_data = None, None
    if WEATHER_API_KEY and WEATHER_API_KEY != "YOUR_OPENWEATHERMAP_API_KEY":
        # Cache weather data in session state to avoid constant API calls
        current_time = datetime.now()
        
        if 'weather_data' not in st.session_state or 'last_weather_update' not in st.session_state:
            weather_data, pollution_data = get_weather_data(location['lat'], location['lon'], WEATHER_API_KEY)
            st.session_state.weather_data = weather_data
            st.session_state.pollution_data = pollution_data
            st.session_state.last_weather_update = current_time
        else:
            # Check if 10 minutes have passed
            time_diff = (current_time - st.session_state.last_weather_update).total_seconds()
            if time_diff > 600:  # 10 minutes
                weather_data, pollution_data = get_weather_data(location['lat'], location['lon'], WEATHER_API_KEY)
                st.session_state.weather_data = weather_data
                st.session_state.pollution_data = pollution_data
                st.session_state.last_weather_update = current_time
            else:
                weather_data = st.session_state.weather_data
                pollution_data = st.session_state.pollution_data
    
    # Display weather widget at the top
    with st.container():
        display_weather_widget(location, weather_data, pollution_data)
    
    # st.markdown("<br>", unsafe_allow_html=True)
    
    # # Header - bright and clear
    # st.markdown("""
    # <div style="padding: 20px 0; margin-bottom: 20px;">
    #     <h1 style="color: #ffffff; text-align: center; font-size: 3rem; margin: 0; text-shadow: none; font-weight: 600;">🌊 SeaSense – AI-powered Ocean Data Assistant</h1>
    # </div>
    # """, unsafe_allow_html=True)
    
    # Compact Left Sidebar
    with st.sidebar:
        # Status on same line
        health = st.session_state.get('backend_health', {"status": "unknown"})
        if health.get("status") == "healthy":
            status_indicator = "🟢 Online"
        elif health.get("status") == "error":
            status_indicator = "🔴 Error"
        else:
            status_indicator = "🟡 Offline"
        
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"**⚙️ Status:** {status_indicator}")
        with col2:
            if st.button("🔄", help="Refresh", key="refresh_status"):
                st.session_state.backend_health = check_backend_health_auto(API_BASE_URL)
                st.rerun()
        
        st.divider()
        
        # Compact Database Statistics
        st.markdown("### 📊 Data")
        
        try:
            response = requests.get(f"{API_BASE_URL}/ingest/status", timeout=5)
            if response.status_code == 200:
                status_data = response.json()
                db_stats = status_data.get("database_stats", {})
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Chunks", db_stats.get("total_chunks", 0))
                with col2:
                    st.metric("Floats", db_stats.get("unique_floats", 0))
                
                if "date_range" in db_stats:
                    date_range = db_stats["date_range"]
                    earliest = date_range.get('earliest', 'N/A')[2:7]  # MM-DD
                    latest = date_range.get('latest', 'N/A')[2:7]
                    st.caption(f"📅 {earliest}~{latest}")
                
                st.caption("🤖 Auto-Fetch ON")
            else:
                st.caption("📊 N/A")
        except:
            st.caption("📊 N/A")
        
        st.divider()
        
        # Compact Upload Section
        st.markdown("### 📥 Upload")
        
        uploaded_files = st.file_uploader(
            "Add Files",
            type=["nc"],
            accept_multiple_files=True,
            label_visibility="collapsed"
        )
        
        if uploaded_files:
            st.caption(f"✓ {len(uploaded_files)} file(s)")
            if st.button("⚡ Add", type="primary", use_container_width=True):
                upload_and_process_files(API_BASE_URL, uploaded_files)
        
        # Compact Advanced options
        with st.expander("⚙️ More"):
            if st.button("🔄 Local Dir", use_container_width=True):
                process_local_files(API_BASE_URL)
            
            if st.button("🚀 Init Auto", use_container_width=True):
                initialize_auto_fetch(API_BASE_URL)
    
    # Main content area - single column
    st.markdown('<br>', unsafe_allow_html=True)
    
    # Backend status banner
    health = st.session_state.get('backend_health', {"status": "unknown"})
    if health.get("status") == "healthy":
        st.success("🟢 Backend: Online")
    elif health.get("status") == "error":
        st.error(f"🔴 Backend: Error - {health.get('message', 'Unknown')}")
    else:
        st.warning("🟡 Backend: Offline - Start backend with `uvicorn app.main:app --reload`")
    
    st.markdown("---")
    
    # Query Input Section
    st.markdown("### 🔍 Ask Your Question")
    
    user_query = st.text_area(
        "Question",
        placeholder="e.g., What is the average temperature at 1000m depth in the Atlantic Ocean?",
        height=80,
        label_visibility="collapsed",
        key="main_query_input"
    )
    
    # Sample Queries - Compact horizontal layout below text box
    st.caption("💭 **Quick Start:** Click a sample query below")
    
    sample_queries = [
        ("🌡️", "WHAT TEMPERATURE DAT...", "What temperature data is available?"),
        ("💧", "SHOW SALINITY PROFIL...", "Show salinity profiles by depth"),
        ("📍", "DISPLAY FLOAT TRAJEC...", "Display float trajectories on a map"),
        ("📊", "COMPARE TEMPERATURE ...", "Compare temperature between floats"),
        ("📅", "WHAT DATA FROM 2023?...", "What data from 2023?"),
    ]
    
    # Create compact horizontal layout for sample queries
    cols = st.columns(len(sample_queries))
    for idx, (icon, label, full_query) in enumerate(sample_queries):
        with cols[idx]:
            if st.button(f"{icon} {label}", use_container_width=True, key=f"sample_{idx}", help=full_query):
                st.session_state.query_input = full_query
                st.session_state.auto_fetch_enabled = True
                process_query(API_BASE_URL, full_query, 16, True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Ask button
    if st.button("🚀 Ask SeaSense", type="primary", use_container_width=False):
        if user_query.strip():
            st.session_state.auto_fetch_enabled = True
            process_query(API_BASE_URL, user_query, 16, True)
        else:
            st.warning("Please enter a question!")
    
    st.markdown("---")
    
    # Error Display Section - Dedicated Text Box
    if st.session_state.get('current_error'):
        error_info = st.session_state.current_error
        
        # Create a prominent error display box
        st.markdown("### ⚠️ Error Console")
        
        # Display error in a text area for easy copying
        error_text = error_info.get('message', 'Unknown error occurred')
        
        if error_info.get('type') == 'error':
            st.error("**Query Processing Failed**")
        else:
            st.warning("**Query Warning**")
        
        # Text area for error details (read-only, but copyable)
        st.text_area(
            "Error Details",
            value=error_text,
            height=200,
            label_visibility="collapsed",
            disabled=False,  # Allow selection and copying
            key="error_display_box"
        )
        
        # Clear error button
        col1, col2, col3 = st.columns([1, 1, 4])
        with col1:
            if st.button("🗑️ Clear", use_container_width=True):
                st.session_state.current_error = None
                st.rerun()
        with col2:
            if st.button("🔄 Retry", use_container_width=True):
                if st.session_state.get('current_query'):
                    process_query(API_BASE_URL, st.session_state.current_query, 16, True)
                    st.rerun()
        
        st.markdown("---")
    
    # Answer Display Section - Tabbed Interface
    if st.session_state.get('show_answer', False) and st.session_state.get('current_result'):
        # Display the query
        st.markdown(f"### ❓ {st.session_state.get('current_query', 'Query')}")
        
        result_type = st.session_state.get('result_type', 'regular')
        result = st.session_state.get('current_result')
        
        # Create tabs for different views
        tab1, tab2, tab3 = st.tabs(["📝 Answer", "📚 Sources", "📊 Visualization"])
        
        with tab1:
            # Main answer display
            if result_type == 'smart_fetch':
                display_answer_tab_smart_fetch(result)
            else:
                display_answer_tab_regular(result)
        
        with tab2:
            # Sources display
            if result_type == 'smart_fetch':
                display_sources_tab_smart_fetch(result)
            else:
                display_sources_tab_regular(result)
        
        with tab3:
            # Visualization display
            if result_type == 'smart_fetch':
                display_viz_tab_smart_fetch(result, API_BASE_URL)
            else:
                display_viz_tab_regular(result)
    
    else:
        # Empty state with helpful message
        st.markdown("---")
        st.info("👋 **Ready to explore ocean data!**\n\nAsk a question above or click a sample query to get started. Your answer will appear here with organized tabs for easy navigation.")
        
        # Show some helpful tips
        with st.expander("💡 Tips for better queries"):
            st.markdown("""
            **Be specific:**
            - Include location (e.g., "Atlantic Ocean", "Pacific")
            - Mention depth range (e.g., "at 1000m", "surface")
            - Add time period (e.g., "in 2023", "recent data")
            
            **Examples:**
            - ✅ "Show temperature profiles in the Atlantic Ocean at 1000m depth"
            - ✅ "What is the salinity trend in 2023 for Pacific floats?"
            - ❌ "Show data" (too vague)
            """)


# ============================================================================
# LEGACY FUNCTIONS - Now handled automatically in sidebar
# ============================================================================
# The following functions are kept for backward compatibility but are no longer
# used in the main UI flow. Health checks and data status are now shown 
# automatically in the sidebar.
# ============================================================================

def check_system_health(api_url: str):
    """[DEPRECATED] Check system health and display status - Now automatic in sidebar"""
    try:
        response = requests.get(f"{api_url.replace('/api/v1', '')}/health", timeout=10)
        
        if response.status_code == 200:
            health_data = response.json()
            st.success("✅ System is healthy!")
            
            with st.expander("Health Details"):
                st.json(health_data)
        else:
            st.error(f"❌ Health check failed: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        st.error(f"❌ Cannot connect to backend: {str(e)}")


def show_data_status(api_url: str):
    """[DEPRECATED] Display data ingestion status - Now shown inline in sidebar"""
    try:
        response = requests.get(f"{api_url}/ingest/status", timeout=10)
        
        if response.status_code == 200:
            status_data = response.json()
            
            st.subheader("📊 Data Status")
            
            db_stats = status_data.get("database_stats", {})
            
            # Display key metrics
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Chunks", db_stats.get("total_chunks", 0))
            
            with col2:
                st.metric("Unique Floats", db_stats.get("unique_floats", 0))
            
            with col3:
                st.metric("Raw Files", status_data.get("raw_files_available", 0))
            
            # Show date range if available
            if "date_range" in db_stats:
                date_range = db_stats["date_range"]
                st.info(f"📅 Data range: {date_range.get('earliest', 'N/A')} to {date_range.get('latest', 'N/A')}")
            
            # Show raw files if available
            if status_data.get("raw_files"):
                with st.expander("Raw Files Available"):
                    files_df = pd.DataFrame(status_data["raw_files"])
                    st.dataframe(files_df)
        else:
            st.error(f"Failed to get data status: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        st.error(f"Error getting data status: {str(e)}")


def upload_and_process_files(api_url: str, uploaded_files):
    """Upload and process Argo files - adds to existing embeddings"""
    
    with st.spinner("⏳ Processing and integrating new data into knowledge base..."):
        try:
            files_data = []
            for uploaded_file in uploaded_files:
                files_data.append(("files", (uploaded_file.name, uploaded_file.getvalue(), "application/octet-stream")))
            
            response = requests.post(
                f"{api_url}/ingest/upload",
                files=files_data,
                timeout=300  # 5 minutes timeout for processing
            )
            
            if response.status_code == 200:
                result = response.json()
                
                st.success(f"✅ Successfully integrated {result['total_files']} file(s) into knowledge base!")
                st.info(f"📦 Added {result['total_chunks']} new data chunks to existing embeddings")
                st.info(f"⏱️ Processing time: {result['processing_time']:.2f}s")
                
                # Encourage testing with new data
                st.info("🚀 **Next Step:** Your new data is now available for querying!")
                
                if result.get('errors'):
                    with st.expander("⚠️ Processing Warnings"):
                        for error in result['errors']:
                            st.warning(error)
            else:
                st.error(f"❌ Upload failed: {response.status_code}")
                if response.text:
                    st.error(response.text)
                    
        except requests.exceptions.RequestException as e:
            st.error(f"❌ Network error: {str(e)}")


def process_local_files(api_url: str):
    """Process local Argo files and add to knowledge base"""
    
    with st.spinner("⏳ Processing local files and updating embeddings..."):
        try:
            response = requests.post(
                f"{api_url}/ingest/local",
                timeout=300  # 5 minutes timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                
                st.success(f"✅ Successfully integrated {result['total_files']} local file(s)!")
                st.info(f"📦 Added {result['total_chunks']} data chunks to knowledge base")
                st.info(f"⏱️ Processing time: {result['processing_time']:.2f}s")
                
                if result.get('errors'):
                    with st.expander("⚠️ Processing Warnings"):
                        for error in result['errors']:
                            st.warning(error)
            else:
                error_detail = response.json().get('detail', 'Unknown error') if response.text else 'Unknown error'
                st.error(f"❌ Processing failed: {error_detail}")
                
        except requests.exceptions.RequestException as e:
            st.error(f"❌ Processing error: {str(e)}")


def process_query(api_url: str, query: str, max_results: int, include_viz: bool):
    """Process user query with automatic smart-fetch and display results"""
    
    # Clear previous errors
    st.session_state.current_error = None
    
    # Store query in session state to display in answer section
    st.session_state.current_query = query
    st.session_state.show_answer = True
    
    # Add to query history (keep last 10)
    if 'query_history' not in st.session_state:
        st.session_state.query_history = []
    if query not in st.session_state.query_history:
        st.session_state.query_history.append(query)
        if len(st.session_state.query_history) > 10:
            st.session_state.query_history.pop(0)
    
    # Auto-fetch is always enabled (check if we need to fetch external data)
    auto_fetch_enabled = st.session_state.get('auto_fetch_enabled', True)
    
    # Try smart fetch first (will automatically fetch from Argo if needed)
    if auto_fetch_enabled:
        smart_fetch_result = try_smart_fetch(api_url, query, max_results)
        if smart_fetch_result:
            st.session_state.current_result = smart_fetch_result
            st.session_state.result_type = 'smart_fetch'
            return
    
    # Fallback to regular query with local data
    with st.spinner("🧠 Analyzing query with local knowledge base..."):
        try:
            payload = {
                "query": query,
                "max_results": max_results,
                "include_visualization": include_viz
            }
            
            response = requests.post(
                f"{api_url}/query",
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                st.session_state.current_result = result
                st.session_state.result_type = 'regular'
                st.session_state.current_error = None
            
            elif response.status_code == 404:
                error_msg = "🔍 **No matching data found in local knowledge base**\n\n💡 **Suggestions:**\n- Try rephrasing your query with different terms\n- Use broader keywords like 'temperature', 'salinity', 'pressure'\n- Add specific locations or date ranges\n- Check if auto-fetch is working to retrieve external data"
                st.session_state.current_error = {"type": "warning", "message": error_msg}
            
            elif response.status_code == 401:
                # OpenAI API key error
                try:
                    error_data = response.json()
                    error_detail = error_data.get('detail', str(error_data))
                except:
                    error_detail = response.text
                
                error_msg = f"❌ **OpenAI API Error (401)**\n\n**Error Details:**\n{error_detail}\n\n💡 **Solution:**\n1. Get a valid API key from https://platform.openai.com/account/api-keys\n2. Update it in the left sidebar under '🔑 API Config'\n3. Click 💾 Save\n4. Restart the backend server"
                st.session_state.current_error = {"type": "error", "message": error_msg}
            
            else:
                error_detail = response.json().get('detail', 'Unknown error') if response.text else 'Unknown error'
                error_msg = f"❌ **Query Failed**\n\n**Error Code:** {response.status_code}\n**Details:** {error_detail}"
                st.session_state.current_error = {"type": "error", "message": error_msg}
                
        except requests.exceptions.RequestException as e:
            error_msg = f"❌ **Network Error**\n\n**Details:** {str(e)}\n\n💡 **Check:**\n- Backend server is running\n- Network connection is stable"
            st.session_state.current_error = {"type": "error", "message": error_msg}


def create_visualization(api_url: str, viz_query: str, plot_type: str):
    """Create a visualization based on user input"""
    
    with st.spinner("Creating visualization..."):
        try:
            payload = {
                "query": viz_query,
                "plot_type": plot_type,
                "title": f"{plot_type.replace('_', ' ').title()} - {viz_query}"
            }
            
            response = requests.post(
                f"{api_url}/visualize",
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                
                st.success("✅ Visualization created!")
                
                plot_url = result.get("plot_url")
                if plot_url:
                    # Display the plot URL
                    full_url = plot_url if plot_url.startswith('http') else f"http://localhost:8000{plot_url}"
                    st.markdown(f"[📊 View Visualization]({full_url})")
                    
                    # Try to display the plot directly if it's an image
                    if plot_url.endswith(('.png', '.jpg', '.jpeg')):
                        try:
                            st.image(full_url, caption=f"{plot_type} visualization")
                        except:
                            st.info("Click the link above to view the visualization")
                
                # Display data summary
                data_summary = result.get("data_summary", {})
                if data_summary:
                    with st.expander("📊 Data Summary"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.metric("Total Points", data_summary.get("total_points", 0))
                            st.metric("Unique Floats", data_summary.get("unique_floats", 0))
                        
                        with col2:
                            metrics = data_summary.get("metrics_available", [])
                            if metrics:
                                st.write("**Available Metrics:**")
                                st.write(", ".join(metrics))
            
            else:
                error_detail = response.json().get('detail', 'Unknown error') if response.text else 'Unknown error'
                st.error(f"Visualization failed: {error_detail}")
                
        except requests.exceptions.RequestException as e:
            st.error(f"Visualization error: {str(e)}")


def show_database_info():
    """Show information about the current database"""
    try:
        response = requests.get(f"{API_BASE_URL}/database-info")
        
        if response.status_code == 200:
            info = response.json()
            
            st.subheader("🗄️ Database Information")
            
            db_stats = info.get("database_stats", {})
            
            # Key metrics
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Chunks", db_stats.get("total_chunks", 0))
            
            with col2:
                st.metric("Unique Floats", db_stats.get("unique_floats", 0))
            
            with col3:
                embedding_dim = db_stats.get("embedding_dimension", 0)
                st.metric("Embedding Dimension", embedding_dim)
            
            # Available parameters and regions
            col1, col2 = st.columns(2)
            
            with col1:
                params = info.get("available_parameters", [])
                if params:
                    st.write("**Available Parameters:**")
                    for param in params:
                        st.write(f"• {param}")
            
            with col2:
                regions = info.get("available_regions", [])
                if regions:
                    st.write("**Available Regions:**")
                    for region in regions:
                        st.write(f"• {region}")
            
            # Sample data
            if info.get("sample_data"):
                with st.expander("📋 Sample Data"):
                    for i, sample in enumerate(info["sample_data"], 1):
                        st.markdown(f"**Sample {i}:**")
                        st.write(sample.get("text_preview", ""))
                        st.caption(f"Float: {sample.get('float_id', 'Unknown')} | {sample.get('date_range', 'Unknown dates')}")
                        st.divider()
        
        else:
            st.error("Failed to get database information")
            
    except requests.exceptions.RequestException as e:
        st.error(f"Error getting database info: {str(e)}")


def try_smart_fetch(api_url: str, query: str, max_results: int):
    """Try to smart fetch relevant data for the query - with enhanced user messaging"""
    try:
        # First check if the auto-fetch system is ready
        with st.spinner("🤖 Checking data availability..."):
            status_response = requests.get(
                f"{api_url}/auto-fetch/status",
                timeout=10
            )
            
            if status_response.status_code == 200:
                status_data = status_response.json()
                if not status_data.get("system_ready", False):
                    st.info("⚙️ Auto-fetch system is initializing. This happens once on first use (2-3 minutes).")
                    return None
                
                if status_data.get("index_needs_update", False):
                    st.info("🔄 Updating Argo data index in background...")
        
        with st.spinner("🔍 Searching local knowledge base..."):
            # Check if data might be needed (increased timeout for index initialization)
            preview_response = requests.post(
                f"{api_url}/auto-fetch/preview",
                params={"query": query, "max_results": 5},
                timeout=180  # Increased to 3 minutes for first-time index download
            )
            
            if preview_response.status_code == 200:
                preview_data = preview_response.json()
                
                if preview_data["success"] and len(preview_data["files"]) > 0:
                    # Inform user about external data fetch
                    st.info(f"🌊 **Relevant data found in Argo Global Database**\n"
                           f"Found {preview_data['total_found']} relevant oceanographic profiles. "
                           f"Fetching and processing data...\n\n"
                           f"⏳ *This may take 30-60 seconds as data is downloaded and integrated from external sources.*")
                    
                    # Proceed with smart fetch (increased timeout for download + processing)
                    with st.spinner("🌍 Downloading data from Argo Global Database..."):
                        smart_response = requests.post(
                            f"{api_url}/auto-fetch/smart-fetch",
                            params={"user_query": query, "max_files": min(max_results, 5)},
                            timeout=300  # Increased to 5 minutes for download + processing
                        )
                    
                    if smart_response.status_code == 200:
                        st.success("✅ External data successfully integrated! Generating answer...")
                        return smart_response.json()
        
        return None
        
    except requests.exceptions.ReadTimeout:
        error_msg = "⏱️ **Request Timeout**\n\n💡 **What happened:** The external data fetch took longer than expected (>5 minutes). This can happen with large datasets or slow network connections.\n\n⚙️ **Solutions:**\n1. Try a more specific query (e.g., add location or date range)\n2. Use manual file upload for specific data\n3. Check your internet connection and try again"
        st.session_state.current_error = {"type": "warning", "message": error_msg}
        return None
        
    except requests.exceptions.ConnectionError:
        error_msg = "🔌 **Backend Connection Lost**\n\nCannot connect to SeaSense backend server. Please ensure the backend is running.\n\nCommand:\nuvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
        st.session_state.current_error = {"type": "error", "message": error_msg}
        return None
        
    except Exception as e:
        error_msg = f"⚠️ **Auto-fetch Issue**\n\n{str(e)}\n\n💡 Continuing with locally available data..."
        st.session_state.current_error = {"type": "warning", "message": error_msg}
        return None


def display_answer_section_smart_fetch(smart_result, api_url):
    """Display smart fetch results in the answer section"""
    
    if not smart_result.get("success"):
        st.warning("Auto-fetch completed but no relevant data was found.")
        return
    
    # Show fetch summary
    fetch_info = smart_result.get("fetch_result", {})
    st.success(f"🎉 Auto-fetched {fetch_info.get('files_downloaded', 0)} files covering {len(fetch_info.get('regions_covered', []))} regions")
    
    # Show regions covered
    if fetch_info.get("regions_covered"):
        regions_text = ", ".join([region.replace('_', ' ').title() for region in fetch_info["regions_covered"]])
        st.info(f"📍 **Regions covered:** {regions_text}")
    
    # Show processing results
    processing = smart_result.get("processing_results", [])
    if processing:
        with st.expander(f"📊 Processing Details ({len(processing)} files)"):
            for result in processing:
                file_name = result['file'].split('/')[-1] if '/' in result['file'] else result['file'].split('\\')[-1]
                st.write(f"✅ **{file_name}** - {result['chunks_created']} data chunks from {result['region'].replace('_', ' ').title()}")
    
    # Show AI response if available
    ai_response = smart_result.get("ai_response")
    if ai_response:
        st.markdown("### 📝 Answer")
        
        # Handle different response formats
        if isinstance(ai_response, str):
            # If ai_response is a string, try to parse it as JSON
            try:
                import json
                ai_response = json.loads(ai_response)
            except json.JSONDecodeError:
                # If parsing fails, treat as plain text
                st.write(ai_response)
                return
        
        # Main AI answer
        answer = ai_response.get("answer", "No answer generated")
        
        # Clean up the answer if it contains JSON artifacts
        if isinstance(answer, str) and answer.startswith('{ "'):
            # This looks like raw JSON, extract just the answer part
            try:
                import json
                parsed = json.loads(answer)
                answer = parsed.get("answer", answer)
            except:
                pass
        
        st.write(answer)
        
        # Show sources used
        sources = ai_response.get("sources", [])
        if sources:
            with st.expander(f"📚 Data Sources Used ({len(sources)})"):
                for i, source in enumerate(sources, 1):
                    st.markdown(f"**Source {i}:**")
                    
                    # Handle different source formats
                    if isinstance(source, dict):
                        # Dictionary format
                        content = source.get("content", source.get("text", "No content available"))
                        st.write(content[:300] + "..." if len(content) > 300 else content)
                        
                        metadata = source.get("metadata", {})
                        if metadata:
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                if metadata.get("float_id"):
                                    st.caption(f"**Float:** {metadata['float_id']}")
                            with col2:
                                if metadata.get("region"):
                                    st.caption(f"**Region:** {metadata['region'].replace('_', ' ').title()}")
                            with col3:
                                if metadata.get("start_date"):
                                    st.caption(f"**Date:** {metadata['start_date']}")
                    
                    elif isinstance(source, str):
                        # String format
                        st.write(source[:300] + "..." if len(source) > 300 else source)
                    
                    else:
                        # Unknown format
                        st.write(f"Source data: {str(source)[:300]}...")
        
        # Show visualizations if available
        visualizations = ai_response.get("visualizations", [])
        if visualizations:
            st.markdown("### 📊 Visualizations")
            for viz_url in visualizations:
                if viz_url.startswith("http"):
                    st.image(viz_url)
                elif viz_url.startswith("/static/plots/") or viz_url.startswith("static/plots/"):
                    # Convert relative path to full URL
                    full_url = f"{api_url.replace('/api/v1', '')}/{viz_url.lstrip('/')}"
                    st.image(full_url, caption="Generated Visualization")
                else:
                    # Try to display as local file path
                    try:
                        # Check if it's a local file path
                        import os
                        if os.path.exists(viz_url):
                            st.image(viz_url, caption="Generated Visualization")
                        else:
                            st.write(f"Visualization file: {viz_url}")
                    except:
                        st.write(f"Visualization: {viz_url}")
        
        # Show suggestions if available
        suggestions = ai_response.get("suggestions", [])
        if suggestions:
            st.markdown("### 💡 Related Questions")
            for suggestion in suggestions:
                st.write(f"• {suggestion}")
    
    # Fallback: Show raw query results if no AI response
    elif smart_result.get("query_results"):
        query_results = smart_result.get("query_results")
        if query_results and query_results.get("results"):
            st.markdown("### 📊 Analysis Results")
            
            for i, result in enumerate(query_results["results"], 1):
                with st.expander(f"Result {i} (Similarity: {result.get('similarity_score', 0):.3f})"):
                    st.write(result.get("text", "No text available"))
                    
                    if result.get("metadata"):
                        metadata = result["metadata"]
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            if metadata.get("float_id"):
                                st.caption(f"**Float:** {metadata['float_id']}")
                        
                        with col2:
                            if metadata.get("region"):
                                st.caption(f"**Region:** {metadata['region'].replace('_', ' ').title()}")
                        
                        with col3:
                            if metadata.get("start_date"):
                                st.caption(f"**Date:** {metadata['start_date']}")
        
        else:
            st.info("✨ Data has been fetched and processed! You can now ask more specific questions about this data.")
    
    else:
        st.info("✨ Data has been fetched and processed! You can now ask more specific questions about this data.")


def display_answer_section_regular(result):
    """Display regular query results in the answer section"""
    
    # Display answer
    st.markdown("### 📝 Answer")
    st.write(result.get("answer", "No answer provided"))
    
    # Display sources
    if result.get("sources"):
        with st.expander(f"📚 Data Sources ({len(result['sources'])} items)"):
            for i, source in enumerate(result["sources"], 1):
                st.markdown(f"**Source {i}: Float {source.get('float_id', 'Unknown')}**")
                st.write(source.get("text", "")[:300] + "...")
                
                if source.get("start_date"):
                    st.caption(f"Date: {source['start_date']}")
                
                if source.get("similarity_score"):
                    st.caption(f"Relevance: {source['similarity_score']:.3f}")
                
                st.divider()
    
    # Display visualizations if available
    if result.get("visualizations"):
        st.markdown("### 📊 Visualizations")
        for viz_url in result["visualizations"]:
            # Construct full URL to the backend
            full_url = f"http://localhost:8000{viz_url}" if not viz_url.startswith('http') else viz_url
            st.markdown(f"[📈 View Plot]({full_url})")
            
            # Try to display the image directly
            try:
                st.image(full_url, caption="Generated Visualization", use_column_width=True)
            except Exception as e:
                st.error(f"Could not display image: {e}")
                st.write(f"Image URL: {full_url}")
    
    # Display suggestions
    if result.get("suggestions"):
        st.markdown("### 💡 Related Questions")
        for suggestion in result["suggestions"]:
            st.write(f"• {suggestion}")
    
    # Display metadata
    metadata = result.get("metadata", {})
    if metadata:
        with st.expander("ℹ️ Query Metadata"):
            st.metric("Chunks Retrieved", metadata.get("chunks_retrieved", 0))
            st.metric("Tokens Used", metadata.get("tokens_used", 0))
            st.write(f"**Model:** {metadata.get('model_used', 'Unknown')}")
            st.write(f"**Cached:** {'Yes' if metadata.get('cached') else 'No'}")
            
            if metadata.get("query_intent"):
                intent = metadata["query_intent"]
                st.write(f"**Intent:** {intent.get('intent', 'Unknown')}")


def display_smart_fetch_results(smart_result, original_query, api_url):
    """Display results from smart fetch operation"""
    
    if not smart_result.get("success"):
        st.warning("Auto-fetch completed but no relevant data was found.")
        return
    
    # Show fetch summary
    fetch_info = smart_result.get("fetch_result", {})
    st.success(f"🎉 Auto-fetched {fetch_info.get('files_downloaded', 0)} files covering {len(fetch_info.get('regions_covered', []))} regions")
    
    # Show regions covered
    if fetch_info.get("regions_covered"):
        regions_text = ", ".join([region.replace('_', ' ').title() for region in fetch_info["regions_covered"]])
        st.info(f"📍 **Regions covered:** {regions_text}")
    
    # Show processing results
    processing = smart_result.get("processing_results", [])
    if processing:
        with st.expander(f"📊 Processing Details ({len(processing)} files)"):
            for result in processing:
                file_name = result['file'].split('/')[-1] if '/' in result['file'] else result['file'].split('\\')[-1]
                st.write(f"✅ **{file_name}** - {result['chunks_created']} data chunks from {result['region'].replace('_', ' ').title()}")
    
    # Show AI response if available
    ai_response = smart_result.get("ai_response")
    if ai_response:
        st.markdown("### 🤖 SeaSense - The Ocean, Explained")
        
        # Handle different response formats
        if isinstance(ai_response, str):
            # If ai_response is a string, try to parse it as JSON
            try:
                import json
                ai_response = json.loads(ai_response)
            except json.JSONDecodeError:
                # If parsing fails, treat as plain text
                st.markdown("#### 📝 Answer")
                st.write(ai_response)
                return
        
        # Main AI answer
        st.markdown("#### 📝 Answer")
        answer = ai_response.get("answer", "No answer generated")
        
        # Clean up the answer if it contains JSON artifacts
        if isinstance(answer, str) and answer.startswith('{ "'):
            # This looks like raw JSON, extract just the answer part
            try:
                import json
                parsed = json.loads(answer)
                answer = parsed.get("answer", answer)
            except:
                pass
        
        st.write(answer)
        
        # Show sources used
        sources = ai_response.get("sources", [])
        if sources:
            with st.expander(f"📚 Data Sources Used ({len(sources)})"):
                for i, source in enumerate(sources, 1):
                    st.markdown(f"**Source {i}:**")
                    
                    # Handle different source formats
                    if isinstance(source, dict):
                        # Dictionary format
                        content = source.get("content", source.get("text", "No content available"))
                        st.write(content[:300] + "..." if len(content) > 300 else content)
                        
                        metadata = source.get("metadata", {})
                        if metadata:
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                if metadata.get("float_id"):
                                    st.caption(f"**Float:** {metadata['float_id']}")
                            with col2:
                                if metadata.get("region"):
                                    st.caption(f"**Region:** {metadata['region'].replace('_', ' ').title()}")
                            with col3:
                                if metadata.get("start_date"):
                                    st.caption(f"**Date:** {metadata['start_date']}")
                    
                    elif isinstance(source, str):
                        # String format
                        st.write(source[:300] + "..." if len(source) > 300 else source)
                    
                    else:
                        # Unknown format
                        st.write(f"Source data: {str(source)[:300]}...")
        
        # Show visualizations if available
        visualizations = ai_response.get("visualizations", [])
        if visualizations:
            st.markdown("#### 📊 Visualizations")
            for viz_url in visualizations:
                if viz_url.startswith("http"):
                    st.image(viz_url)
                elif viz_url.startswith("/static/plots/") or viz_url.startswith("static/plots/"):
                    # Convert relative path to full URL
                    full_url = f"{api_url.replace('/api/v1', '')}/{viz_url.lstrip('/')}"
                    st.image(full_url, caption="Generated Visualization")
                else:
                    # Try to display as local file path
                    try:
                        # Check if it's a local file path
                        import os
                        if os.path.exists(viz_url):
                            st.image(viz_url, caption="Generated Visualization")
                        else:
                            st.write(f"Visualization file: {viz_url}")
                    except:
                        st.write(f"Visualization: {viz_url}")
        
        # Show suggestions if available
        suggestions = ai_response.get("suggestions", [])
        if suggestions:
            st.markdown("#### 💡 Related Questions")
            for suggestion in suggestions:
                st.write(f"• {suggestion}")
    
    # Fallback: Show raw query results if no AI response
    elif smart_result.get("query_results"):
        query_results = smart_result.get("query_results")
        if query_results and query_results.get("results"):
            st.markdown("### 🤖 Analysis Results")
            
            for i, result in enumerate(query_results["results"], 1):
                with st.expander(f"Result {i} (Similarity: {result.get('similarity_score', 0):.3f})"):
                    st.write(result.get("text", "No text available"))
                    
                    if result.get("metadata"):
                        metadata = result["metadata"]
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            if metadata.get("float_id"):
                                st.caption(f"**Float:** {metadata['float_id']}")
                        
                        with col2:
                            if metadata.get("region"):
                                st.caption(f"**Region:** {metadata['region'].replace('_', ' ').title()}")
                        
                        with col3:
                            if metadata.get("start_date"):
                                st.caption(f"**Date:** {metadata['start_date']}")
        
        else:
            st.info("✨ Data has been fetched and processed! You can now ask more specific questions about this data.")
    
    else:
        st.info("✨ Data has been fetched and processed! You can now ask more specific questions about this data.")


def initialize_auto_fetch(api_url: str):
    """Initialize the auto-fetch system (first-time setup)"""
    with st.spinner("🚀 Initializing auto-fetch system...\n\n📊 This downloads the Argo Global Profile Index (~3M profiles) and may take 2-3 minutes."):
        try:
            response = requests.post(
                f"{api_url}/auto-fetch/initialize",
                timeout=300  # 5 minutes for initialization
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("success"):
                    st.success("✅ Auto-fetch system initialized successfully!")
                    st.info(f"🌍 **Supported regions:** {', '.join(result.get('supported_regions', []))}")
                    st.info("🚀 You can now query any oceanographic data - the system will automatically fetch relevant profiles from Argo!")
                else:
                    st.error(f"❌ Initialization failed: {result.get('error', 'Unknown error')}")
            else:
                st.error(f"❌ Initialization request failed: HTTP {response.status_code}")
                
        except requests.exceptions.Timeout:
            st.warning("⏱️ **Initialization is taking longer than expected**")
            st.info("💡 The system may still be working in the background. Check status in a few minutes.")
            
        except Exception as e:
            st.error(f"❌ Initialization error: {str(e)}")


def check_auto_fetch_status(api_url: str):
    """Check the status of the auto-fetch system"""
    try:
        response = requests.get(
            f"{api_url}/auto-fetch/status",
            timeout=10
        )
        
        if response.status_code == 200:
            status = response.json()
            
            if status.get("system_ready"):
                st.success("✅ Auto-fetch system is operational!")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.caption(f"💾 Cache: {status.get('cache_location', 'Unknown')}")
                    st.caption(f"📊 Max files/query: {status.get('max_files_per_query', 'Unknown')}")
                
                with col2:
                    index_status = "🔄 Needs update" if status.get("index_needs_update") else "✅ Up to date"
                    st.caption(f"📝 Index: {index_status}")
                    st.caption(f"⏱️ Cache TTL: {status.get('cache_hours', 'Unknown')}h")
                
                if status.get("supported_regions"):
                    regions = ', '.join([r.replace('_', ' ').title() for r in status['supported_regions']])
                    st.info(f"🌍 **Regions:** {regions}")
                    
            else:
                st.warning("⚠️ Auto-fetch system is not ready")
                if status.get("error"):
                    st.error(f"Error: {status['error']}")
                st.info("💡 **Action:** Click 'Initialize Auto-Fetch System' in Advanced Options")
                    
        else:
            st.error(f"❌ Status check failed: HTTP {response.status_code}")
            
    except Exception as e:
        st.error(f"❌ Status check error: {str(e)}")


# ============================================================================
# TAB DISPLAY HELPER FUNCTIONS - For optimized 2-column layout
# ============================================================================

def display_answer_tab_smart_fetch(result):
    """Display answer in Answer tab for smart fetch results"""
    ai_response = result.get("ai_response")
    if ai_response and isinstance(ai_response, dict):
        answer = ai_response.get("answer", "No answer generated")
        st.markdown(answer)
        
        # Show fetch info
        fetch_info = result.get("fetch_result", {})
        if fetch_info:
            st.info(f"📊 Auto-fetched {fetch_info.get('files_downloaded', 0)} files from Argo")
    else:
        st.write("Query processed successfully. Check Sources tab for detailed information.")


def display_answer_tab_regular(result):
    """Display answer in Answer tab for regular results"""
    answer = result.get("answer", "No answer provided")
    st.markdown(answer)
    
    # Show metadata if available
    metadata = result.get("metadata", {})
    if metadata:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Chunks", metadata.get("chunks_retrieved", 0))
        with col2:
            st.metric("Tokens", metadata.get("tokens_used", 0))
        with col3:
            cached = "✅" if metadata.get("cached") else "❌"
            st.metric("Cached", cached)


def display_sources_tab_smart_fetch(result):
    """Display sources in Sources tab for smart fetch results"""
    ai_response = result.get("ai_response", {})
    sources = ai_response.get("sources", []) if isinstance(ai_response, dict) else []
    
    if sources:
        st.markdown(f"### 📚 {len(sources)} Data Sources")
        for i, source in enumerate(sources, 1):
            with st.expander(f"Source {i}"):
                if isinstance(source, dict):
                    content = source.get("content", source.get("text", "No content"))
                    st.write(content[:500] + "..." if len(content) > 500 else content)
                    
                    metadata = source.get("metadata", {})
                    if metadata:
                        col1, col2 = st.columns(2)
                        with col1:
                            st.caption(f"**Float:** {metadata.get('float_id', 'N/A')}")
                        with col2:
                            st.caption(f"**Date:** {metadata.get('start_date', 'N/A')}")
                elif isinstance(source, str):
                    st.write(source[:500] + "..." if len(source) > 500 else source)
    else:
        st.info("No sources available")


def display_sources_tab_regular(result):
    """Display sources in Sources tab for regular results"""
    sources = result.get("sources", [])
    
    if sources:
        st.markdown(f"### 📚 {len(sources)} Data Sources")
        for i, source in enumerate(sources, 1):
            with st.expander(f"Source {i} - Float {source.get('float_id', 'Unknown')}"):
                st.write(source.get("text", "")[:500] + "...")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.caption(f"**Date:** {source.get('start_date', 'N/A')}")
                with col2:
                    st.caption(f"**Relevance:** {source.get('similarity_score', 0):.3f}")
    else:
        st.info("No sources available")


def display_viz_tab_smart_fetch(result, api_url):
    """Display visualizations in Visualization tab for smart fetch results"""
    ai_response = result.get("ai_response", {})
    visualizations = ai_response.get("visualizations", []) if isinstance(ai_response, dict) else []
    
    if visualizations:
        for viz_url in visualizations:
            try:
                if viz_url.startswith("http"):
                    st.image(viz_url, use_column_width=True)
                elif viz_url.startswith("/static") or viz_url.startswith("static"):
                    full_url = f"{api_url.replace('/api/v1', '')}/{viz_url.lstrip('/')}"
                    st.image(full_url, use_column_width=True)
                else:
                    st.write(f"Visualization: {viz_url}")
            except Exception as e:
                st.error(f"Could not display visualization: {e}")
    else:
        st.info("🎨 No visualizations available for this query")
        st.caption("Try asking for specific plots like 'Show temperature depth profile' or 'Plot float trajectories on a map'")


def display_viz_tab_regular(result):
    """Display visualizations in Visualization tab for regular results"""
    visualizations = result.get("visualizations", [])
    
    if visualizations:
        for viz_url in visualizations:
            try:
                full_url = f"http://localhost:8000{viz_url}" if not viz_url.startswith('http') else viz_url
                st.image(full_url, use_column_width=True)
            except Exception as e:
                st.error(f"Could not display visualization: {e}")
    else:
        st.info("🎨 No visualizations available for this query")
        st.caption("Enable visualizations when asking your question to generate charts and plots")


if __name__ == "__main__":
    main()