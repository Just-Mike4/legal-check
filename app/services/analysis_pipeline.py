import traceback
import logging
from datetime import datetime
from app.models import db, Document, Clause, VisualAid, MissingClause, DocumentContext
from app.services.document_processor import DocumentProcessor
from app.services.legal_analyzer import LegalAnalyzer
from app.services.visual_generator import VisualGenerator
from app.services.gemini_service import GeminiService
logger = logging.getLogger(__name__)

def update_progress(document_id, stage, progress, app):
    """Helper to update document progress in DB"""
    with app.app_context():
        try:
            doc = Document.query.get(document_id)
            if doc:
                doc.processing_stage = stage
                doc.processing_progress = progress
                db.session.commit()
        except Exception as e:
            logger.error(f"Failed to update progress: {e}")

def process_document(document_id, app):
    """
    Main pipeline for processing and analyzing a legal document
    
    Args:
        document_id: ID of the document to process
        app: The Flask application instance (passed from the request context)
    """
    with app.app_context():
        try:
            # Load document
            document = Document.query.get(document_id)
            if not document:
                print(f"Document {document_id} not found")
                return
            
            print(f"Starting analysis of document {document_id}: {document.original_filename}")
            start_time = datetime.utcnow()
            
            # Update status
            document.status = 'processing'
            document.processing_stage = 'extracting_text'
            document.processing_progress = 5
            db.session.commit()
            
            # Step 1: Prepare document (Upload to Gemini or Extract Text)
            print("Step 1: Preparing document...")
            update_progress(document_id, 'extracting_text', 10, app)
            
            gemini_file = None
            document_input = None
            
            if document.file_type == 'pdf':
                # Upload PDF directly to Gemini
                print("Uploading PDF to Gemini...")
                gemini_service = GeminiService()
                gemini_file = gemini_service.upload_file(document.storage_path)
                
                if gemini_file:
                    print(f"Gemini upload successful. File URI: {gemini_file.uri}")
                    document_input = gemini_file
                    # Get page count using pypdf just for metadata
                    try:
                        from pypdf import PdfReader
                        reader = PdfReader(document.storage_path)
                        document.page_count = len(reader.pages)
                    except:
                        print("Failed to count pages with pypdf")
                        document.page_count = 0
                else:
                    # Fallback to text extraction if upload fails
                    print("Gemini upload failed, falling back to text extraction")
                    extraction_result = DocumentProcessor.extract_text_from_pdf(document.storage_path)
                    document_input = extraction_result.get('extracted_text', '')
                    document.page_count = extraction_result.get('page_count', 0)
                    print(f"Text extraction success: {extraction_result.get('success')}, Length: {len(document_input)}")
                    
            elif document.file_type == 'docx':
                extraction_result = DocumentProcessor.extract_text_from_docx(document.storage_path)
                document_input = extraction_result.get('extracted_text', '')
                document.page_count = extraction_result.get('page_count', 0)
                print(f"DOCX extraction success: {extraction_result.get('success')}, Length: {len(document_input)}")
            else:
                raise ValueError(f"Unsupported file type: {document.file_type}")
            
            if not document_input:
                print("ERROR: document_input is empty or None")
                raise Exception("Failed to prepare document for analysis")
            
            # Step 2: Detect language
            print("Step 2: Detecting language...")
            update_progress(document_id, 'detecting_language', 20, app)
            # Skip language detection for now if using file, or assume English
            # document.language_detected = DocumentProcessor.detect_language(extracted_text)
            db.session.commit()
            
            # Step 3: Extract document context
            print("Step 3: Extracting document context...")
            update_progress(document_id, 'extracting_context', 30, app)
            analyzer = LegalAnalyzer()
            context_data = analyzer.extract_document_context(document_input)
           
            
            # Context saving deferred to end of process
            
            # Step 4: Identify clauses
            print("Step 4: Identifying clauses...")
            update_progress(document_id, 'identifying_clauses', 40, app)
            clauses_data = analyzer.identify_clauses(document_input, document.document_type)
            print(f"Clauses identified: {len(clauses_data) if clauses_data else 0}")
            
            if not clauses_data or len(clauses_data) == 0:
                print("Warning: No clauses identified")
                clauses_data = []
            
            print(f"Found {len(clauses_data)} clauses")
            
            # Step 5: Process each clause
            print("Step 5: Processing clauses...")
            update_progress(document_id, 'assessing_risk', 50, app)
            total_clauses = len(clauses_data)
            
            # Cache document type to avoid session refresh issues
            doc_type = document.document_type
            processed_clauses_data = []
                
            for i, clause_data in enumerate(clauses_data):
                try:
                    # Ensure title is not None
                    clause_title = clause_data.get('title')
                    if not clause_title:
                        clause_title = f'Clause {i + 1}'
                    
                    # Combined analysis (Risk & Translation)
                    analysis_result = analyzer.analyze_clause_details(
                        clause_data.get('original_text', ''),
                        clause_data.get('category', 'general'),
                        doc_type
                    )
                    
                    # Store processed data for later saving
                    processed_item = {
                        'clause_data': clause_data,
                        'title': clause_title,
                        'analysis': analysis_result,
                        'sequence': i,
                        'visual_data': None
                    }
                    
                    # Generate visual aid if applicable
                    visual_gen = VisualGenerator()
                    category = clause_data.get('category', 'general')
                    if visual_gen.should_generate_visual(category, clause_data):
                        if category == 'payment':
                            processed_item['visual_data'] = visual_gen.generate_payment_timeline(clause_data)
                        elif category == 'term_termination':
                            processed_item['visual_data'] = visual_gen.generate_termination_flowchart(clause_data)
                        else:
                            processed_item['visual_data'] = None
                    
                    processed_clauses_data.append(processed_item)
                
                except Exception as e:
                    print(f"Error processing clause {i}: {str(e)}")
                    # Continue processing other clauses
                    traceback.print_exc()
                    continue
            
            # Step 6: Identify missing clauses
            print("Step 6: Identifying missing clauses...")
            update_progress(document_id, 'finding_missing', 85, app)
            missing_clauses_data = analyzer.identify_missing_clauses(clauses_data, document.document_type)
            print(f"Missing clauses identified: {len(missing_clauses_data)}")
            
            # Step 7: Generate Executive Summary
            print("Step 7: Generating summary...")
            update_progress(document_id, 'generating_summary', 90, app)
            summary_data = analyzer.generate_executive_summary(document_input, document.document_type)
            print(f"Summary generated: {bool(summary_data)}")
            
            # Step 8: Save all results to database (Single Commit)
            print("Step 8: Saving results to database...")
            
            # 8.1 Save Context
            if context_data:
                def parse_date(d):
                    if not d: return None
                    try:
                        return datetime.strptime(str(d).strip(), '%Y-%m-%d').date()
                    except:
                        return None

                doc_context = DocumentContext(
                    document_id=document.id,
                    party_a_name=context_data.get('party_a_name'),
                    party_a_role=context_data.get('party_a_role'),
                    party_b_name=context_data.get('party_b_name'),
                    party_b_role=context_data.get('party_b_role'),
                    effective_date=parse_date(context_data.get('effective_date')),
                    expiration_date=parse_date(context_data.get('expiration_date')),
                    contract_value=context_data.get('contract_value'),
                    contract_currency=context_data.get('contract_currency'),
                    governing_law=context_data.get('governing_law'),
                    key_dates=context_data.get('key_dates', []),
                    key_terms=context_data.get('key_terms', {})
                )
                db.session.add(doc_context)

            # 8.2 Save Clauses and Visuals
            for item in processed_clauses_data:
                c_data = item['clause_data']
                analysis = item['analysis']
                
                clause = Clause(
                    document_id=document_id,
                    clause_number=c_data.get('clause_number', str(item['sequence'] + 1)),
                    title=item['title'],
                    category=c_data.get('category', 'general'),
                    original_text=c_data.get('original_text', '')[:5000],
                    page_reference=c_data.get('page_reference', 'Unknown'),
                    sequence_order=item['sequence'],
                    
                    risk_level=analysis.get('risk_level', 'low'),
                    risk_score=analysis.get('risk_score', 3),
                    risk_explanation=analysis.get('risk_explanation', ''),
                    recommendations=analysis.get('recommendations', []),
                    standard_comparison=analysis.get('standard_comparison', ''),
                    plain_english_explanation=analysis.get('plain_english_explanation', ''),
                    why_it_matters=analysis.get('why_it_matters', '')
                )
                db.session.add(clause)
                db.session.flush() # Need ID for visual aid
                
                if item['visual_data']:
                    v_data = item['visual_data']
                    visual_aid = VisualAid(
                        clause_id=clause.id,
                        visual_type=v_data['visual_type'],
                        visual_data=v_data['visual_data'],
                        description=v_data.get('description', '')
                    )
                    db.session.add(visual_aid)

            # 8.3 Save Missing Clauses
            for missing_data in missing_clauses_data:
                missing_clause = MissingClause(
                    document_id=document.id,
                    clause_name=missing_data.get('clause_name', ''),
                    description=missing_data.get('description', ''),
                    importance_level=missing_data.get('importance_level', 'recommended'),
                    why_important=missing_data.get('why_important', '')
                )
                db.session.add(missing_clause)

            # 8.4 Update Document
            document.document_summary = summary_data.get('summary', '')
            
            # Step 8: Mark as completed
            end_time = datetime.utcnow()
            document.status = 'completed'
            document.processing_stage = 'complete'
            document.processing_progress = 100
            document.processed_at = end_time
            document.analysis_duration = int((end_time - start_time).total_seconds())
            db.session.commit()
            
            print(f"✓ Analysis completed in {document.analysis_duration} seconds")
        
        except Exception as e:
            print(f"✗ Processing failed: {str(e)}")
            traceback.print_exc()
            
            try:
                # Mark as failed
                document = Document.query.get(document_id)
                if document:
                    document.status = 'failed'
                    document.processing_stage = 'failed'
                    document.processing_error = str(e)[:500]
                    db.session.commit()
            except Exception as db_err:
                print(f"✗ Failed to update document status: {str(db_err)}")
