# Biometric Patient Identification System

## Overview

The Biometric Patient Identification System is a web-based application designed to streamline patient registration and verification in healthcare settings. It uses facial recognition to create a unique biometric profile for each patient, which can then be used for instant identification via a webcam. This system aims to reduce administrative errors, speed up the check-in process, and enhance patient data security.

The application is built with Python and Flask on the backend, the `deepface` library for facial recognition, and a modern, responsive user interface using HTML, Tailwind CSS, and JavaScript.

---

## Project Structure

The project is organized into logical modules for configuration, utilities, static assets, and templates.

```.
├── app.py                      # Main Flask application file
├── config.py                   # Application configuration settings
├── db_setup.py                 # Script to initialize the database
├── requirements.txt            # Python package dependencies
├── README.md                   # This file
│
├── instance/                   # Folder for instance-specific data (e.g., database)
│   └── database.db             # SQLite database file (created by db_setup.py)
│
├── patient_embeddings/         # Stores serialized facial embedding files
│   └── patient_1.pkl           # Example embedding for a patient
│
├── static/
│   ├── css/
│   │   └── style.css           # Custom CSS styles
│   └── js/
│       └── camera.js           # Client-side camera and API logic
│
├── templates/
│   ├── layout.html             # Base template with navigation and structure
│   ├── login.html              # Admin login page
│   ├── dashboard.html          # Main dashboard listing all patients
│   ├── register_patient.html   # Page for registering new patients
│   └── verify_patient.html     # Page for real-time patient verification
│
└── utils/
    ├── __init__.py             # Makes 'utils' a Python package
    ├── auth.py                 # User authentication helpers (Flask-Login)
    └── biometric.py            # Core facial recognition logic