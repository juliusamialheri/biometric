import os

class Config:
    """
    Defines the configuration variables for the Flask application.
    Settings are defined as class variables.
    """
    # Secret key for session management and security.
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key-for-testing-only'
    
    # Database configuration.
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance', 'database.db')

    # Disables a feature of Flask-SQLAlchemy that signals the application
    # every time a change is about to be made in the database.
    # Setting it to False improves performance and is the recommended default.
    SQLALCHEMY_TRACK_MODIFICATIONS = False