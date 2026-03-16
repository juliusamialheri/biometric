import sqlite3
import os
from werkzeug.security import generate_password_hash

# --- Configuration ---
# Define the directory and name for the database file.
# Using an 'instance' folder is a common practice in Flask applications.
DB_DIR = "instance"
DB_NAME = "database.db"
DB_PATH = os.path.join(DB_DIR, DB_NAME)

def hash_password(password):
    """Hashes a password using werkzeug for secure storage."""
    return generate_password_hash(password)

def setup_database():
    """
    Initializes the SQLite database.
    This function creates the necessary tables and seeds the database with an initial admin user.
    It is designed to be run once to set up the environment.
    """
    # --- Ensure instance directory exists ---
    if not os.path.exists(DB_DIR):
        print(f"Creating directory: {DB_DIR}")
        os.makedirs(DB_DIR)

    # --- Connect to the database (it will be created if it doesn't exist) ---
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        print(f"Successfully connected to database at: {DB_PATH}")

        # --- Drop existing tables for a clean setup ---
        # This ensures the script is idempotent and can be re-run to reset the database.
        print("Dropping existing tables (if any)...")
        cursor.execute("DROP TABLE IF EXISTS admins")
        cursor.execute("DROP TABLE IF EXISTS patients")
        print("Tables dropped.")

        # --- Create 'admins' table ---
        print("Creating 'admins' table...")
        cursor.execute('''
        CREATE TABLE admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
        ''')
        print("'admins' table created successfully.")

        # --- Create 'patients' table ---
        print("Creating 'patients' table...")
        cursor.execute('''
        CREATE TABLE patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            unique_identifier TEXT UNIQUE NOT NULL,
            face_embedding_path TEXT NOT NULL,
            registration_date TEXT NOT NULL,
            treatment_status TEXT NOT NULL DEFAULT 'Registered',
            last_verified_date TEXT
        )
        ''')
        print("'patients' table created successfully.")

        # --- Create an initial admin user for demonstration purposes ---
        print("Creating initial admin user...")
        admin_username = os.environ.get('ADMIN_USERNAME', 'admin')
        admin_password = os.environ.get('ADMIN_PASSWORD', 'password')

        if admin_password == 'password':
            print("WARNING: Using default password 'password'. Set ADMIN_PASSWORD environment variable for better security.")

        hashed_password = hash_password(admin_password)

        cursor.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (admin_username, hashed_password)
        )
        conn.commit()
        print(f"Admin user '{admin_username}' created successfully.")
        print(f"  -> Username: {admin_username}")
        print(f"  -> Password: {admin_password}")

    except sqlite3.Error as e:
        print(f"Database error: {e}")
    finally:
        if conn:
            conn.close()
            print("Database connection closed.")

if __name__ == '__main__':
    print("--- Starting Database Setup ---")
    setup_database()
    print("\n--- Database Setup Complete ---")