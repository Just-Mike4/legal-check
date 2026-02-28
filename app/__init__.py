import os
from flask import Flask
from flask_login import LoginManager
from dotenv import load_dotenv
from config import config, basedir
from app.models import db, User
from sqlalchemy import event
from sqlalchemy.engine import Engine

# Load environment variables
load_dotenv()

# Initialize Flask-Login
login_manager = LoginManager()

# Enable Write-Ahead Logging (WAL) for SQLite to improve concurrency
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
    except:
        pass
    cursor.close()

def create_app(config_name=None):
    """Application factory pattern"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Ensure upload folders exist (use absolute paths)
    upload_folder = os.path.join(basedir, app.config['UPLOAD_FOLDER']) if not os.path.isabs(app.config['UPLOAD_FOLDER']) else app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)
    os.makedirs(os.path.join(upload_folder, 'reports'), exist_ok=True)
    
    # Ensure database directory exists
    db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    if db_uri.startswith('sqlite:///'):
        db_path = db_uri.split('sqlite:///')[-1]
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
    
    # Initialize extensions
    db.init_app(app)
    with app.app_context():
        # Create database tables if they don't exist.
        # This makes the app self-initializing.
        db.create_all()
        
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please sign in to access this page.'
    
    # User loader for Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register blueprints
    from app.routes.public import public_bp
    from app.routes.auth import auth_bp, init_oauth
    from app.routes.api import api_bp
    
    # Initialize OAuth
    init_oauth(app)
    
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(api_bp)
    
    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        from flask import render_template
        return render_template('error.html', 
                             error_code=404, 
                             error_message='Page not found'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        from flask import render_template
        db.session.rollback()
        return render_template('error.html', 
                             error_code=500, 
                             error_message='Internal server error'), 500
    
    @app.errorhandler(403)
    def forbidden_error(error):
        from flask import render_template
        return render_template('error.html', 
                             error_code=403, 
                             error_message='Access forbidden'), 403
    
    return app
