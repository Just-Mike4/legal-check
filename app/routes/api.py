import os
import json
import time
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, send_file, current_app, Response, stream_with_context, send_from_directory
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from sqlalchemy import desc
from app.models import db, Document, Clause, QAExchange, AnalysisReport, MissingClause, DocumentContext
import threading

api_bp = Blueprint('api', __name__)


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


@api_bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard with upload and recent documents"""
    documents = Document.query.filter_by(user_id=current_user.id)\
        .order_by(desc(Document.uploaded_at))\
        .limit(20)\
        .all()
    
    return render_template('dashboard.html', documents=documents)


@api_bp.route('/api/documents/upload', methods=['POST'])
@login_required
def upload_document():
    """Handle document upload"""
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Only PDF and DOCX files are allowed.'}), 400
        
        # Get file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        # Check file size
        max_size = current_app.config['MAX_CONTENT_LENGTH']
        if file_size > max_size:
            max_mb = max_size / (1024 * 1024)
            return jsonify({'error': f'File too large. Maximum size is {max_mb}MB.'}), 400
        
        # Secure filename
        original_filename = secure_filename(file.filename)
        file_ext = original_filename.rsplit('.', 1)[1].lower()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{current_user.id}_{timestamp}_{original_filename}"
        
        # Save file
        upload_folder = current_app.config['UPLOAD_FOLDER']
        file_path = os.path.join(upload_folder, filename)
        file.save(file_path)
        
        # Get document type from form data
        document_type = request.form.get('document_type', 'auto_detect')
        if document_type == 'auto_detect':
            document_type = None
        
        # Create document record
        document = Document(
            user_id=current_user.id,
            filename=filename,
            original_filename=original_filename,
            file_type=file_ext,
            file_size=file_size,
            storage_path=file_path,
            document_type=document_type,
            status='processing'
        )
        db.session.add(document)
        db.session.commit()
        
        # Start background processing
        from app.services.analysis_pipeline import process_document
        app = current_app._get_current_object()
        thread = threading.Thread(target=process_document, args=(document.id, app))
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'document_id': document.id,
            'message': 'Document uploaded successfully. Processing started.'
        }), 200
    
    except Exception as e:
        print(f"Upload error: {str(e)}")
        return jsonify({'error': 'Failed to upload document. Please try again.'}), 500


@api_bp.route('/api/documents/<int:doc_id>/progress-stream')
@login_required
def progress_stream(doc_id):
    """SSE endpoint for real-time progress updates"""
    def generate():
        while True:
            with current_app.app_context():
                document = Document.query.filter_by(id=doc_id, user_id=current_user.id).first()
                if not document:
                    yield f"data: {json.dumps({'error': 'Document not found'})}\n\n"
                    break
                
                data = {
                    'status': document.status,
                    'stage': document.processing_stage,
                    'progress': document.processing_progress,
                    'message': document.processing_stage.replace('_', ' ').title()
                }
                
                yield f"data: {json.dumps(data)}\n\n"
                
                if document.status in ['completed', 'failed']:
                    break
                
            time.sleep(1)  # Poll DB every second

    return Response(stream_with_context(generate()), mimetype='text/event-stream')

@api_bp.route('/api/documents/<int:doc_id>/status')
@login_required
def document_status(doc_id):
    """Get document processing status"""
    document = Document.query.filter_by(id=doc_id, user_id=current_user.id).first()
    
    if not document:
        return jsonify({'error': 'Document not found'}), 404
    
    return jsonify({
        'status': document.status,
        'stage': document.processing_stage,
        'progress': document.processing_progress,
        'processing_error': document.processing_error,
        'processed_at': document.processed_at.isoformat() if document.processed_at else None
    })


@api_bp.route('/analyzing/<int:doc_id>')
@login_required
def analyzing(doc_id):
    """Processing status page"""
    document = Document.query.filter_by(id=doc_id, user_id=current_user.id).first()
    
    if not document:
        flash('Document not found.', 'error')
        return redirect(url_for('api.dashboard'))
    
    if document.status == 'completed':
        return redirect(url_for('api.analysis', doc_id=doc_id))
    
    return render_template('analyzing.html', document=document)


@api_bp.route('/analysis/<int:doc_id>')
@login_required
def analysis(doc_id):
    """View analysis results"""
    document = Document.query.filter_by(id=doc_id, user_id=current_user.id).first()
    
    if not document:
        flash('Document not found.', 'error')
        return redirect(url_for('api.dashboard'))
    
    if document.status != 'completed':
        return redirect(url_for('api.analyzing', doc_id=doc_id))
    
    # Get all related data
    clauses = Clause.query.filter_by(document_id=doc_id).all()
    
    # Sort clauses by risk level (Critical -> High -> Medium -> Low)
    risk_priority = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
    clauses.sort(key=lambda c: (risk_priority.get(c.risk_level, 3), c.sequence_order))
    
    missing_clauses = MissingClause.query.filter_by(document_id=doc_id).all()
    document_context = DocumentContext.query.filter_by(document_id=doc_id).first()
    
    # Calculate risk statistics
    risk_stats = {
        'critical': sum(1 for c in clauses if c.risk_level == 'critical'),
        'high': sum(1 for c in clauses if c.risk_level == 'high'),
        'medium': sum(1 for c in clauses if c.risk_level == 'medium'),
        'low': sum(1 for c in clauses if c.risk_level == 'low')
    }
    
    # Determine overall risk
    if risk_stats['critical'] > 0 or risk_stats['high'] >= 3:
        overall_risk = 'high'
    elif risk_stats['high'] > 0 or risk_stats['medium'] >= 5:
        overall_risk = 'medium'
    else:
        overall_risk = 'low'
    
    # Group clauses by category
    clauses_by_category = {}
    for clause in clauses:
        if clause.category not in clauses_by_category:
            clauses_by_category[clause.category] = []
        clauses_by_category[clause.category].append(clause)
    
    return render_template('analysis.html',
                         document=document,
                         clauses=clauses,
                         clauses_by_category=clauses_by_category,
                         missing_clauses=missing_clauses,
                         document_context=document_context,
                         risk_stats=risk_stats,
                         overall_risk=overall_risk)


@api_bp.route('/api/clauses/<int:clause_id>/question', methods=['POST'])
@login_required
def ask_clause_question(clause_id):
    """Ask a question about a specific clause"""
    try:
        clause = Clause.query.get(clause_id)
        
        if not clause:
            return jsonify({'error': 'Clause not found'}), 404
        
        # Verify user owns the document
        if clause.document.user_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        data = request.get_json()
        question = data.get('question', '').strip()
        
        if not question:
            return jsonify({'error': 'Question is required'}), 400
        
        # Get document context
        from app.services.legal_analyzer import LegalAnalyzer
        analyzer = LegalAnalyzer()
        
        document_context = DocumentContext.query.filter_by(document_id=clause.document_id).first()
        context_data = {
            'parties': f"{document_context.party_a_name} and {document_context.party_b_name}" if document_context else None,
            'document_type': clause.document.document_type
        }
        
        answer_data = analyzer.answer_clause_question(question, clause.original_text, context_data)
        
        # Save Q&A exchange
        qa = QAExchange(
            user_id=current_user.id,
            document_id=clause.document_id,
            clause_id=clause_id,
            question=question,
            answer=answer_data['answer'],
            confidence=answer_data.get('confidence', 'medium')
        )
        db.session.add(qa)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'answer': answer_data['answer'],
            'confidence': answer_data.get('confidence', 'medium'),
            'disclaimer': 'This is not legal advice. Consult a licensed attorney for legal guidance.'
        })
    
    except Exception as e:
        print(f"Q&A error: {str(e)}")
        return jsonify({'error': 'Failed to process question'}), 500


@api_bp.route('/api/analysis/<int:doc_id>/report')
@login_required
def download_report(doc_id):
    """Download PDF report"""
    document = Document.query.filter_by(id=doc_id, user_id=current_user.id).first()
    if not document:
        return jsonify({'error': 'Document not found'}), 404
    if document.status != 'completed':
        return jsonify({'error': 'Analysis not complete'}), 400
    # Check if report already exists
    report = AnalysisReport.query.filter_by(document_id=doc_id).first()
    if not report:
        # Generate report
        from app.services.pdf_generator import generate_report
        report_path = generate_report(doc_id)
        if not report_path:
            return jsonify({'error': 'Failed to generate report'}), 500
    else:
        report_path = report.file_path
    # Always use send_from_directory for safety
    reports_dir = os.path.join(current_app.root_path, '..', 'uploads', 'reports')
    filename = os.path.basename(report_path)
    return send_from_directory(reports_dir, filename, as_attachment=True, download_name=f"LegalCheck_Analysis_{document.original_filename.rsplit('.', 1)[0]}.pdf")


@api_bp.route('/api/documents/<int:doc_id>', methods=['DELETE'])
@login_required
def delete_document(doc_id):
    """Delete a document"""
    document = Document.query.filter_by(id=doc_id, user_id=current_user.id).first()
    
    if not document:
        return jsonify({'error': 'Document not found'}), 404
    
    try:
        # Delete file
        if os.path.exists(document.storage_path):
            os.remove(document.storage_path)
        
        # Delete report file if exists
        report = AnalysisReport.query.filter_by(document_id=doc_id).first()
        if report and os.path.exists(report.file_path):
            os.remove(report.file_path)
        
        # Delete from database (cascade will handle related records)
        db.session.delete(document)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Document deleted successfully'})
    
    except Exception as e:
        print(f"Delete error: {str(e)}")
        return jsonify({'error': 'Failed to delete document'}), 500


@api_bp.route('/settings')
@login_required
def settings():
    """User settings page"""
    return render_template('settings.html', user=current_user)


@api_bp.route('/api/user/preferences', methods=['PATCH'])
@login_required
def update_preferences():
    """Update user preferences"""
    try:
        data = request.get_json()
        
        # Update preferences
        if current_user.preferences is None:
            current_user.preferences = {}
        
        current_user.preferences.update(data)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Preferences updated'})
    
    except Exception as e:
        print(f"Preferences error: {str(e)}")
        return jsonify({'error': 'Failed to update preferences'}), 500


@api_bp.route('/compare')
@login_required
def compare():
    """Document comparison page"""
    documents = Document.query.filter_by(
        user_id=current_user.id,
        status='completed'
    ).order_by(desc(Document.processed_at)).all()
    
    return render_template('compare.html', documents=documents)


@api_bp.route('/api/compare', methods=['POST'])
@login_required
def compare_documents():
    """Compare two documents"""
    try:
        data = request.get_json()
        doc1_id = data.get('doc1_id')
        doc2_id = data.get('doc2_id')
        
        if not doc1_id or not doc2_id:
            return jsonify({'error': 'Both document IDs are required'}), 400
        
        # Verify ownership
        doc1 = Document.query.filter_by(id=doc1_id, user_id=current_user.id, status='completed').first()
        doc2 = Document.query.filter_by(id=doc2_id, user_id=current_user.id, status='completed').first()
        
        if not doc1 or not doc2:
            return jsonify({'error': 'Documents not found or not completed'}), 404
        
        # Get clauses for both documents
        clauses1 = Clause.query.filter_by(document_id=doc1_id).all()
        clauses2 = Clause.query.filter_by(document_id=doc2_id).all()
        
        # Simple comparison (can be enhanced with more sophisticated matching)
        comparison = {
            'doc1': {
                'id': doc1.id,
                'filename': doc1.original_filename,
                'total_clauses': len(clauses1),
                'risk_levels': {
                    'critical': sum(1 for c in clauses1 if c.risk_level == 'critical'),
                    'high': sum(1 for c in clauses1 if c.risk_level == 'high'),
                    'medium': sum(1 for c in clauses1 if c.risk_level == 'medium'),
                    'low': sum(1 for c in clauses1 if c.risk_level == 'low')
                }
            },
            'doc2': {
                'id': doc2.id,
                'filename': doc2.original_filename,
                'total_clauses': len(clauses2),
                'risk_levels': {
                    'critical': sum(1 for c in clauses2 if c.risk_level == 'critical'),
                    'high': sum(1 for c in clauses2 if c.risk_level == 'high'),
                    'medium': sum(1 for c in clauses2 if c.risk_level == 'medium'),
                    'low': sum(1 for c in clauses2 if c.risk_level == 'low')
                }
            }
        }
        
        return jsonify(comparison)
    
    except Exception as e:
        print(f"Comparison error: {str(e)}")
        return jsonify({'error': 'Failed to compare documents'}), 500
