import os
from flask import Blueprint, redirect, url_for, session, request, flash
from flask_login import login_user, logout_user, current_user
from authlib.integrations.flask_client import OAuth
from app.models import db, User
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

# Initialize OAuth
oauth = OAuth()


def init_oauth(app):
    """Initialize OAuth with app configuration"""
    oauth.init_app(app)
    oauth.register(
        name='google',
        client_id=app.config['GOOGLE_CLIENT_ID'],
        client_secret=app.config['GOOGLE_CLIENT_SECRET'],
        server_metadata_url=app.config['GOOGLE_DISCOVERY_URL'],
        client_kwargs={'scope': 'openid email profile'}
    )


@auth_bp.route('/google')
def login():
    """Initiate Google OAuth login"""
    if current_user.is_authenticated:
        return redirect(url_for('api.dashboard'))
    
    # Get the redirect URI
    redirect_uri = url_for('auth.callback', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@auth_bp.route('/callback/google')
def callback():
    """Handle OAuth callback from Google"""
    try:
        # Get access token
        token = oauth.google.authorize_access_token()
        
        # Get user info
        user_info = token.get('userinfo')
        
        if not user_info:
            flash('Failed to get user information from Google.', 'error')
            return redirect(url_for('public.landing'))
        
        # Check if user exists
        user = User.query.filter_by(google_id=user_info['sub']).first()
        
        if user is None:
            # Create new user
            user = User(
                google_id=user_info['sub'],
                email=user_info['email'],
                name=user_info.get('name', user_info['email']),
                profile_picture=user_info.get('picture')
            )
            db.session.add(user)
            db.session.commit()
            flash('Welcome to LegalCheck!', 'success')
        else:
            # Update last login
            user.last_login = datetime.utcnow()
            # Update profile picture if changed
            if user_info.get('picture'):
                user.profile_picture = user_info['picture']
            db.session.commit()
            flash(f'Welcome back, {user.name}!', 'success')
        
        # Log user in
        login_user(user, remember=True)
        
        # Redirect to dashboard
        return redirect(url_for('api.dashboard'))
    
    except Exception as e:
        print(f"OAuth error: {str(e)}")
        flash('Authentication failed. Please try again.', 'error')
        return redirect(url_for('public.landing'))


@auth_bp.route('/logout', methods=['POST', 'GET'])
def logout():
    """Log out the current user"""
    session.clear()
    logout_user()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('public.landing'))
