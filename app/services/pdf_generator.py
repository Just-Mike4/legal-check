import os
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib import colors
from app.models import Document, Clause, MissingClause, DocumentContext, AnalysisReport, db


def generate_report(document_id):
    """
    Generate PDF report for document analysis
    
    Args:
        document_id: ID of the document
    
    Returns:
        Path to generated PDF or None
    """
    try:
        # Get document and related data
        document = Document.query.get(document_id)
        if not document or document.status != 'completed':
            return None
        
        clauses = Clause.query.filter_by(document_id=document_id).all()
        
        # Sort clauses by risk level (Critical -> High -> Medium -> Low)
        risk_priority = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        clauses.sort(key=lambda c: (risk_priority.get(c.risk_level, 3), c.sequence_order))
        
        missing_clauses = MissingClause.query.filter_by(document_id=document_id).all()
        doc_context = DocumentContext.query.filter_by(document_id=document_id).first()
        
        # Ensure the reports directory exists
        reports_dir = os.path.join('uploads', 'reports')
        os.makedirs(reports_dir, exist_ok=True)
        
        # Create PDF file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"report_{document_id}_{timestamp}.pdf"
        filepath = os.path.join(reports_dir, filename)
        
        # Create PDF document
        pdf = SimpleDocTemplate(filepath, pagesize=letter,
                               rightMargin=0.75*inch, leftMargin=0.75*inch,
                               topMargin=0.75*inch, bottomMargin=0.75*inch)
        
        # Container for content
        story = []
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f2937'),
            alignment=TA_CENTER,
            spaceAfter=30
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#374151'),
            spaceAfter=12,
            spaceBefore=20
        )
        
        normal_style = styles['Normal']
        normal_style.alignment = TA_JUSTIFY
        
        # Cover Page
        story.append(Spacer(1, 2*inch))
        story.append(Paragraph("LegalCheck Analysis Report", title_style))
        story.append(Spacer(1, 0.5*inch))
        story.append(Paragraph(f"<b>Document:</b> {document.original_filename}", normal_style))
        story.append(Spacer(1, 0.1*inch))
        story.append(Paragraph(f"<b>Analysis Date:</b> {document.processed_at.strftime('%B %d, %Y at %I:%M %p')}", normal_style))
        story.append(Spacer(1, 0.5*inch))
        
        # Disclaimer box
        disclaimer_text = """
        <b>IMPORTANT LEGAL DISCLAIMER:</b><br/>
        This report is provided by LegalCheck for informational purposes only. 
        This is NOT legal advice. The analysis is automated and may not catch all issues. 
        For legal advice, consult a licensed attorney. Do not rely solely on this report 
        for important legal decisions.
        """
        disclaimer_para = Paragraph(disclaimer_text, normal_style)
        disclaimer_table = Table([[disclaimer_para]], colWidths=[6*inch])
        disclaimer_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 2, colors.red),
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fee2e2')),
            ('PADDING', (0, 0), (-1, -1), 12)
        ]))
        story.append(disclaimer_table)
        
        story.append(PageBreak())
        
        # Executive Summary
        story.append(Paragraph("Executive Summary", heading_style))
        story.append(Spacer(1, 0.1*inch))
        
        # Document info
        info_data = [
            ['Document Type:', document.document_type or 'Not specified'],
            ['Pages:', str(document.page_count)],
            ['Total Clauses:', str(len(clauses))],
            ['Processing Time:', f"{document.analysis_duration} seconds"]
        ]
        info_table = Table(info_data, colWidths=[2*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
            ('PADDING', (0, 0), (-1, -1), 8)
        ]))
        story.append(info_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Risk assessment
        risk_stats = {
            'low': sum(1 for c in clauses if c.risk_level == 'low'),
            'medium': sum(1 for c in clauses if c.risk_level == 'medium'),
            'high': sum(1 for c in clauses if c.risk_level == 'high'),
            'critical': sum(1 for c in clauses if c.risk_level == 'critical')
        }
        
        story.append(Paragraph("<b>Risk Assessment:</b>", normal_style))
        story.append(Spacer(1, 0.1*inch))
        
        risk_data = [
            ['Risk Level', 'Count'],
            ['Critical Risk', str(risk_stats['critical'])],
            ['High Risk', str(risk_stats['high'])],
            ['Medium Risk', str(risk_stats['medium'])],
            ['Low Risk', str(risk_stats['low'])]
        ]
        risk_table = Table(risk_data, colWidths=[3*inch, 3*inch])
        risk_table.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#374151')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#dc2626')),
            ('BACKGROUND', (0, 2), (-1, 2), colors.HexColor('#fecaca')),
            ('BACKGROUND', (0, 3), (-1, 3), colors.HexColor('#fef3c7')),
            ('BACKGROUND', (0, 4), (-1, 4), colors.HexColor('#d1fae5'))
        ]))
        story.append(risk_table)
        
        story.append(PageBreak())
        
        # Detailed Analysis
        story.append(Paragraph("Detailed Clause Analysis", heading_style))
        story.append(Spacer(1, 0.2*inch))
        
        for clause in clauses:
            # Clause header
            clause_title = f"{clause.clause_number}: {clause.title}" if clause.clause_number else clause.title
            story.append(Paragraph(f"<b>{clause_title}</b>", heading_style))
            
            # Risk badge
            risk_color = {
                'low': '#10b981',
                'medium': '#f59e0b',
                'high': '#ef4444',
                'critical': '#dc2626'
            }
            risk_text = f'<font color="{risk_color.get(clause.risk_level, "#6b7280")}">' \
                       f'■ {clause.risk_level.upper()} RISK</font>'
            story.append(Paragraph(risk_text, normal_style))
            story.append(Spacer(1, 0.1*inch))
            
            # Plain English explanation
            if clause.plain_english_explanation:
                story.append(Paragraph("<b>What This Means:</b>", normal_style))
                story.append(Paragraph(clause.plain_english_explanation, normal_style))
                story.append(Spacer(1, 0.1*inch))
            
            # Why it matters
            if clause.why_it_matters:
                story.append(Paragraph("<b>Why It Matters:</b>", normal_style))
                story.append(Paragraph(clause.why_it_matters, normal_style))
                story.append(Spacer(1, 0.1*inch))
            
            # Risk explanation for medium/high/critical
            if clause.risk_level in ['medium', 'high', 'critical'] and clause.risk_explanation:
                story.append(Paragraph("<b>Risk Analysis:</b>", normal_style))
                story.append(Paragraph(clause.risk_explanation, normal_style))
                story.append(Spacer(1, 0.1*inch))
            
            # Recommendations
            if clause.recommendations:
                story.append(Paragraph("<b>Recommendations:</b>", normal_style))
                for rec in clause.recommendations:
                    story.append(Paragraph(f"• {rec}", normal_style))
                story.append(Spacer(1, 0.1*inch))
            
            story.append(Spacer(1, 0.2*inch))
        
        # Missing Clauses
        if missing_clauses:
            story.append(PageBreak())
            story.append(Paragraph("Recommended Clauses Not Found", heading_style))
            story.append(Spacer(1, 0.1*inch))
            
            for missing in missing_clauses:
                story.append(Paragraph(f"<b>{missing.clause_name}</b>", normal_style))
                story.append(Paragraph(missing.description, normal_style))
                if missing.why_important:
                    story.append(Paragraph(f"<i>Why Important: {missing.why_important}</i>", normal_style))
                story.append(Spacer(1, 0.15*inch))
        
        # Build PDF
        pdf.build(story)
        
        # Save report record
        report = AnalysisReport.query.filter_by(document_id=document_id).first()
        if report:
            report.file_path = filepath
            report.file_size = os.path.getsize(filepath)
            report.generated_at = datetime.utcnow()
        else:
            report = AnalysisReport(
                document_id=document_id,
                file_path=filepath,
                file_size=os.path.getsize(filepath)
            )
            db.session.add(report)
        
        db.session.commit()
        
        return filepath
    
    except Exception as e:
        print(f"PDF generation error: {str(e)}")
        return None
