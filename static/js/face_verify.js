/**
 * Face Verification Module for Login and File Unlock
 * Handles face authentication and liveness detection
 */

let verificationCamera = null;
let verificationOverlay = null;
let verificationAttempts = 0;
let maxAttempts = 5;
let livenessCheckInterval = null;
let confidenceMonitorInterval = null;

/**
 * Initialize camera for login verification
 */
function initializeLoginCamera() {
    const video = document.getElementById('loginVideo');
    const canvas = document.getElementById('loginCanvas');
    const overlayCanvas = document.getElementById('loginOverlay');

    if (!video || !canvas || !overlayCanvas) {
        console.error('Required elements not found');
        return;
    }

    // Check camera support
    const support = checkCameraSupport();
    if (!support.result) {
        showAlert(support.message, 'danger');
        updateLoginStatus('Camera not supported', 'danger');
        return;
    }

    // Create camera manager
    verificationCamera = new CameraManager(video, canvas);
    verificationOverlay = new OverlayManager(overlayCanvas, video);

    updateLoginStatus('Initializing camera...', 'info');
    showLoading('Starting camera...');

    // Start camera
    verificationCamera.start()
        .then(result => {
            hideLoading();
            
            if (result.success) {
                updateLoginStatus('Look at the camera', 'success');
                
                // Update overlay canvas size
                video.addEventListener('loadedmetadata', () => {
                    overlayCanvas.width = video.videoWidth;
                    overlayCanvas.height = video.videoHeight;
                });

                // Start overlay
                verificationOverlay.start();

                // Enable verify button
                document.getElementById('verifyBtn').disabled = false;

                // Start liveness monitoring
                startLivenessMonitoring();

            } else {
                updateLoginStatus(result.message, 'danger');
                showAlert(result.message, 'danger');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Camera start error:', error);
            updateLoginStatus('Camera initialization failed', 'danger');
            showAlert('Failed to start camera', 'danger');
        });
}

/**
 * Stop verification camera
 */
function stopVerificationCamera() {
    if (verificationCamera) {
        verificationCamera.stop();
        verificationCamera = null;
    }

    if (verificationOverlay) {
        verificationOverlay.stop();
        verificationOverlay = null;
    }

    if (livenessCheckInterval) {
        clearInterval(livenessCheckInterval);
        livenessCheckInterval = null;
    }

    if (confidenceMonitorInterval) {
        clearInterval(confidenceMonitorInterval);
        confidenceMonitorInterval = null;
    }

    // Reset liveness detector on server
    fetch('/api/liveness/reset', { method: 'POST' })
        .catch(error => console.error('Liveness reset error:', error));
}

/**
 * Update login status badge
 */
function updateLoginStatus(message, type = 'info') {
    const statusDiv = document.getElementById('loginStatus');
    if (!statusDiv) return;

    const icons = {
        'info': 'bi-camera',
        'success': 'bi-check-circle-fill',
        'warning': 'bi-exclamation-triangle-fill',
        'danger': 'bi-x-circle-fill'
    };

    const colors = {
        'info': '#17a2b8',
        'success': '#28a745',
        'warning': '#ffc107',
        'danger': '#dc3545'
    };

    statusDiv.innerHTML = `<i class="bi ${icons[type]} me-2"></i>${message}`;
    statusDiv.style.background = `rgba(0, 0, 0, 0.7)`;
    statusDiv.style.borderLeft = `4px solid ${colors[type]}`;
}

/**
 * Start liveness monitoring
 */
function startLivenessMonitoring() {
    let movementDetected = false;
    let framesSinceMovement = 0;
    const maxStaticFrames = 30; // ~1 second at 30fps

    livenessCheckInterval = setInterval(() => {
        if (!verificationCamera || !verificationCamera.isActive()) {
            return;
        }

        // Simulate movement detection (in real app, use optical flow)
        // For demo, randomly detect movement
        const randomMovement = Math.random() > 0.7;
        
        if (randomMovement) {
            movementDetected = true;
            framesSinceMovement = 0;
            updateLivenessIndicator('Movement detected ✓', 'success');
        } else {
            framesSinceMovement++;
            
            if (framesSinceMovement > maxStaticFrames) {
                movementDetected = false;
                updateLivenessIndicator('Please move slightly', 'warning');
            }
        }

    }, 500);
}

/**
 * Update liveness indicator
 */
function updateLivenessIndicator(message, type) {
    const indicator = document.getElementById('livenessIndicator');
    if (!indicator) return;

    const colors = {
        'success': '#28a745',
        'warning': '#ffc107',
        'danger': '#dc3545'
    };

    indicator.textContent = message;
    indicator.style.color = colors[type] || '#6c757d';
}

/**
 * Perform login verification
 */
function performLoginVerification() {
    if (!verificationCamera || !verificationCamera.isActive()) {
        showAlert('Camera is not active', 'danger');
        return;
    }

    const username = document.getElementById('loginUsername').value.trim();
    
    if (!username) {
        showAlert('Please enter your username', 'warning');
        return;
    }

    // Disable verify button
    document.getElementById('verifyBtn').disabled = true;

    updateLoginStatus('Verifying your face...', 'info');
    showLoading('Authenticating...');

    // Capture frame
    const frame = verificationCamera.captureFrame();
    
    if (!frame) {
        hideLoading();
        showAlert('Failed to capture frame', 'danger');
        updateLoginStatus('Capture failed', 'danger');
        document.getElementById('verifyBtn').disabled = false;
        return;
    }

    // Send to server
    const data = {
        username: username,
        frame: frame
    };

    fetch('/api/login/verify', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        hideLoading();

        if (result.success) {
            // Success
            updateLoginStatus('Authentication successful!', 'success');
            showAlert(result.message, 'success');
            
            // Show confidence
            if (result.confidence) {
                updateConfidenceMeter(result.confidence);
            }

            // Stop camera
            stopVerificationCamera();

            // Redirect after delay
            setTimeout(() => {
                window.location.href = result.redirect || '/dashboard';
            }, 1500);

        } else {
            // Failed
            verificationAttempts++;
            
            updateLoginStatus('Authentication failed', 'danger');
            showAlert(result.message, 'danger');

            // Show remaining attempts
            if (result.attempts_remaining !== undefined) {
                showAlert(`Attempts remaining: ${result.attempts_remaining}`, 'warning', 3000);
            }

            // Re-enable button if attempts remain
            if (verificationAttempts < maxAttempts && result.attempts_remaining > 0) {
                document.getElementById('verifyBtn').disabled = false;
            } else {
                updateLoginStatus('Maximum attempts reached', 'danger');
                stopVerificationCamera();
            }
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Verification error:', error);
        showAlert('Verification failed. Please try again.', 'danger');
        updateLoginStatus('Network error', 'danger');
        document.getElementById('verifyBtn').disabled = false;
    });
}

/**
 * Update confidence meter display
 */
function updateConfidenceMeter(confidence) {
    const meter = document.getElementById('confidenceMeter');
    const valueSpan = document.getElementById('confidenceValue');
    
    if (!meter || !valueSpan) return;

    // Update value
    valueSpan.textContent = `${confidence.toFixed(1)}%`;

    // Update progress bar
    meter.style.width = confidence + '%';

    // Update color based on confidence
    meter.classList.remove('bg-success', 'bg-warning', 'bg-danger');
    
    if (confidence >= 85) {
        meter.classList.add('bg-success');
    } else if (confidence >= 70) {
        meter.classList.add('bg-warning');
    } else {
        meter.classList.add('bg-danger');
    }

    // Show meter container
    const container = document.getElementById('confidenceMeterContainer');
    if (container) {
        container.style.display = 'block';
    }
}

/**
 * Initialize file unlock verification
 */
function initializeUnlockVerification(fileId) {
    const modal = new bootstrap.Modal(document.getElementById('unlockModal'));
    modal.show();

    // Store file ID
    document.getElementById('unlockModal').dataset.fileId = fileId;

    // Initialize camera after modal is shown
    document.getElementById('unlockModal').addEventListener('shown.bs.modal', function() {
        setTimeout(() => {
            initializeUnlockCamera();
        }, 300);
    }, { once: true });

    // Clean up on modal hide
    document.getElementById('unlockModal').addEventListener('hidden.bs.modal', function() {
        stopUnlockCamera();
    }, { once: true });
}

/**
 * Initialize camera for file unlock
 */
function initializeUnlockCamera() {
    const video = document.getElementById('unlockVideo');
    const canvas = document.getElementById('unlockCanvas');
    const overlayCanvas = document.getElementById('unlockOverlay');

    if (!video || !canvas || !overlayCanvas) {
        console.error('Required elements not found');
        return;
    }

    // Create camera manager
    verificationCamera = new CameraManager(video, canvas);
    verificationOverlay = new OverlayManager(overlayCanvas, video);

    updateUnlockStatus('Initializing camera...', 'info');

    // Start camera
    verificationCamera.start()
        .then(result => {
            if (result.success) {
                updateUnlockStatus('Ready to verify', 'success');
                
                // Update overlay canvas size
                video.addEventListener('loadedmetadata', () => {
                    overlayCanvas.width = video.videoWidth;
                    overlayCanvas.height = video.videoHeight;
                });

                // Start overlay
                verificationOverlay.start();

                // Enable unlock button
                document.getElementById('unlockVerifyBtn').disabled = false;

            } else {
                updateUnlockStatus(result.message, 'danger');
                showAlert(result.message, 'danger');
            }
        })
        .catch(error => {
            console.error('Camera start error:', error);
            updateUnlockStatus('Camera initialization failed', 'danger');
        });
}

/**
 * Stop unlock camera
 */
function stopUnlockCamera() {
    if (verificationCamera) {
        verificationCamera.stop();
        verificationCamera = null;
    }

    if (verificationOverlay) {
        verificationOverlay.stop();
        verificationOverlay = null;
    }
}

/**
 * Update unlock status
 */
function updateUnlockStatus(message, type = 'info') {
    const statusDiv = document.getElementById('unlockStatus');
    if (!statusDiv) return;

    const icons = {
        'info': 'bi-camera',
        'success': 'bi-check-circle-fill',
        'warning': 'bi-exclamation-triangle-fill',
        'danger': 'bi-x-circle-fill'
    };

    const colors = {
        'info': '#17a2b8',
        'success': '#28a745',
        'warning': '#ffc107',
        'danger': '#dc3545'
    };

    statusDiv.innerHTML = `<i class="bi ${icons[type]} me-2"></i>${message}`;
    statusDiv.style.background = `rgba(0, 0, 0, 0.7)`;
    statusDiv.style.borderLeft = `4px solid ${colors[type]}`;
}

/**
 * Perform file unlock verification
 */
function performUnlockVerification() {
    if (!verificationCamera || !verificationCamera.isActive()) {
        showAlert('Camera is not active', 'danger');
        return;
    }

    const fileId = document.getElementById('unlockModal').dataset.fileId;
    
    if (!fileId) {
        showAlert('File ID not found', 'danger');
        return;
    }

    // Disable button
    document.getElementById('unlockVerifyBtn').disabled = true;

    updateUnlockStatus('Verifying your face...', 'info');
    showLoading('Verifying...');

    // Capture frame
    const frame = verificationCamera.captureFrame();
    
    if (!frame) {
        hideLoading();
        showAlert('Failed to capture frame', 'danger');
        updateUnlockStatus('Capture failed', 'danger');
        document.getElementById('unlockVerifyBtn').disabled = false;
        return;
    }

    // Send to server
    const data = {
        file_id: fileId,
        frame: frame
    };

    fetch('/api/files/unlock', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        hideLoading();

        if (result.success) {
            // Success
            updateUnlockStatus('File unlocked!', 'success');
            showAlert(result.message, 'success');

            // Close modal
            setTimeout(() => {
                const modal = bootstrap.Modal.getInstance(document.getElementById('unlockModal'));
                modal.hide();

                // Reload file list
                if (typeof loadUserFiles === 'function') {
                    loadUserFiles();
                }
            }, 1000);

        } else {
            // Failed
            updateUnlockStatus('Verification failed', 'danger');
            showAlert(result.message, 'danger');
            document.getElementById('unlockVerifyBtn').disabled = false;
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Unlock error:', error);
        showAlert('Unlock failed. Please try again.', 'danger');
        updateUnlockStatus('Network error', 'danger');
        document.getElementById('unlockVerifyBtn').disabled = false;
    });
}

/**
 * Retry verification
 */
function retryVerification() {
    verificationAttempts = 0;
    updateLoginStatus('Ready to verify', 'info');
    document.getElementById('verifyBtn').disabled = false;
    
    // Hide confidence meter
    const container = document.getElementById('confidenceMeterContainer');
    if (container) {
        container.style.display = 'none';
    }
}

/**
 * Show verification tips
 */
function showVerificationTips() {
    const tips = [
        'Ensure your face is well-lit',
        'Look directly at the camera',
        'Remove glasses if possible',
        'Keep your face still',
        'Make subtle movements for liveness detection'
    ];

    let tipHTML = '<ul class="list-unstyled mb-0">';
    tips.forEach(tip => {
        tipHTML += `<li><i class="bi bi-lightbulb text-warning me-2"></i>${tip}</li>`;
    });
    tipHTML += '</ul>';

    const tipsDiv = document.getElementById('verificationTips');
    if (tipsDiv) {
        tipsDiv.innerHTML = tipHTML;
        tipsDiv.style.display = 'block';
    }
}

/**
 * Hide verification tips
 */
function hideVerificationTips() {
    const tipsDiv = document.getElementById('verificationTips');
    if (tipsDiv) {
        tipsDiv.style.display = 'none';
    }
}

/**
 * Get verification statistics
 */
function getVerificationStats() {
    return {
        attempts: verificationAttempts,
        maxAttempts: maxAttempts,
        remainingAttempts: maxAttempts - verificationAttempts,
        cameraActive: verificationCamera ? verificationCamera.isActive() : false
    };
}

// Auto-cleanup on page unload
window.addEventListener('beforeunload', function() {
    stopVerificationCamera();
    stopUnlockCamera();
});

// Debug function
function debugVerificationInfo() {
    console.log('=== Verification Debug Info ===');
    console.log('Stats:', getVerificationStats());
    console.log('Camera active:', verificationCamera ? verificationCamera.isActive() : false);
    console.log('==============================');
}