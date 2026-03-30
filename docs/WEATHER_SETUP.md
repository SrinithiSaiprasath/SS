# Weather Widget Setup Guide

## Getting Your Free OpenWeatherMap API Key

1. **Sign Up for OpenWeatherMap**
   - Go to: https://openweathermap.org/api
   - Click "Sign Up" (top right)
   - Create a free account

2. **Generate API Key**
   - After signing in, go to: https://home.openweathermap.org/api_keys
   - Your default API key will be shown
   - Copy the API key

3. **Add API Key to SeaSense**
   - Open: `SeaSense/frontend/SeaSense_app.py`
   - Find line: `WEATHER_API_KEY = "YOUR_OPENWEATHERMAP_API_KEY"`
   - Replace with: `WEATHER_API_KEY = "your_actual_api_key_here"`

4. **Verify It Works**
   - The API key may take 10-15 minutes to activate
   - Restart your Streamlit app
   - You should see live weather data on your dashboard!

## Features Enabled

With the weather API key, you get:
- ☀️ Real-time weather conditions
- 🌡️ Temperature & feels-like temperature
- 💧 Humidity levels
- 🌪️ Wind speed
- 🌅 Sunrise time
- 🌇 Sunset time
- 🍃 Air Quality Index (AQI)
- 📍 Auto-detected location

## Without API Key

The app will still work without an API key, showing:
- Current time and date
- Your location
- Basic SeaSense branding

## Free Tier Limits

- 60 calls/minute
- 1,000,000 calls/month
- More than enough for personal use!
