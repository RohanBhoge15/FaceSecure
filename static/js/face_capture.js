/**
 * Face Capture Module for Registration
 * Handles multi-frame face enrollment process
 */

let registrationCamera = null;
let registrationOverlay = null;
let capturedFrames = [];
let captureInterval = null;
let frameCaptureTimes = [];
let qualityCheckInterval = null;

/**
 * Initialize camera for registration
 */
function initializeRegistrationCamera() {
    const video = document.getElementById('registrationVideo');
    const canvas = document.getElementById('registrationCanvas');
    const overlayCanvas = document.getElementById('overlayCanvas');

    if (!video || !canvas || !overlayCanvas) {
        console.error('Required elements not found');
        return;
    }

    // Check camera support
    const support = checkCameraSupport();
    if (!support.result) {
        showAlert(support.message, 'danger');
        updateDetectionStatus('Camera not supported', 'danger');
        return;
    }

    // Create camera manager
    registrationCamera = new CameraManager(video, canvas);
    registrationOverlay = new OverlayManager(overlayCanvas, video);

    updateDetectionStatus('Initializing camera...', 'info');

    // Start camera
    registrationCamera.start()
        .then(result => {
            if (result.success) {
                updateDetectionStatus('Camera ready - Position your face', 'success');
                
                // Update overlay canvas size
                video.addEventListener('loadedmetadata', () => {
                    overlayCanvas.width = video.videoWidth;
                    overlayCanvas.height = video.videoHeight;
                });

                // Start overlay
                registrationOverlay.start();

                // Enable capture button
                document.getElementById('captureBtn').disabled = false;

                // Show quality indicators
                document.getElementById('qualityIndicators').style.display = 'flex';

                // Start quality monitoring
                startQualityMonitoring();

            } else {
                updateDetectionStatus(result.message, 'danger');
                showAlert(result.message, 'danger');
            }
        })
        .catch(error => {
            console.error('Camera start error:', error);
            updateDetectionStatus('Camera initialization failed', 'danger');
            showAlert('Failed to start camera', 'danger');
        });
}

/**
 * Stop registration camera
 */
function stopRegistrationCamera() {
    if (registrationCamera) {
        registrationCamera.stop();
        registrationCamera = null;
    }

    if (registrationOverlay) {
        registrationOverlay.stop();
        registrationOverlay = null;
    }

    if (captureInterval) {
        clearInterval(captureInterval);
        captureInterval = null;
    }

    if (qualityCheckInterval) {
        clearInterval(qualityCheckInterval);
        qualityCheckInterval = null;
    }

    capturedFrames = [];
    frameCaptureTimes = [];
}

/**
 * Update detection status badge
 */
function updateDetectionStatus(message, type = 'info') {
    const statusDiv = document.getElementById('detectionStatus');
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
 * Start quality monitoring
 */
function startQualityMonitoring() {
    // Check quality every 500ms
    qualityCheckInterval = setInterval(() => {
        if (!registrationCamera || !registrationCamera.isActive()) {
            return;
        }

        // Simulate quality checks (in real app, this would analyze the actual frame)
        // For demo, we'll use random values that tend towards good quality
        const brightness = Math.floor(Math.random() * 40 + 60); // 60-100
        const sharpness = Math.floor(Math.random() * 40 + 60);
        const contrast = Math.floor(Math.random() * 40 + 60);
        const quality = Math.floor((brightness + sharpness + contrast) / 3);

        updateQualityIndicator('brightnessStatus', brightness, 'Brightness');
        updateQualityIndicator('sharpnessStatus', sharpness, 'Sharpness');
        updateQualityIndicator('contrastStatus', contrast, 'Contrast');
        updateQualityIndicator('qualityStatus', quality, 'Overall');

    }, 500);
}

/**
 * Update quality indicator
 */
function updateQualityIndicator(elementId, value, label) {
    const element = document.getElementById(elementId);
    if (!element) return;

    let status = 'Low';
    let colorClass = 'text-danger';
    let parentCard = element.closest('.quality-card');

    if (value >= 80) {
        status = 'Good';
        colorClass = 'text-success';
        if (parentCard) {
            parentCard.className = 'quality-card text-center p-3 border rounded good';
        }
    } else if (value >= 60) {
        status = 'Fair';
        colorClass = 'text-warning';
        if (parentCard) {
            parentCard.className = 'quality-card text-center p-3 border rounded warning';
        }
    } else {
        if (parentCard) {
            parentCard.className = 'quality-card text-center p-3 border rounded bad';
        }
    }

    element.innerHTML = `<span class="${colorClass} fw-bold">${status}</span>`;
}

/**
 * Start frame capture process
 */
function startCapture() {
    if (!registrationCamera || !registrationCamera.isActive()) {
        showAlert('Camera is not active', 'danger');
        return;
    }

    // Reset
    capturedFrames = [];
    frameCaptureTimes = [];

    // Disable capture button
    document.getElementById('captureBtn').disabled = true;

    // Hide instructions
    document.getElementById('enrollmentInstructions').style.display = 'none';

    // Show progress
    document.getElementById('captureProgress').style.display = 'block';

    updateDetectionStatus('Capturing frames... Hold still!', 'warning');
    updateCaptureProgress(0);

    // Capture 5 frames over 3 seconds
    const totalFrames = 5;
    const captureDuration = 3000; // 3 seconds
    const frameInterval = captureDuration / (totalFrames - 1);

    let frameCount = 0;

    // Capture first frame immediately
    captureAndStoreFrame();
    frameCount++;
    updateCaptureProgress(frameCount);

    // Capture remaining frames at intervals
    captureInterval = setInterval(() => {
        if (frameCount >= totalFrames) {
            clearInterval(captureInterval);
            completeCapture();
            return;
        }

        captureAndStoreFrame();
        frameCount++;
        updateCaptureProgress(frameCount);

    }, frameInterval);
}

/**
 * Capture and store a single frame
 */
function captureAndStoreFrame() {
    if (!registrationCamera) return;

    const frame = registrationCamera.captureFrame();
    if (frame) {
        capturedFrames.push(frame);
        frameCaptureTimes.push(Date.now());
        
        // Visual feedback
        flashScreen();
        
        console.log(`Frame ${capturedFrames.length} captured`);
    }
}

/**
 * Flash screen for capture feedback
 */
function flashScreen() {
    const overlay = document.getElementById('overlayCanvas');
    if (!overlay) return;

    const ctx = overlay.getContext('2d');
    
    // White flash
    ctx.fillStyle = 'rgba(255, 255, 255, 0.5)';
    ctx.fillRect(0, 0, overlay.width, overlay.height);

    // Clear after 100ms
    setTimeout(() => {
        ctx.clearRect(0, 0, overlay.width, overlay.height);
        if (registrationOverlay) {
            registrationOverlay.drawGuide();
        }
    }, 100);
}

/**
 * Update capture progress bar
 */
function updateCaptureProgress(frameCount) {
    const totalFrames = 5;
    const percentage = (frameCount / totalFrames) * 100;

    const progressBar = document.getElementById('progressBar');
    const frameCountBadge = document.getElementById('frameCount');

    if (progressBar) {
        progressBar.style.width = percentage + '%';
        progressBar.innerHTML = `<span class="fw-bold">${Math.round(percentage)}%</span>`;
    }

    if (frameCountBadge) {
        frameCountBadge.textContent = `${frameCount}/${totalFrames}`;
    }
}

/**
 * Complete capture and submit to server
 */
function completeCapture() {
    updateDetectionStatus('Processing frames...', 'info');
    showLoading('Processing face enrollment...');

    // Get form data
    const username = document.getElementById('username').value.trim();
    const email = document.getElementById('email').value.trim();

    // Prepare data
    const data = {
        username: username,
        email: email,
        frames: capturedFrames
    };

    // Submit to server
    fetch('/api/register/enroll', {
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
            showAlert(result.message, 'success');
            updateDetectionStatus('Enrollment successful!', 'success');

            // Complete registration
            setTimeout(() => {
                completeRegistration(result);
            }, 500);

        } else {
            showAlert(result.message, 'danger');
            updateDetectionStatus('Enrollment failed', 'danger');

            // Reset for retry
            setTimeout(() => {
                resetCapture();
            }, 2000);
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Enrollment error:', error);
        showAlert('Enrollment failed. Please try again.', 'danger');
        updateDetectionStatus('Network error', 'danger');

        // Reset for retry
        setTimeout(() => {
            resetCapture();
        }, 2000);
    });
}

/**
 * Reset capture interface for retry
 */
function resetCapture() {
    capturedFrames = [];
    frameCaptureTimes = [];

    // Hide progress
    document.getElementById('captureProgress').style.display = 'none';

    // Show instructions
    document.getElementById('enrollmentInstructions').style.display = 'block';

    // Enable capture button
    document.getElementById('captureBtn').disabled = false;

    // Reset progress
    updateCaptureProgress(0);

    updateDetectionStatus('Ready to capture - Try again', 'info');
}

/**
 * Preview captured frames (optional debugging)
 */
function previewCapturedFrames() {
    if (capturedFrames.length === 0) {
        console.log('No frames captured');
        return;
    }

    console.log(`Captured ${capturedFrames.length} frames:`);
    capturedFrames.forEach((frame, index) => {
        console.log(`Frame ${index + 1}:`, frame.substring(0, 50) + '...');
    });
}

/**
 * Calculate time between frames
 */
function getFrameTimings() {
    if (frameCaptureTimes.length < 2) {
        return [];
    }

    const timings = [];
    for (let i = 1; i < frameCaptureTimes.length; i++) {
        const diff = frameCaptureTimes[i] - frameCaptureTimes[i - 1];
        timings.push(diff);
    }

    return timings;
}

/**
 * Validate frame quality (client-side check)
 */
function validateFrameQuality(frameBase64) {
    // Basic checks
    if (!frameBase64 || frameBase64.length < 1000) {
        return { valid: false, reason: 'Frame data too small' };
    }

    // Check if it's a valid base64 image
    if (!frameBase64.startsWith('data:image/')) {
        return { valid: false, reason: 'Invalid image format' };
    }

    return { valid: true, reason: 'OK' };
}

/**
 * Estimate frame quality score
 */
function estimateFrameQuality(frameBase64) {
    // This is a simplified quality estimation
    // In a real application, this would analyze the actual image data
    
    const size = frameBase64.length;
    
    // Larger size generally means better quality (more detail)
    let score = 50;
    
    if (size > 100000) score = 90;
    else if (size > 75000) score = 80;
    else if (size > 50000) score = 70;
    else if (size > 25000) score = 60;
    
    return score;
}

// Auto-cleanup on page unload
window.addEventListener('beforeunload', function() {
    stopRegistrationCamera();
});

// Debug function (can be called from console)
function debugCaptureInfo() {
    console.log('=== Registration Capture Debug Info ===');
    console.log('Camera active:', registrationCamera ? registrationCamera.isActive() : false);
    console.log('Frames captured:', capturedFrames.length);
    console.log('Frame timings (ms):', getFrameTimings());
    console.log('======================================');
}