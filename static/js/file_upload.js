/**
 * File Upload Module
 * Handles secure file uploads with drag & drop, validation, and encryption
 */

let uploadQueue = [];
let currentUpload = null;
let dragCounter = 0;

/**
 * Initialize file upload functionality
 */
function initializeFileUpload() {
    const dropZone = document.getElementById('fileDropZone');
    const fileInput = document.getElementById('fileInput');
    const browseBtn = document.getElementById('browseBtn');

    if (!dropZone || !fileInput) {
        console.error('File upload elements not found');
        return;
    }

    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });

    // Highlight drop zone when dragging over it
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add('drag-active');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('drag-active');
        }, false);
    });

    // Handle dropped files
    dropZone.addEventListener('drop', handleDrop, false);

    // Browse button click
    if (browseBtn) {
        browseBtn.addEventListener('click', () => {
            fileInput.click();
        });
    }

    // File input change
    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });

    console.log('✓ File upload initialized');
}

/**
 * Prevent default drag behaviors
 */
function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

/**
 * Handle drop event
 */
function handleDrop(e) {
    const dt = e.dataTransfer;
    const files = dt.files;
    handleFiles(files);
}

/**
 * Handle selected files
 */
function handleFiles(files) {
    if (files.length === 0) {
        return;
    }

    // Convert FileList to Array
    const filesArray = Array.from(files);

    // Validate each file
    filesArray.forEach(file => {
        const validation = validateFile(file);
        
        if (validation.valid) {
            addToUploadQueue(file);
        } else {
            showAlert(validation.message, 'danger');
        }
    });

    // Start uploading if not already uploading
    if (!currentUpload && uploadQueue.length > 0) {
        processUploadQueue();
    }
}

/**
 * Validate file
 */
function validateFile(file) {
    // Check file size (10MB max)
    const maxSize = 10 * 1024 * 1024; // 10MB
    if (file.size > maxSize) {
        return {
            valid: false,
            message: `File "${file.name}" is too large. Maximum size is 10MB.`
        };
    }

    // Check file type
    const allowedExtensions = ['pdf', 'docx', 'txt', 'png', 'jpg', 'jpeg', 'gif'];
    const fileName = file.name.toLowerCase();
    const extension = fileName.split('.').pop();

    if (!allowedExtensions.includes(extension)) {
        return {
            valid: false,
            message: `File "${file.name}" has unsupported type. Allowed: ${allowedExtensions.join(', ')}`
        };
    }

    // Check if file is empty
    if (file.size === 0) {
        return {
            valid: false,
            message: `File "${file.name}" is empty.`
        };
    }

    return { valid: true, message: 'File is valid' };
}

/**
 * Add file to upload queue
 */
function addToUploadQueue(file) {
    const fileId = Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    
    const fileItem = {
        id: fileId,
        file: file,
        status: 'queued',
        progress: 0
    };

    uploadQueue.push(fileItem);
    
    // Add to UI
    addFileToList(fileItem);
    
    console.log(`Added to queue: ${file.name}`);
}

/**
 * Add file to upload list UI
 */
function addFileToList(fileItem) {
    const uploadList = document.getElementById('uploadList');
    if (!uploadList) return;

    const fileDiv = document.createElement('div');
    fileDiv.id = `file-${fileItem.id}`;
    fileDiv.className = 'upload-item card mb-3 shadow-sm';
    
    fileDiv.innerHTML = `
        <div class="card-body">
            <div class="d-flex align-items-start">
                <div class="file-icon me-3">
                    <i class="bi ${getFileIcon(fileItem.file.name)} fs-2 text-primary"></i>
                </div>
                <div class="flex-grow-1">
                    <h6 class="mb-1 fw-bold">${escapeHtml(fileItem.file.name)}</h6>
                    <small class="text-muted">
                        <i class="bi bi-hdd me-1"></i>${formatFileSize(fileItem.file.size)}
                        <span class="ms-2"><i class="bi bi-file-earmark me-1"></i>${getFileExtension(fileItem.file.name).toUpperCase()}</span>
                    </small>
                    <div class="progress mt-2" style="height: 8px;">
                        <div id="progress-${fileItem.id}" class="progress-bar progress-bar-striped progress-bar-animated bg-primary" 
                             role="progressbar" style="width: 0%"></div>
                    </div>
                    <small id="status-${fileItem.id}" class="text-muted d-block mt-1">
                        <i class="bi bi-clock me-1"></i>Queued for upload...
                    </small>
                </div>
                <button type="button" class="btn btn-sm btn-outline-danger ms-2" 
                        onclick="cancelUpload('${fileItem.id}')" id="cancel-${fileItem.id}">
                    <i class="bi bi-x-lg"></i>
                </button>
            </div>
        </div>
    `;

    uploadList.appendChild(fileDiv);
}

/**
 * Process upload queue
 */
function processUploadQueue() {
    if (uploadQueue.length === 0) {
        currentUpload = null;
        console.log('Upload queue empty');
        return;
    }

    const fileItem = uploadQueue.shift();
    currentUpload = fileItem;

    uploadFile(fileItem);
}

/**
 * Upload file to server
 */
function uploadFile(fileItem) {
    updateUploadStatus(fileItem.id, 'Uploading...', 'info');
    fileItem.status = 'uploading';

    const formData = new FormData();
    formData.append('file', fileItem.file);

    // Create XMLHttpRequest for progress tracking
    const xhr = new XMLHttpRequest();

    // Progress event
    xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
            const percentComplete = (e.loaded / e.total) * 100;
            updateUploadProgress(fileItem.id, percentComplete);
        }
    });

    // Load event (complete)
    xhr.addEventListener('load', () => {
        try {
            const result = JSON.parse(xhr.responseText);
            
            // Check if upload was successful (status 200 and success flag)
            if (xhr.status === 200 && result.success) {
                fileItem.status = 'completed';
                updateUploadStatus(fileItem.id, 'Upload complete!', 'success');
                updateUploadProgress(fileItem.id, 100);
                
                // Remove cancel button
                const cancelBtn = document.getElementById(`cancel-${fileItem.id}`);
                if (cancelBtn) {
                    cancelBtn.remove();
                }

                showAlert(`File "${fileItem.file.name}" uploaded successfully!`, 'success', 3000);

                // Reload file list after delay
                setTimeout(() => {
                    if (typeof loadUserFiles === 'function') {
                        loadUserFiles();
                    }
                    // Remove from upload list
                    removeFileFromList(fileItem.id);
                }, 2000);

            } else if (xhr.status === 200 && !result.success) {
                // Server returned 200 but success is false
                fileItem.status = 'failed';
                updateUploadStatus(fileItem.id, `Failed: ${result.message}`, 'danger');
                showAlert(`Upload failed: ${result.message}`, 'danger');
            } else {
                // Server returned error status
                fileItem.status = 'failed';
                const errorMsg = result.message || `Error: ${xhr.status}`;
                updateUploadStatus(fileItem.id, errorMsg, 'danger');
                showAlert(`Upload failed: ${errorMsg}`, 'danger');
                
                console.error('Upload error response:', result);
            }
        } catch (e) {
            console.error('Parse error:', e, 'Response:', xhr.responseText);
            fileItem.status = 'failed';
            updateUploadStatus(fileItem.id, `Error: ${xhr.status}`, 'danger');
            showAlert(`Upload error: ${xhr.status}`, 'danger');
        }

        // Process next in queue
        processUploadQueue();
    });

    // Error event
    xhr.addEventListener('error', () => {
        fileItem.status = 'failed';
        updateUploadStatus(fileItem.id, 'Network error', 'danger');
        showAlert('Network error during upload', 'danger');
        processUploadQueue();
    });

    // Abort event
    xhr.addEventListener('abort', () => {
        fileItem.status = 'cancelled';
        updateUploadStatus(fileItem.id, 'Upload cancelled', 'warning');
        processUploadQueue();
    });

    // Send request
    xhr.open('POST', '/api/files/upload', true);
    xhr.send(formData);

    // Store XHR for cancellation
    fileItem.xhr = xhr;
}

/**
 * Update upload progress
 */
function updateUploadProgress(fileId, percent) {
    const progressBar = document.getElementById(`progress-${fileId}`);
    if (progressBar) {
        progressBar.style.width = percent + '%';
        progressBar.setAttribute('aria-valuenow', percent);
    }
}

/**
 * Update upload status
 */
function updateUploadStatus(fileId, message, type = 'info') {
    const statusDiv = document.getElementById(`status-${fileId}`);
    if (!statusDiv) return;

    const icons = {
        'info': 'bi-cloud-upload',
        'success': 'bi-check-circle-fill',
        'danger': 'bi-x-circle-fill',
        'warning': 'bi-exclamation-triangle-fill'
    };

    const colors = {
        'info': 'text-primary',
        'success': 'text-success',
        'danger': 'text-danger',
        'warning': 'text-warning'
    };

    statusDiv.innerHTML = `<i class="bi ${icons[type]} me-1"></i>${message}`;
    statusDiv.className = `d-block mt-1 small ${colors[type]}`;
}

/**
 * Cancel upload
 */
function cancelUpload(fileId) {
    // Find in current upload
    if (currentUpload && currentUpload.id === fileId) {
        if (currentUpload.xhr) {
            currentUpload.xhr.abort();
        }
        currentUpload = null;
        removeFileFromList(fileId);
        processUploadQueue();
        return;
    }

    // Find in queue
    const index = uploadQueue.findIndex(item => item.id === fileId);
    if (index !== -1) {
        uploadQueue.splice(index, 1);
        removeFileFromList(fileId);
    }
}

/**
 * Remove file from list
 */
function removeFileFromList(fileId) {
    const fileDiv = document.getElementById(`file-${fileId}`);
    if (fileDiv) {
        fileDiv.style.opacity = '0';
        fileDiv.style.transform = 'translateX(20px)';
        setTimeout(() => {
            fileDiv.remove();
        }, 300);
    }
}

/**
 * Get file icon based on extension
 */
function getFileIcon(filename) {
    const extension = getFileExtension(filename);
    
    const iconMap = {
        'pdf': 'bi-file-pdf-fill',
        'docx': 'bi-file-word-fill',
        'doc': 'bi-file-word-fill',
        'txt': 'bi-file-text-fill',
        'png': 'bi-file-image-fill',
        'jpg': 'bi-file-image-fill',
        'jpeg': 'bi-file-image-fill',
        'gif': 'bi-file-image-fill',
        'zip': 'bi-file-zip-fill'
    };

    return iconMap[extension] || 'bi-file-earmark-fill';
}

/**
 * Get file extension
 */
function getFileExtension(filename) {
    return filename.split('.').pop().toLowerCase();
}

/**
 * Format file size
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

/**
 * Clear upload list
 */
function clearUploadList() {
    const uploadList = document.getElementById('uploadList');
    if (uploadList) {
        uploadList.innerHTML = '';
    }
    uploadQueue = [];
    currentUpload = null;
}

/**
 * Get upload statistics
 */
function getUploadStats() {
    return {
        queueLength: uploadQueue.length,
        currentUpload: currentUpload ? currentUpload.file.name : null,
        uploading: currentUpload !== null
    };
}

/**
 * Preview image file
 */
function previewImageFile(file) {
    if (!file.type.startsWith('image/')) {
        return null;
    }

    const reader = new FileReader();
    
    return new Promise((resolve, reject) => {
        reader.onload = (e) => {
            resolve(e.target.result);
        };
        
        reader.onerror = (e) => {
            reject(e);
        };
        
        reader.readAsDataURL(file);
    });
}

/**
 * Show upload summary
 */
function showUploadSummary(completed, failed) {
    let message = '';
    
    if (completed > 0) {
        message += `${completed} file(s) uploaded successfully. `;
    }
    
    if (failed > 0) {
        message += `${failed} file(s) failed. `;
    }

    if (message) {
        showAlert(message, completed > 0 && failed === 0 ? 'success' : 'warning');
    }
}

// Initialize on document ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeFileUpload);
} else {
    initializeFileUpload();
}

// Debug function
function debugUploadInfo() {
    console.log('=== Upload Debug Info ===');
    console.log('Queue:', uploadQueue);
    console.log('Current:', currentUpload);
    console.log('Stats:', getUploadStats());
    console.log('========================');
}