// LegalCheck - Frontend JavaScript

// --- Drag & Drop Upload Functionality ---
document.addEventListener('DOMContentLoaded', function() {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const analyzeBtn = document.getElementById('analyze-btn');
    const uploadProgress = document.getElementById('upload-progress');
    const progressBar = document.getElementById('progress-bar');

    if (dropZone && fileInput) {
        // Prevent default drag behaviors
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, preventDefaults, false);
            document.body.addEventListener(eventName, preventDefaults, false);
        });

        function preventDefaults(e) {
            e.preventDefault();
            e.stopPropagation();
        }

        // Highlight drop zone on drag
        ['dragenter', 'dragover'].forEach(eventName => {
            dropZone.addEventListener(eventName, highlight, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, unhighlight, false);
        });

        function highlight(e) {
            dropZone.classList.add('border-indigo-600', 'bg-indigo-50');
        }

        function unhighlight(e) {
            dropZone.classList.remove('border-indigo-600', 'bg-indigo-50');
        }

        // Handle dropped files
        dropZone.addEventListener('drop', handleDrop, false);

        function handleDrop(e) {
            const dt = e.dataTransfer;
            const files = dt.files;
            
            if (files.length > 0) {
                fileInput.files = files;
                showFilePreview(files[0]);
            }
        }

        // Handle click on drop zone to open file picker
        dropZone.addEventListener('click', function() {
            fileInput.click();
        });

        // Handle file selection via input
        fileInput.addEventListener('change', function(e) {
            if (this.files.length > 0) {
                showFilePreview(this.files[0]);
            }
        });

        function showFilePreview(file) {
            const filePreview = document.getElementById('file-preview');
            const fileName = document.getElementById('file-name');
            const fileSize = document.getElementById('file-size');
            const fileIcon = document.getElementById('file-icon');
            const fileTypeBadge = document.getElementById('file-type-badge');

            if (!filePreview) return;

            // Validate file type
            const ext = file.name.split('.').pop().toLowerCase();
            if (!['pdf', 'docx'].includes(ext)) {
                showError('Unsupported file type. Please upload a PDF or DOCX file.');
                return;
            }

            // Show file name and size
            fileName.textContent = file.name;
            const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
            fileSize.textContent = `${sizeMB} MB`;

            // Set icon color based on file type
            if (ext === 'pdf') {
                fileIcon.className = 'flex-shrink-0 h-12 w-12 rounded-lg flex items-center justify-center bg-red-100 dark:bg-red-900/30';
                fileIcon.innerHTML = '<span class="material-icons text-red-500 text-3xl">picture_as_pdf</span>';
                fileTypeBadge.textContent = 'PDF';
                fileTypeBadge.className = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400';
            } else {
                fileIcon.className = 'flex-shrink-0 h-12 w-12 rounded-lg flex items-center justify-center bg-blue-100 dark:bg-blue-900/30';
                fileIcon.innerHTML = '<span class="material-icons text-blue-500 text-3xl">description</span>';
                fileTypeBadge.textContent = 'DOCX';
                fileTypeBadge.className = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400';
            }

            // Show preview, hide drop zone
            dropZone.classList.add('hidden');
            filePreview.classList.remove('hidden');

            // Enable analyze button
            if (analyzeBtn) {
                analyzeBtn.disabled = false;
            }
        }

        function clearFileSelection() {
            const filePreview = document.getElementById('file-preview');
            fileInput.value = '';
            if (filePreview) filePreview.classList.add('hidden');
            dropZone.classList.remove('hidden');
            if (analyzeBtn) {
                analyzeBtn.disabled = true;
            }
        }

        // Remove file button
        const removeFileBtn = document.getElementById('remove-file-btn');
        if (removeFileBtn) {
            removeFileBtn.addEventListener('click', function(e) {
                e.stopPropagation();
                clearFileSelection();
            });
        }

        // Handle analyze button
        if (analyzeBtn) {
            analyzeBtn.addEventListener('click', uploadDocument);
        }
    }

    // Document upload with progress
    async function uploadDocument() {
        const fileInput = document.getElementById('file-input');
        const docType = document.getElementById('document-type')?.value;
        
        if (!fileInput || !fileInput.files.length) {
            showError('Please select a file');
            return;
        }

        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        if (docType) {
            formData.append('document_type', docType);
        }

        // Show progress
        if (uploadProgress) {
            uploadProgress.classList.remove('hidden');
        }
        const btnIcon = document.getElementById('analyze-btn-icon');
        const btnText = document.getElementById('analyze-btn-text');
        if (analyzeBtn) {
            analyzeBtn.disabled = true;
            if (btnIcon) btnIcon.classList.remove('hidden');
            if (btnText) btnText.textContent = 'Uploading...';
        }

        try {
            const xhr = new XMLHttpRequest();
            
            // Track upload progress
            xhr.upload.addEventListener('progress', function(e) {
                if (e.lengthComputable) {
                    const percentComplete = Math.round((e.loaded / e.total) * 100);
                    if (progressBar) {
                        progressBar.style.width = percentComplete + '%';
                    }
                    const progPercent = document.getElementById('progress-percent');
                    if (progPercent) {
                        progPercent.textContent = percentComplete + '%';
                    }
                }
            });

            // Handle completion
            xhr.addEventListener('load', function() {
                if (xhr.status === 200) {
                    const data = JSON.parse(xhr.responseText);
                    if (data.success && data.document_id) {
                        // Show success state briefly before redirect
                        if (progressBar) progressBar.style.width = '100%';
                        const progLabel = document.getElementById('progress-label');
                        const progPercent = document.getElementById('progress-percent');
                        if (progLabel) progLabel.textContent = 'Upload complete! Starting analysis...';
                        if (progPercent) progPercent.textContent = '100%';
                        if (btnText) btnText.textContent = 'Redirecting...';
                        
                        setTimeout(() => {
                            window.location.href = `/analyzing/${data.document_id}`;
                        }, 500);
                    } else {
                        showError(data.error || 'Upload failed');
                        resetUploadForm();
                    }
                } else {
                    try {
                        const data = JSON.parse(xhr.responseText);
                        showError(data.error || 'Upload failed');
                    } catch(e) {
                        showError('Upload failed. Please try again.');
                    }
                    resetUploadForm();
                }
            });

            xhr.addEventListener('error', function() {
                showError('Network error occurred');
                resetUploadForm();
            });

            xhr.open('POST', '/api/documents/upload');
            xhr.send(formData);

        } catch (error) {
            console.error('Upload error:', error);
            showError('An error occurred during upload');
            resetUploadForm();
        }
    }

    function resetUploadForm() {
        if (uploadProgress) {
            uploadProgress.classList.add('hidden');
        }
        if (progressBar) {
            progressBar.style.width = '0%';
        }
        const btnIcon = document.getElementById('analyze-btn-icon');
        const btnText = document.getElementById('analyze-btn-text');
        if (analyzeBtn) {
            analyzeBtn.disabled = false;
            if (btnIcon) btnIcon.classList.add('hidden');
            if (btnText) btnText.textContent = 'Analyze Document';
        }
        // Restore drop zone
        const filePreview = document.getElementById('file-preview');
        const dropZone = document.getElementById('drop-zone');
        if (filePreview) filePreview.classList.add('hidden');
        if (dropZone) dropZone.classList.remove('hidden');
    }

    // --- Document Status Polling ---
    const statusElement = document.getElementById('analysis-status');
    const docIdElement = document.getElementById('document-id');
    
    if (statusElement && docIdElement) {
        const documentId = docIdElement.value;
        pollStatus(documentId);
    }

    function pollStatus(documentId) {
        const interval = setInterval(async () => {
            try {
                const response = await fetch(`/api/documents/${documentId}/status`);
                const data = await response.json();
                
                if (data.status === 'completed') {
                    clearInterval(interval);
                    window.location.href = `/analysis/${documentId}`;
                } else if (data.status === 'failed') {
                    clearInterval(interval);
                    showError(data.processing_error || 'Analysis failed');
                }
            } catch (error) {
                console.error('Status poll error:', error);
            }
        }, 5000); // Poll every 5 seconds
    }

    // --- Delete Document ---
    window.deleteDocument = async function(docId) {
        if (!confirm('Are you sure you want to delete this document? This cannot be undone.')) {
            return;
        }

        try {
            const response = await fetch(`/api/documents/${docId}`, {
                method: 'DELETE'
            });

            const data = await response.json();
            
            if (data.success) {
                // Remove card from DOM
                const card = document.querySelector(`[data-doc-id="${docId}"]`);
                if (card) {
                    card.remove();
                }
                showSuccess('Document deleted successfully');
            } else {
                showError(data.error || 'Failed to delete document');
            }
        } catch (error) {
            console.error('Delete error:', error);
            showError('An error occurred');
        }
    };

    // --- Smooth Scroll Navigation ---
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const href = this.getAttribute('href');
            if (href !== '#') {
                e.preventDefault();
                const target = document.querySelector(href);
                if (target) {
                    target.scrollIntoView({behavior: 'smooth', block: 'start'});
                }
            }
        });
    });

    // --- Settings Form ---
    const settingsForm = document.getElementById('settings-form');
    if (settingsForm) {
        settingsForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const preferences = {
                email_notifications: document.getElementById('email_notifications')?.checked || false,
                auto_delete_after_30_days: document.getElementById('auto_delete')?.checked || false,
                show_technical_details: document.getElementById('show_technical')?.checked || false
            };

            try {
                const response = await fetch('/api/settings', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({preferences})
                });

                const data = await response.json();
                
                if (data.success) {
                    showSuccess('Settings updated successfully');
                } else {
                    showError(data.error || 'Failed to update settings');
                }
            } catch (error) {
                console.error('Settings error:', error);
                showError('An error occurred');
            }
        });
    }

    // --- Compare Documents ---
    const compareBtn = document.getElementById('compare-btn');
    if (compareBtn) {
        compareBtn.addEventListener('click', async function() {
            const doc1 = document.getElementById('doc1-select')?.value;
            const doc2 = document.getElementById('doc2-select')?.value;
            
            if (!doc1 || !doc2) {
                showError('Please select two documents');
                return;
            }

            if (doc1 === doc2) {
                showError('Please select different documents');
                return;
            }

            this.disabled = true;
            this.textContent = 'Comparing...';

            try {
                const response = await fetch('/api/compare', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({doc1_id: doc1, doc2_id: doc2})
                });

                const data = await response.json();
                
                if (data.doc1 && data.doc2) {
                    displayComparisonResults(data);
                } else {
                    showError(data.error || 'Comparison failed');
                }
            } catch (error) {
                console.error('Compare error:', error);
                showError('An error occurred');
            } finally {
                this.disabled = false;
                this.textContent = 'Compare Documents';
            }
        });
    }

    function displayComparisonResults(data) {
        const resultsDiv = document.getElementById('comparison-results');
        if (!resultsDiv) return;

        resultsDiv.classList.remove('hidden');
        resultsDiv.scrollIntoView({behavior: 'smooth'});
    }

    // --- Utility Functions ---
    function showError(message) {
        showFlash(message, 'error');
    }

    function showSuccess(message) {
        showFlash(message, 'success');
    }

    function showFlash(message, type) {
        // Create flash message element
        const flash = document.createElement('div');
        flash.className = `fixed top-4 right-4 px-6 py-4 rounded-lg shadow-lg z-50 ${
            type === 'error' ? 'bg-red-500 text-white' : 'bg-green-500 text-white'
        }`;
        flash.textContent = message;
        
        document.body.appendChild(flash);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            flash.style.opacity = '0';
            flash.style.transition = 'opacity 0.5s';
            setTimeout(() => flash.remove(), 500);
        }, 5000);
    }
});
