from flask import Blueprint, render_template, request, flash, redirect, url_for
from app.models import db

public_bp = Blueprint('public', __name__)


@public_bp.route('/')
def landing():
    """Landing page"""
    return render_template('landing.html')


@public_bp.route('/how-it-works')
def how_it_works():
    """How it works page"""
    return render_template('how_it_works.html')


@public_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact page"""
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')
        
        # TODO: Implement email sending or save to database
        # For now, just show a success message
        flash('Thank you for your message! We will get back to you soon.', 'success')
        return redirect(url_for('public.contact'))
    
    return render_template('contact.html')


@public_bp.route('/sample')
def sample():
    """Sample analysis page"""
    # TODO: Show a pre-populated sample analysis
    return render_template('sample.html')
