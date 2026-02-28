from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from sqlalchemy import JSON
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()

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


class User(UserMixin, db.Model):
    """User model for authentication and profile"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    google_id = db.Column(db.String(255), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    profile_picture = db.Column(db.String(512))
    preferences = db.Column(JSON, default=lambda: {
        'auto_detect_document_type': True,
        'show_original_text_by_default': False,
        'risk_assessment_sensitivity': 'balanced',
        'include_visual_aids': True,
        'email_on_analysis_complete': True,
        'email_weekly_summary': False,
        'theme': 'auto',
        'clause_sort_order': 'by_importance'
    })
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    documents = db.relationship('Document', back_populates='user', cascade='all, delete-orphan', lazy='dynamic')
    qa_exchanges = db.relationship('QAExchange', back_populates='user', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<User {self.email}>'


class Document(db.Model):
    """Uploaded legal documents"""
    __tablename__ = 'documents'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(512), nullable=False)
    original_filename = db.Column(db.String(512), nullable=False)
    file_type = db.Column(db.String(10), nullable=False)  # pdf, docx
    file_size = db.Column(db.Integer, nullable=False)  # bytes
    storage_path = db.Column(db.String(1024), nullable=False)
    document_type = db.Column(db.String(50))  # employment_contract, service_agreement, nda, lease, tos, other
    document_type_confidence = db.Column(db.Float, default=0.0)
    page_count = db.Column(db.Integer)
    status = db.Column(db.String(20), default='uploading', nullable=False)  # uploading, processing, completed, failed
    processing_error = db.Column(db.Text)
    processing_stage = db.Column(db.String(50), default='pending')
    processing_progress = db.Column(db.Integer, default=0)
    document_summary = db.Column(db.Text)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    processed_at = db.Column(db.DateTime)
    analysis_duration = db.Column(db.Integer)  # seconds
    ocr_applied = db.Column(db.Boolean, default=False)
    language_detected = db.Column(db.String(10), default='en')
    doc_metadata = db.Column('metadata', JSON, default=dict)
    
    # Relationships
    user = db.relationship('User', back_populates='documents')
    clauses = db.relationship('Clause', back_populates='document', cascade='all, delete-orphan', lazy='dynamic')
    missing_clauses = db.relationship('MissingClause', back_populates='document', cascade='all, delete-orphan')
    document_context = db.relationship('DocumentContext', back_populates='document', uselist=False, cascade='all, delete-orphan')
    qa_exchanges = db.relationship('QAExchange', back_populates='document', cascade='all, delete-orphan')
    analysis_report = db.relationship('AnalysisReport', back_populates='document', uselist=False, cascade='all, delete-orphan')
    
    # Indexes
    __table_args__ = (
        db.Index('idx_user_status', 'user_id', 'status'),
        db.Index('idx_user_uploaded', 'user_id', 'uploaded_at'),
    )
    
    def __repr__(self):
        return f'<Document {self.original_filename}>'


class Clause(db.Model):
    """Individual clauses extracted from documents"""
    __tablename__ = 'clauses'
    
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False)
    clause_number = db.Column(db.String(50))  # e.g., "3.2", "8.3"
    title = db.Column(db.String(512), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # parties_definitions, payment, term_termination, etc.
    original_text = db.Column(db.Text, nullable=False)
    page_reference = db.Column(db.String(100))  # e.g., "Page 5, Section 3.2"
    plain_english_explanation = db.Column(db.Text)
    why_it_matters = db.Column(db.Text)
    risk_level = db.Column(db.String(20), default='low')  # low, medium, high, critical
    risk_score = db.Column(db.Integer, default=0)  # 0-10
    risk_explanation = db.Column(db.Text)
    recommendations = db.Column(JSON, default=list)  # List of recommendations
    standard_comparison = db.Column(db.Text)
    sequence_order = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    document = db.relationship('Document', back_populates='clauses')
    visual_aids = db.relationship('VisualAid', back_populates='clause', cascade='all, delete-orphan')
    qa_exchanges = db.relationship('QAExchange', back_populates='clause', cascade='all, delete-orphan')
    
    # Indexes
    __table_args__ = (
        db.Index('idx_document_sequence', 'document_id', 'sequence_order'),
        db.Index('idx_document_risk', 'document_id', 'risk_level'),
        db.Index('idx_document_category', 'document_id', 'category'),
    )
    
    def __repr__(self):
        return f'<Clause {self.clause_number}: {self.title}>'


class VisualAid(db.Model):
    """Visual representations for clauses"""
    __tablename__ = 'visual_aids'
    
    id = db.Column(db.Integer, primary_key=True)
    clause_id = db.Column(db.Integer, db.ForeignKey('clauses.id'), nullable=False)
    visual_type = db.Column(db.String(50), nullable=False)  # timeline, flowchart, diagram, comparison_table
    visual_data = db.Column(JSON, nullable=False)  # SVG, chart config, etc.
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    clause = db.relationship('Clause', back_populates='visual_aids')
    
    def __repr__(self):
        return f'<VisualAid {self.visual_type} for Clause {self.clause_id}>'


class MissingClause(db.Model):
    """Recommended clauses not found in document"""
    __tablename__ = 'missing_clauses'
    
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False)
    clause_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    importance_level = db.Column(db.String(20), default='recommended')  # recommended, important, critical
    why_important = db.Column(db.Text)
    standard_text_example = db.Column(db.Text)
    
    # Relationships
    document = db.relationship('Document', back_populates='missing_clauses')
    
    def __repr__(self):
        return f'<MissingClause {self.clause_name}>'


class DocumentContext(db.Model):
    """Extracted document metadata and context"""
    __tablename__ = 'document_contexts'
    
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), unique=True, nullable=False)
    party_a_name = db.Column(db.String(255))
    party_a_role = db.Column(db.String(255))  # e.g., "Service Provider"
    party_b_name = db.Column(db.String(255))
    party_b_role = db.Column(db.String(255))  # e.g., "Client"
    effective_date = db.Column(db.Date)
    expiration_date = db.Column(db.Date)
    contract_value = db.Column(db.Numeric(15, 2))
    contract_currency = db.Column(db.String(10))
    governing_law = db.Column(db.String(255))
    key_dates = db.Column(JSON, default=list)
    key_terms = db.Column(JSON, default=dict)
    
    # Relationships
    document = db.relationship('Document', back_populates='document_context')
    
    def __repr__(self):
        return f'<DocumentContext for Document {self.document_id}>'


class QAExchange(db.Model):
    """Question-answer exchanges about clauses"""
    __tablename__ = 'qa_exchanges'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False)
    clause_id = db.Column(db.Integer, db.ForeignKey('clauses.id'))
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=False)
    confidence = db.Column(db.String(20), default='medium')  # high, medium, low
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', back_populates='qa_exchanges')
    document = db.relationship('Document', back_populates='qa_exchanges')
    clause = db.relationship('Clause', back_populates='qa_exchanges')
    
    # Indexes
    __table_args__ = (
        db.Index('idx_user_created', 'user_id', 'created_at'),
    )
    
    def __repr__(self):
        return f'<QAExchange {self.id}>'


class AnalysisReport(db.Model):
    """Generated PDF reports"""
    __tablename__ = 'analysis_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), unique=True, nullable=False)
    file_path = db.Column(db.String(1024), nullable=False)
    file_size = db.Column(db.Integer)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    document = db.relationship('Document', back_populates='analysis_report')
    
    def __repr__(self):
        return f'<AnalysisReport for Document {self.document_id}>'
