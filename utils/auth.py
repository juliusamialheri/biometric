import sqlite3
from flask import current_app
from flask_login import UserMixin

class User(UserMixin):
    def __init__(self, user_id, username):
        self.id = user_id
        self.username = username

def get_db_connection():

    db_path = current_app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
    conn = sqlite3.connect(db_path)
    # Allows accessing columns by name, which is more readable than by index
    conn.row_factory = sqlite3.Row
    return conn

def load_user(user_id):

    conn = get_db_connection()
    user_data = conn.execute('SELECT * FROM admins WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    
    if user_data:
        # Create and return a User object if the user exists
        return User(user_id=user_data['id'], username=user_data['username'])
    
    # Return None if the user ID is not found in the database
    return None

from werkzeug.security import check_password_hash

def verify_password(stored_hash, password):
    """
    Verifies a password against its hash.
    """
    return check_password_hash(stored_hash, password)