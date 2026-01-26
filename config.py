import os

class Config:
    """
    Defines the configuration variables for the Flask application.
    Settings are defined as class variables.
    """
    # Secret key for session management and security.
    # It's recommended to set this as an environment variable for production.
    #SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-super-secret-key-that-you-should-change'
    
    # Database configuration.
    # Specifies the database URI for SQLAlchemy. Here we use SQLite.
    #SQLALCHEMY_DATABASE_URI = 'sqlite:///patient_id.db'
    
    SECRET_KEY = 'your-secret'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance', 'database.db')

    # Disables a feature of Flask-SQLAlchemy that signals the application
    # every time a change is about to be made in the database.
    # Setting it to False improves performance and is the recommended default.
    SQLALCHEMY_TRACK_MODIFICATIONS = False