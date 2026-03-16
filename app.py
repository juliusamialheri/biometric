import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from datetime import datetime
import uuid

# It's assumed config.py, utils.authenticator, and utils.biometric_engine exist as per the architecture.
# In a real scenario, ensure these imports are valid.
# For this file, we will assume they are correctly implemented elsewhere.
from config import Config
from utils.auth import verify_password
from utils.biometric import create_embedding, find_matching_patient

# --- App Initialization ---
app = Flask(__name__, instance_relative_config=True)
app.config.from_object(Config)
app.config['SECRET_KEY'] = Config.SECRET_KEY

# Initialize CSRF Protection
csrf = CSRFProtect(app)

# Ensure the instance folder exists for the SQLite database
try:
    os.makedirs(app.instance_path)
except OSError:
    pass

# --- Flask-Login Initialization ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# --- Database Connection Helper ---
def get_db_connection():
    """Establishes a connection to the SQLite database."""
    # The path is constructed from the config's SQLALCHEMY_DATABASE_URI
    db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn

# --- User Model for Flask-Login ---
class Admin(UserMixin):
    """A simple Admin user model for session management."""
    def __init__(self, id, username):
        self.id = id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
    """Loads a user from the database for Flask-Login."""
    conn = get_db_connection()
    user_data = conn.execute('SELECT * FROM admins WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    if user_data:
        return Admin(id=user_data['id'], username=user_data['username'])
    return None

# --- Application Routes ---

@app.route('/')
def index():
    """Landing page with navigation."""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handles admin login."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        admin_data = conn.execute('SELECT * FROM admins WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if admin_data and verify_password(admin_data['password_hash'], password):
            admin = Admin(id=admin_data['id'], username=admin_data['username'])
            login_user(admin)
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """Handles admin logout."""
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Displays the main dashboard with a list of registered patients."""
    conn = get_db_connection()
    patients = conn.execute('SELECT * FROM patients ORDER BY registration_date DESC').fetchall()
    conn.close()
    return render_template('dashboard.html', patients=patients)

@app.route('/register_patient', methods=['GET'])
@login_required
def register_patient_form():
    """Displays the form for registering a new patient."""
    return render_template('register_patient.html')

@app.route('/api/register', methods=['POST'])
@login_required
def register_patient_api():
    """API endpoint to handle the registration of a new patient."""
    data = request.get_json()
    patient_name = data.get('name', '').strip()
    base64_img = data.get('image', '')

    if not patient_name or not base64_img:
        return jsonify({'status': 'error', 'message': 'Missing patient name or image data.'}), 400

    if len(patient_name) < 2 or len(patient_name) > 100:
        return jsonify({'status': 'error', 'message': 'Patient name must be between 2 and 100 characters.'}), 400

    if not base64_img.startswith('data:image/'):
        return jsonify({'status': 'error', 'message': 'Invalid image format.'}), 400

    conn = get_db_connection()
    try:
        # Create a patient record to get an ID for naming the embedding file
        unique_id = str(uuid.uuid4())
        today = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO patients (name, unique_identifier, face_embedding_path, registration_date) VALUES (?, ?, ?, ?)',
            (patient_name, unique_id, "PENDING", today)
        )
        patient_id = cursor.lastrowid
        conn.commit()

        # Generate and save the facial embedding
        embedding_path, message = create_embedding(patient_id, base64_img)

        if embedding_path:
            # If successful, update the patient record with the embedding path
            cursor.execute(
                'UPDATE patients SET face_embedding_path = ? WHERE id = ?',
                (embedding_path, patient_id)
            )
            conn.commit()
            return jsonify({'status': 'success', 'message': 'Patient registered successfully!', 'patient_id': patient_id})
        else:
            # If embedding fails, roll back by deleting the created patient record
            cursor.execute('DELETE FROM patients WHERE id = ?', (patient_id,))
            conn.commit()
            return jsonify({'status': 'error', 'message': message}), 400

    except Exception as e:
        conn.rollback() # Rollback on any other exception
        app.logger.error(f"Registration error: {str(e)}")
        return jsonify({'status': 'error', 'message': 'An unexpected server error occurred. Please try again later.'}), 500
    finally:
        conn.close()

@app.route('/verify_patient', methods=['GET'])
@login_required
def verify_patient_page():
    """Displays the patient verification page with the live camera feed."""
    return render_template('verify_patient.html')

@app.route('/api/verify', methods=['POST'])
@login_required
def verify_patient_api():
    """API endpoint to handle real-time patient verification from a camera feed."""
    data = request.get_json()
    base64_img = data.get('image', '')

    if not base64_img:
        return jsonify({'status': 'error', 'message': 'No image data received.'}), 400

    if not base64_img.startswith('data:image/'):
        return jsonify({'status': 'error', 'message': 'Invalid image format.'}), 400

    conn = get_db_connection()
    all_patients = conn.execute('SELECT * FROM patients WHERE face_embedding_path != "PENDING"').fetchall()
    
    # The biometric engine handles the core verification logic
    matched_patient, message = find_matching_patient(base64_img, all_patients)

    if matched_patient:
        # If a match is found, update their last verified timestamp
        today = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        conn.execute('UPDATE patients SET last_verified_date = ? WHERE id = ?', (today, matched_patient['id']))
        conn.commit()
        conn.close()
        
        # Return success status and patient data
        return jsonify({
            'status': 'success',
            'message': message,
            'patient': {
                'id': matched_patient['id'],
                'name': matched_patient['name'],
                'unique_identifier': matched_patient['unique_identifier'],
                'registration_date': matched_patient['registration_date'],
                'treatment_status': matched_patient['treatment_status']
            }
        })
    else:
        # If no match is found, return a failure status
        conn.close()
        return jsonify({'status': 'failure', 'message': message})

# --- Main execution point ---
if __name__ == '__main__':
    # Runs the Flask development server
    app.run(debug=True, port=5000)