/**
 * Dashboard Module
 * Handles file management, display, and user interactions
 */

let userFiles = [];
let autoRefreshInterval = null;
let selectedFileId = null;

/**
 * Initialize dashboard
 */
function initializeDashboard() {
    console.log('Initializing dashboard...');

    // Load user files
    loadUserFiles();

    // Setup event listeners
    setupEventListeners();

    // Start auto-refresh (every 30 seconds)
    startAutoRefresh(30000);

    console.log('✓ Dashboard initialized');
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    // Refresh button
    const refreshBtn = document.getElementById('refreshFilesBtn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => {
            loadUserFiles();
        });
    }

    // Search/filter input
    const searchInput = document.getElementById('fileSearch');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            filterFiles(e.target.value);
        });
    }

    // Sort options
    const sortSelect = document.getElementById('sortFiles');
    if (sortSelect) {
        sortSelect.addEventListener('change', (e) => {
            sortFiles(e.target.value);
        });
    }
}

/**
 * Load user files from server
 */
function loadUserFiles() {
    showLoading('Loading your files...');

    fetch('/api/files/list', {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();

        if (data.success) {
            userFiles = data.files || [];
            displayFiles(userFiles);
            updateDashboardStats(userFiles);
        } else {
            showAlert(data.message || 'Failed to load files', 'danger');
            displayEmptyState();
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Error loading files:', error);
        showAlert('Failed to load files. Please try again.', 'danger');
        displayEmptyState();
    });
}

/**
 * Display files in the list
 */
function displayFiles(files) {
    const fileList = document.getElementById('fileList');
    
    if (!fileList) {
        console.error('File list element not found');
        return;
    }

    // Clear existing content
    fileList.innerHTML = '';

    if (!files || files.length === 0) {
        displayEmptyState();
        return;
    }

    // Create file cards
    files.forEach(file => {
        const fileCard = createFileCard(file);
        fileList.appendChild(fileCard);
    });

    console.log(`Displayed ${files.length} files`);
}

/**
 * Create file card element
 */
function createFileCard(file) {
    const card = document.createElement('div');
    card.className = 'col-md-6 col-lg-4 mb-4';
    card.dataset.fileId = file.id;
    card.dataset.fileName = file.original_filename.toLowerCase();

    const lockIcon = file.is_locked ? 'bi-lock-fill text-danger' : 'bi-unlock-fill text-success';
    const lockText = file.is_locked ? 'Locked' : 'Unlocked';
    const lockBadgeClass = file.is_locked ? 'bg-danger' : 'bg-success';

    card.innerHTML = `
        <div class="card h-100 shadow-sm file-card ${file.is_locked ? 'locked' : 'unlocked'}">
            <div class="card-body">
                <div class="d-flex align-items-start mb-3">
                    <div class="file-icon me-3">
                        <i class="bi ${getFileIcon(file.original_filename)} fs-1 text-primary"></i>
                    </div>
                    <div class="flex-grow-1">
                        <h6 class="card-title mb-1 fw-bold text-truncate" title="${escapeHtml(file.original_filename)}">
                            ${escapeHtml(file.original_filename)}
                        </h6>
                        <span class="badge ${lockBadgeClass} mb-2">
                            <i class="bi ${lockIcon} me-1"></i>${lockText}
                        </span>
                    </div>
                </div>

                <div class="file-info mb-3">
                    <small class="text-muted d-block mb-1">
                        <i class="bi bi-hdd me-1"></i>
                        <strong>Size:</strong> ${file.file_size_mb} MB (${formatFileSize(file.file_size)})
                    </small>
                    <small class="text-muted d-block mb-1">
                        <i class="bi bi-file-earmark me-1"></i>
                        <strong>Type:</strong> ${file.file_type.toUpperCase()}
                    </small>
                    <small class="text-muted d-block mb-1">
                        <i class="bi bi-calendar-plus me-1"></i>
                        <strong>Uploaded:</strong> ${formatDate(file.uploaded_at)}
                    </small>
                    ${file.last_accessed ? `
                        <small class="text-muted d-block">
                            <i class="bi bi-clock-history me-1"></i>
                            <strong>Last Access:</strong> ${formatDate(file.last_accessed)}
                        </small>
                    ` : ''}
                </div>

                <div class="file-actions d-grid gap-2">
                    ${file.is_locked ? `
                        <button class="btn btn-primary btn-sm" onclick="unlockFile(${file.id})">
                            <i class="bi bi-unlock me-1"></i>Unlock File
                        </button>
                    ` : `
                        <div class="btn-group" role="group">
                            <button class="btn btn-success btn-sm" onclick="downloadFile(${file.id})">
                                <i class="bi bi-download me-1"></i>Download
                            </button>
                            ${isPreviewable(file.file_type) ? `
                                <button class="btn btn-info btn-sm" onclick="previewFile(${file.id})">
                                    <i class="bi bi-eye me-1"></i>Preview
                                </button>
                            ` : ''}
                        </div>
                        <button class="btn btn-warning btn-sm" onclick="lockFile(${file.id})">
                            <i class="bi bi-lock me-1"></i>Lock File
                        </button>
                    `}
                    <button class="btn btn-danger btn-sm" onclick="deleteFile(${file.id}, '${escapeHtml(file.original_filename)}')">
                        <i class="bi bi-trash me-1"></i>Delete
                    </button>
                </div>
            </div>
        </div>
    `;

    return card;
}

/**
 * Display empty state
 */
function displayEmptyState() {
    const fileList = document.getElementById('fileList');
    if (!fileList) return;

    fileList.innerHTML = `
        <div class="col-12">
            <div class="text-center py-5">
                <i class="bi bi-inbox display-1 text-muted mb-3"></i>
                <h4 class="text-muted">No files yet</h4>
                <p class="text-muted">Upload your first file to get started</p>
                <button class="btn btn-primary" onclick="document.getElementById('fileInput').click()">
                    <i class="bi bi-cloud-upload me-2"></i>Upload File
                </button>
            </div>
        </div>
    `;
}

/**
 * Check if file type is previewable
 */
function isPreviewable(fileType) {
    const previewableTypes = ['png', 'jpg', 'jpeg', 'gif', 'txt'];
    return previewableTypes.includes(fileType.toLowerCase());
}

/**
 * Unlock file with face verification
 */
function unlockFile(fileId) {
    selectedFileId = fileId;
    
    // Initialize unlock verification modal
    if (typeof initializeUnlockVerification === 'function') {
        initializeUnlockVerification(fileId);
    } else {
        console.error('initializeUnlockVerification function not found');
        showAlert('Unlock functionality not available', 'danger');
    }
}

/**
 * Download file
 */
function downloadFile(fileId) {
    showLoading('Preparing download...');

    // Create download link
    const downloadUrl = `/api/files/download/${fileId}`;
    
    fetch(downloadUrl, {
        method: 'GET'
    })
    .then(response => {
        // Check if response is successful
        if (!response.ok) {
            // Try to parse as JSON for error message
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                return response.json().then(data => {
                    throw new Error(data.message || `Download failed (${response.status})`);
                });
            } else {
                throw new Error(`Download failed with status ${response.status}`);
            }
        }
        
        // Get filename from Content-Disposition header
        const contentDisposition = response.headers.get('Content-Disposition');
        let filename = 'download';
        
        if (contentDisposition) {
            // Handle both quoted and unquoted filenames
            const filenameMatch = contentDisposition.match(/filename\*?=(?:UTF-8'')?(?:"([^"]*)"|([^;,\s]*))/);
            if (filenameMatch) {
                filename = filenameMatch[1] || filenameMatch[2];
                // Decode URI component if needed
                try {
                    filename = decodeURIComponent(filename);
                } catch (e) {
                    // Keep original filename if decoding fails
                }
            }
        }
        
        return response.blob().then(blob => ({ blob, filename }));
    })
    .then(({ blob, filename }) => {
        hideLoading();
        
        // Verify blob is not empty
        if (blob.size === 0) {
            throw new Error('Downloaded file is empty');
        }
        
        // Create download link
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        
        // Cleanup
        setTimeout(() => {
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        }, 100);
        
        showAlert('File downloaded successfully!', 'success', 3000);
    })
    .catch(error => {
        hideLoading();
        console.error('Download error:', error);
        showAlert(error.message || 'Download failed. Please try again.', 'danger');
    });
}

/**
 * Preview file
 */
function previewFile(fileId) {
    showLoading('Loading preview...');

    fetch(`/api/files/preview/${fileId}`, {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();

        if (data.success) {
            showPreviewModal(data);
        } else {
            showAlert(data.message || 'Preview failed', 'danger');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Preview error:', error);
        showAlert('Preview failed. Please try again.', 'danger');
    });
}

/**
 * Show preview modal
 */
function showPreviewModal(data) {
    const modal = new bootstrap.Modal(document.getElementById('previewModal'));
    const previewContent = document.getElementById('previewContent');
    const previewTitle = document.getElementById('previewModalLabel');

    if (!previewContent || !previewTitle) {
        console.error('Preview modal elements not found');
        return;
    }

    previewTitle.textContent = data.filename;

    if (data.preview_type === 'image') {
        previewContent.innerHTML = `
            <img src="${data.data}" class="img-fluid rounded" alt="Preview">
        `;
    } else if (data.preview_type === 'text') {
        previewContent.innerHTML = `
            <pre class="bg-light p-3 rounded" style="max-height: 500px; overflow-y: auto;">${escapeHtml(data.data)}</pre>
        `;
    } else {
        previewContent.innerHTML = `
            <div class="alert alert-info">
                <i class="bi bi-info-circle me-2"></i>Preview not available for this file type.
            </div>
        `;
    }

    modal.show();
}

/**
 * Lock file
 */
function lockFile(fileId) {
    if (!confirm('Are you sure you want to lock this file?')) {
        return;
    }

    showLoading('Locking file...');

    fetch(`/api/files/lock/${fileId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();

        if (data.success) {
            showAlert(data.message, 'success', 3000);
            loadUserFiles(); // Reload file list
        } else {
            showAlert(data.message || 'Failed to lock file', 'danger');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Lock error:', error);
        showAlert('Failed to lock file', 'danger');
    });
}

/**
 * Delete file
 */
function deleteFile(fileId, filename) {
    if (!confirm(`Are you sure you want to permanently delete "${filename}"?\n\nThis action cannot be undone.`)) {
        return;
    }

    showLoading('Deleting file...');

    fetch(`/api/files/delete/${fileId}`, {
        method: 'DELETE',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();

        if (data.success) {
            showAlert(data.message, 'success', 3000);
            loadUserFiles(); // Reload file list
        } else {
            showAlert(data.message || 'Failed to delete file', 'danger');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Delete error:', error);
        showAlert('Failed to delete file', 'danger');
    });
}

/**
 * Filter files
 */
function filterFiles(searchTerm) {
    const term = searchTerm.toLowerCase().trim();
    
    if (!term) {
        // Show all files
        displayFiles(userFiles);
        return;
    }

    // Filter files
    const filtered = userFiles.filter(file => {
        return file.original_filename.toLowerCase().includes(term) ||
               file.file_type.toLowerCase().includes(term);
    });

    displayFiles(filtered);

    // Show message if no results
    if (filtered.length === 0) {
        const fileList = document.getElementById('fileList');
        if (fileList) {
            fileList.innerHTML = `
                <div class="col-12">
                    <div class="alert alert-info">
                        <i class="bi bi-search me-2"></i>
                        No files found matching "${escapeHtml(searchTerm)}"
                    </div>
                </div>
            `;
        }
    }
}

/**
 * Sort files
 */
function sortFiles(sortBy) {
    let sorted = [...userFiles];

    switch(sortBy) {
        case 'name-asc':
            sorted.sort((a, b) => a.original_filename.localeCompare(b.original_filename));
            break;
        case 'name-desc':
            sorted.sort((a, b) => b.original_filename.localeCompare(a.original_filename));
            break;
        case 'size-asc':
            sorted.sort((a, b) => a.file_size - b.file_size);
            break;
        case 'size-desc':
            sorted.sort((a, b) => b.file_size - a.file_size);
            break;
        case 'date-asc':
            sorted.sort((a, b) => new Date(a.uploaded_at) - new Date(b.uploaded_at));
            break;
        case 'date-desc':
            sorted.sort((a, b) => new Date(b.uploaded_at) - new Date(a.uploaded_at));
            break;
        default:
            break;
    }

    displayFiles(sorted);
}

/**
 * Update dashboard statistics
 */
function updateDashboardStats(files) {
    // Total files
    const totalFilesElem = document.getElementById('totalFiles');
    if (totalFilesElem) {
        totalFilesElem.textContent = files.length;
    }

    // Total storage
    const totalStorage = files.reduce((sum, file) => sum + file.file_size, 0);
    const totalStorageElem = document.getElementById('totalStorage');
    if (totalStorageElem) {
        totalStorageElem.textContent = formatFileSize(totalStorage);
    }

    // Locked files
    const lockedFiles = files.filter(f => f.is_locked).length;
    const lockedFilesElem = document.getElementById('lockedFiles');
    if (lockedFilesElem) {
        lockedFilesElem.textContent = lockedFiles;
    }

    // Unlocked files
    const unlockedFiles = files.filter(f => !f.is_locked).length;
    const unlockedFilesElem = document.getElementById('unlockedFiles');
    if (unlockedFilesElem) {
        unlockedFilesElem.textContent = unlockedFiles;
    }
}

/**
 * Start auto-refresh
 */
function startAutoRefresh(interval = 30000) {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }

    autoRefreshInterval = setInterval(() => {
        loadUserFiles();
    }, interval);

    console.log(`Auto-refresh started (${interval}ms)`);
}

/**
 * Stop auto-refresh
 */
function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
        console.log('Auto-refresh stopped');
    }
}

/**
 * Get file icon (duplicate from file_upload.js for standalone use)
 */
function getFileIcon(filename) {
    const extension = filename.split('.').pop().toLowerCase();
    
    const iconMap = {
        'pdf': 'bi-file-pdf-fill',
        'docx': 'bi-file-word-fill',
        'doc': 'bi-file-word-fill',
        'txt': 'bi-file-text-fill',
        'png': 'bi-file-image-fill',
        'jpg': 'bi-file-image-fill',
        'jpeg': 'bi-file-image-fill',
        'gif': 'bi-file-image-fill'
    };

    return iconMap[extension] || 'bi-file-earmark-fill';
}

/**
 * Escape HTML (duplicate for standalone use)
 */
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return String(text).replace(/[&<>"']/g, m => map[m]);
}

// Initialize dashboard on page load
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeDashboard);
} else {
    initializeDashboard();
}

// Stop auto-refresh on page unload
window.addEventListener('beforeunload', stopAutoRefresh);

// Debug function
function debugDashboard() {
    console.log('=== Dashboard Debug Info ===');
    console.log('Total files:', userFiles.length);
    console.log('Auto-refresh:', autoRefreshInterval !== null);
    console.log('Selected file:', selectedFileId);
    console.log('===========================');
}