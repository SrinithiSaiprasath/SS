# SeaSense Frontend

## Running the Application

The frontend can be started using either of these methods:

### Method 1: Using the Batch File (Recommended)
```cmd
start_frontend.bat
```

### Method 2: Using Python Module
```cmd
python -m streamlit run SeaSense_app.py
```

### Method 3: If Streamlit is in PATH
```cmd
streamlit run SeaSense_app.py
```

## Important Note
The application must be run using `python -m streamlit` if the `streamlit` command is not recognized in your terminal. This ensures that Python finds the Streamlit module correctly.

## Default Port
The application runs on http://localhost:8501 by default, but may use port 8502 or higher if 8501 is already in use.

## Backend Requirement
Make sure the SeaSense backend API is running on http://localhost:8000 before starting the frontend.
