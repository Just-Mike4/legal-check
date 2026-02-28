import os
import re


def validate_file_type(filename):
    """
    Validate file type by extension
    
    Args:
        filename: Name of the file
    
    Returns:
        (is_valid, error_message)
    """
    if not filename or '.' not in filename:
        return False, "Invalid filename"
    
    ext = filename.rsplit('.', 1)[1].lower()
    allowed_extensions = ['pdf', 'docx']
    
    if ext not in allowed_extensions:
        return False, f"File type '.{ext}' is not supported. Please upload PDF or DOCX files."
    
    return True, None


def validate_file_size(file_size, max_mb=50):
    """
    Validate file size
    
    Args:
        file_size: File size in bytes
        max_mb: Maximum allowed size in MB
    
    Returns:
        (is_valid, error_message)
    """
    if file_size <= 0:
        return False, "File is empty"
    
    max_bytes = max_mb * 1024 * 1024
    if file_size > max_bytes:
        actual_mb = file_size / (1024 * 1024)
        return False, f"File is too large ({actual_mb:.1f}MB). Maximum size is {max_mb}MB."
    
    return True, None


def validate_document_ownership(doc_id, user_id):
    """
    Validate that a user owns a document
    
    Args:
        doc_id: Document ID
        user_id: User ID
    
    Returns:
        (is_valid, error_message, document)
    """
    from app.models import Document
    
    document = Document.query.filter_by(id=doc_id, user_id=user_id).first()
    
    if not document:
        return False, "Document not found or you don't have permission to access it", None
    
    return True, None, document


def sanitize_filename(filename):
    """
    Sanitize filename to prevent security issues
    
    Args:
        filename: Original filename
    
    Returns:
        Sanitized filename
    """
    # Remove path components
    filename = os.path.basename(filename)
    
    # Remove or replace dangerous characters
    filename = re.sub(r'[^\w\s\-\.]', '_', filename)
    
    # Limit length
    name, ext = os.path.splitext(filename)
    if len(name) > 200:
        name = name[:200]
    
    return name + ext


def validate_page_count(page_count, max_pages=50):
    """
    Validate document page count
    
    Args:
        page_count: Number of pages
        max_pages: Maximum allowed pages
    
    Returns:
        (is_valid, error_message)
    """
    if page_count > max_pages:
        return False, f"Document has {page_count} pages. Maximum is {max_pages} pages."
    
    return True, None
