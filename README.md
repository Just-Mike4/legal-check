# LegalCheck - AI-Powered Legal Document Analysis

LegalCheck is an intelligent legal document analysis platform that extracts, identifies, and explains specific clauses in legal documents. It translates complex legal language into plain English and provides visual representations where helpful.

## Features

- **Instant Clause Detection**: Automatically identify all key clauses in legal documents
- **Plain English Explanations**: Complex legalese translated to simple language
- **Risk Assessment**: Identify potentially risky clauses with severity levels
- **Visual Representations**: Timelines and flowcharts for complex terms
- **Document Comparison**: Compare clauses across similar documents
- **Q&A System**: Ask questions about specific clauses

## Tech Stack

- **Backend**: Flask, SQLAlchemy
- **Authentication**: Google OAuth (Authlib)
- **AI/ML**: Google Gemini AI for clause analysis
- **Document Processing**: pypdf, python-docx, pytesseract (OCR)
- **Frontend**: Tailwind CSS, Vanilla JavaScript
- **Database**: SQLite (development), PostgreSQL (production)

## Setup Instructions

### Prerequisites

- Python 3.9 or higher
- Google OAuth credentials
- Gemini API key
- Tesseract OCR (for scanned documents)

### Installation

1. **Clone the repository**
   ```bash
   cd legalcheck
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

5. **Initialize database**
   ```bash
   python init_db.py
   ```

6. **Run the application**
   ```bash
   python run.py
   ```

7. **Access the application**
   ```
   http://localhost:5000
   ```

## Project Structure

```
legalcheck/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── models.py            # SQLAlchemy models
│   ├── routes/              # Blueprint routes
│   │   ├── __init__.py
│   │   ├── auth.py          # Authentication routes
│   │   ├── public.py        # Public pages
│   │   └── api.py           # Protected API routes
│   ├── services/            # Business logic
│   │   ├── __init__.py
│   │   ├── gemini_service.py
│   │   ├── document_processor.py
│   │   ├── legal_analyzer.py
│   │   ├── visual_generator.py
│   │   ├── analysis_pipeline.py
│   │   ├── pdf_generator.py
│   │   └── validators.py
│   ├── templates/           # Jinja2 templates
│   └── static/              # CSS, JS, images
├── instance/                # SQLite database
├── uploads/                 # Document storage
├── init_db.py              # Database initialization
├── run.py                  # Application entry point
└── requirements.txt        # Python dependencies
```

## Database Models

- **User**: User accounts and preferences
- **Document**: Uploaded legal documents
- **Clause**: Individual clauses extracted from documents
- **VisualAid**: Visual representations of clauses
- **MissingClause**: Recommended clauses not found
- **DocumentContext**: Extracted metadata (parties, dates, amounts)
- **QAExchange**: Question-answer history
- **AnalysisReport**: Generated PDF reports

## API Endpoints

### Authentication
- `GET /auth/google` - Initiate Google OAuth
- `GET /auth/callback` - OAuth callback
- `POST /auth/logout` - Logout

### Documents
- `GET /dashboard` - User dashboard with upload
- `POST /api/documents/upload` - Upload document
- `GET /api/documents/<id>/status` - Check processing status
- `GET /analysis/<id>` - View analysis results
- `DELETE /api/documents/<id>` - Delete document

### Analysis
- `GET /api/analysis/<id>/report` - Download PDF report
- `POST /api/clauses/<id>/question` - Ask question about clause
- `POST /api/compare` - Compare two documents

### User
- `GET /settings` - User settings
- `PATCH /api/user/preferences` - Update preferences

## Legal Disclaimer

**IMPORTANT**: LegalCheck provides document analysis tools only. This is NOT legal advice. For legal advice, consult a licensed attorney. Analysis is automated and may not catch all issues. Do not rely solely on LegalCheck for important legal decisions.

## License

Copyright © 2026 LegalCheck. All rights reserved.
