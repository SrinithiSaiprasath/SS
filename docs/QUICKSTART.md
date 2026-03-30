# 🌊 SeaSense - Quick Start Guide

## What's New? 🎉

Your SeaSense frontend now has an **AWESOME** live dashboard featuring:

### ✨ Features
- 🌍 **Stunning Earth Background** - Space-themed UI with glass morphism effects
- 📍 **Auto-Detected Location** - Automatically finds your current city/country
- 🕐 **Live Clock** - Real-time date and time display
- ☀️ **Weather Widget** - Live weather conditions with animated icons
- 🌡️ **Environmental Metrics**:
  - Current temperature & feels-like temp
  - Humidity levels
  - Wind speed
  - Atmospheric pressure
  - Sunrise & sunset times
  - Air Quality Index (AQI)

### 🚀 How to Run

#### Step 1: Install Dependencies
```powershell
cd "C:\Users\srisai\OneDrive - ASSA ABLOY Group\Desktop\FYP"
pip install geopy
```

#### Step 2: Get Weather API Key (Optional but Recommended)
1. Go to https://openweathermap.org/api
2. Sign up for a free account
3. Get your API key from https://home.openweathermap.org/api_keys
4. Open `SeaSense\SeaSense\frontend\SeaSense_app.py`
5. Replace line 24: `WEATHER_API_KEY = "your_api_key_here"`

See [WEATHER_SETUP.md](WEATHER_SETUP.md) for detailed instructions.

#### Step 3: Start Backend
```powershell
cd "C:\Users\srisai\OneDrive - ASSA ABLOY Group\Desktop\FYP\SeaSense\SeaSense"
uvicorn app.main:app --reload
```

#### Step 4: Start Frontend (New Terminal)
```powershell
cd "C:\Users\srisai\OneDrive - ASSA ABLOY Group\Desktop\FYP\SeaSense\SeaSense"
streamlit run frontend\SeaSense_app.py
```

#### Step 5: Open Browser
- Frontend: http://localhost:8501
- Backend API: http://localhost:8000/docs

---

## 🎨 Design Features

### Visual Elements
- **Glass Morphism**: Frosted glass effect on all cards
- **Gradient Backgrounds**: Beautiful color transitions
- **Live Updates**: Weather updates automatically
- **Responsive Design**: Works on all screen sizes
- **Smooth Animations**: Hover effects and transitions

### Color Scheme
- Deep space blues and purples
- Earth-inspired imagery
- High-contrast text for readability
- Glowing accent colors

---

## 📱 Without Weather API

Even without the weather API key, you'll still get:
- ✅ Beautiful Earth background
- ✅ Your location (city/country)
- ✅ Live clock
- ✅ All SeaSense AI features
- ✅ Glass morphism UI design

With the API key, you unlock:
- ⭐ Live weather conditions
- ⭐ Temperature readings
- ⭐ Environmental metrics
- ⭐ Air quality index

---

## 🎯 Pro Tips

1. **Best Experience**: Get the free weather API key for full features
2. **Refresh**: The weather updates every time you reload the page
3. **Dark Mode**: The design is optimized for dark/space theme
4. **Performance**: Uses IP-based location (no GPS needed)

---

## 🐛 Troubleshooting

**Q: I see "Unknown" for location?**
A: Check your internet connection. The app uses IP geolocation.

**Q: Weather not showing?**
A: Make sure you added your OpenWeatherMap API key correctly. Wait 10-15 mins for new keys to activate.

**Q: App looks different?**
A: Clear your browser cache and reload the page.

---

## 🌟 Enjoy Your New Dashboard!

You now have a professional, space-themed ocean data intelligence platform with live environmental monitoring! 🚀
