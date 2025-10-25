/**
 * Camera Management Module
 * Handles webcam initialization, frame capture, and video streaming
 */

class CameraManager {
    constructor(videoElement, canvasElement) {
        this.video = videoElement;
        this.canvas = canvasElement;
        this.stream = null;
        this.isStreaming = false;
        this.constraints = {
            video: {
                width: { ideal: 640 },
                height: { ideal: 480 },
                frameRate: { ideal: 60, min: 30 },
                facingMode: 'user'
            },
            audio: false
        };
    }

    /**
     * Initialize camera and start streaming
     */
    async start() {
        try {
            // Check if browser supports getUserMedia
            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                throw new Error('Camera access is not supported in this browser');
            }

            // Request camera access
            this.stream = await navigator.mediaDevices.getUserMedia(this.constraints);
            
            // Set video source
            this.video.srcObject = this.stream;
            
            // Wait for video to be ready
            await new Promise((resolve) => {
                this.video.onloadedmetadata = () => {
                    this.video.play();
                    resolve();
                };
            });

            this.isStreaming = true;
            
            // Setup canvas dimensions
            this.canvas.width = this.video.videoWidth;
            this.canvas.height = this.video.videoHeight;

            console.log('✓ Camera started successfully');
            return { success: true, message: 'Camera started' };

        } catch (error) {
            console.error('Camera initialization error:', error);
            
            let errorMessage = 'Failed to access camera. ';
            
            if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
                errorMessage += 'Please grant camera permission and try again.';
            } else if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
                errorMessage += 'No camera found on this device.';
            } else if (error.name === 'NotReadableError' || error.name === 'TrackStartError') {
                errorMessage += 'Camera is already in use by another application.';
            } else {
                errorMessage += error.message;
            }

            return { success: false, message: errorMessage };
        }
    }

    /**
     * Stop camera streaming
     */
    stop() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => {
                track.stop();
            });
            this.stream = null;
        }

        if (this.video) {
            this.video.srcObject = null;
        }

        this.isStreaming = false;
        console.log('✓ Camera stopped');
    }

    /**
     * Capture current frame from video
     * @returns {string} Base64 encoded image
     */
    captureFrame() {
        if (!this.isStreaming) {
            console.error('Camera is not streaming');
            return null;
        }

        try {
            const ctx = this.canvas.getContext('2d');
            
            // Draw current video frame to canvas
            ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
            
            // Convert to base64 JPEG
            const imageData = this.canvas.toDataURL('image/jpeg', 0.95);
            
            return imageData;

        } catch (error) {
            console.error('Frame capture error:', error);
            return null;
        }
    }

    /**
     * Get video dimensions
     */
    getDimensions() {
        return {
            width: this.video.videoWidth,
            height: this.video.videoHeight
        };
    }

    /**
     * Check if camera is streaming
     */
    isActive() {
        return this.isStreaming;
    }

    /**
     * Get available camera devices
     */
    static async getDevices() {
        try {
            const devices = await navigator.mediaDevices.enumerateDevices();
            const cameras = devices.filter(device => device.kind === 'videoinput');
            return cameras;
        } catch (error) {
            console.error('Error enumerating devices:', error);
            return [];
        }
    }

    /**
     * Switch to specific camera device
     */
    async switchCamera(deviceId) {
        this.stop();
        
        this.constraints.video.deviceId = { exact: deviceId };
        
        return await this.start();
    }
}

/**
 * Overlay Manager for face detection guide
 */
class OverlayManager {
    constructor(canvasElement, videoElement) {
        this.canvas = canvasElement;
        this.video = videoElement;
        this.ctx = canvasElement.getContext('2d');
        this.animationId = null;
    }

    /**
     * Start drawing overlay
     */
    start() {
        const draw = () => {
            this.clear();
            this.drawGuide();
            this.animationId = requestAnimationFrame(draw);
        };
        draw();
    }

    /**
     * Stop drawing overlay
     */
    stop() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
            this.animationId = null;
        }
        this.clear();
    }

    /**
     * Clear canvas
     */
    clear() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    }

    /**
     * Draw face positioning guide
     */
    drawGuide() {
        const width = this.canvas.width;
        const height = this.canvas.height;

        // Calculate guide rectangle (centered, 40% of width, 50% of height)
        const guideWidth = width * 0.4;
        const guideHeight = height * 0.5;
        const guideX = (width - guideWidth) / 2;
        const guideY = (height - guideHeight) / 2;

        // Draw dashed rectangle
        this.ctx.strokeStyle = '#ffffff';
        this.ctx.lineWidth = 3;
        this.ctx.setLineDash([15, 10]);
        this.ctx.strokeRect(guideX, guideY, guideWidth, guideHeight);

        // Draw corner markers
        this.drawCornerMarkers(guideX, guideY, guideWidth, guideHeight);

        // Draw instruction text
        this.ctx.setLineDash([]);
        this.ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
        this.ctx.fillRect(width / 2 - 120, guideY - 50, 240, 40);
        
        this.ctx.fillStyle = '#ffffff';
        this.ctx.font = 'bold 16px Arial';
        this.ctx.textAlign = 'center';
        this.ctx.fillText('Position your face here', width / 2, guideY - 25);
    }

    /**
     * Draw corner markers for guide
     */
    drawCornerMarkers(x, y, w, h) {
        const cornerLength = Math.min(w, h) * 0.15;
        
        this.ctx.strokeStyle = '#00ff00';
        this.ctx.lineWidth = 4;
        this.ctx.setLineDash([]);

        // Top-left
        this.ctx.beginPath();
        this.ctx.moveTo(x, y + cornerLength);
        this.ctx.lineTo(x, y);
        this.ctx.lineTo(x + cornerLength, y);
        this.ctx.stroke();

        // Top-right
        this.ctx.beginPath();
        this.ctx.moveTo(x + w - cornerLength, y);
        this.ctx.lineTo(x + w, y);
        this.ctx.lineTo(x + w, y + cornerLength);
        this.ctx.stroke();

        // Bottom-left
        this.ctx.beginPath();
        this.ctx.moveTo(x, y + h - cornerLength);
        this.ctx.lineTo(x, y + h);
        this.ctx.lineTo(x + cornerLength, y + h);
        this.ctx.stroke();

        // Bottom-right
        this.ctx.beginPath();
        this.ctx.moveTo(x + w - cornerLength, y + h);
        this.ctx.lineTo(x + w, y + h);
        this.ctx.lineTo(x + w, y + h - cornerLength);
        this.ctx.stroke();
    }

    /**
     * Draw face detection rectangle
     */
    drawFaceRect(x, y, w, h, color = '#00ff00') {
        this.ctx.strokeStyle = color;
        this.ctx.lineWidth = 3;
        this.ctx.setLineDash([]);
        this.ctx.strokeRect(x, y, w, h);

        // Draw corners
        const cornerLength = Math.min(w, h) * 0.2;
        this.ctx.lineWidth = 5;

        // Top-left
        this.ctx.beginPath();
        this.ctx.moveTo(x, y + cornerLength);
        this.ctx.lineTo(x, y);
        this.ctx.lineTo(x + cornerLength, y);
        this.ctx.stroke();

        // Top-right
        this.ctx.beginPath();
        this.ctx.moveTo(x + w - cornerLength, y);
        this.ctx.lineTo(x + w, y);
        this.ctx.lineTo(x + w, y + cornerLength);
        this.ctx.stroke();

        // Bottom-left
        this.ctx.beginPath();
        this.ctx.moveTo(x, y + h - cornerLength);
        this.ctx.lineTo(x, y + h);
        this.ctx.lineTo(x + cornerLength, y + h);
        this.ctx.stroke();

        // Bottom-right
        this.ctx.beginPath();
        this.ctx.moveTo(x + w - cornerLength, y + h);
        this.ctx.lineTo(x + w, y + h);
        this.ctx.lineTo(x + w, y + h - cornerLength);
        this.ctx.stroke();
    }

    /**
     * Update canvas size to match video
     */
    updateSize() {
        if (this.video) {
            this.canvas.width = this.video.videoWidth || this.video.clientWidth;
            this.canvas.height = this.video.videoHeight || this.video.clientHeight;
        }
    }

    /**
     * Draw status message
     */
    drawStatus(message, color = '#00ff00') {
        const width = this.canvas.width;
        const height = this.canvas.height;

        // Background
        this.ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
        this.ctx.fillRect(10, 10, 250, 40);

        // Text
        this.ctx.fillStyle = color;
        this.ctx.font = 'bold 14px Arial';
        this.ctx.textAlign = 'left';
        this.ctx.fillText(message, 20, 35);
    }

    /**
     * Draw quality indicator
     */
    drawQualityBadge(score, x, y) {
        const badgeWidth = 80;
        const badgeHeight = 30;

        // Background color based on score
        let bgColor = '#dc3545'; // Red (bad)
        if (score >= 90) {
            bgColor = '#28a745'; // Green (high)
        } else if (score >= 70) {
            bgColor = '#ffc107'; // Yellow (medium)
        }

        // Draw badge
        this.ctx.fillStyle = bgColor;
        this.ctx.fillRect(x, y, badgeWidth, badgeHeight);

        // Draw text
        this.ctx.fillStyle = '#ffffff';
        this.ctx.font = 'bold 12px Arial';
        this.ctx.textAlign = 'center';
        this.ctx.fillText(`Quality: ${score}`, x + badgeWidth / 2, y + 20);
    }

    /**
     * Draw confidence meter
     */
    drawConfidenceMeter(confidence, x, y, width = 200, height = 20) {
        // Background
        this.ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
        this.ctx.fillRect(x, y, width, height);

        // Progress bar color
        let barColor = '#dc3545'; // Red
        if (confidence >= 85) {
            barColor = '#28a745'; // Green
        } else if (confidence >= 70) {
            barColor = '#ffc107'; // Yellow
        }

        // Progress bar
        const barWidth = (confidence / 100) * width;
        this.ctx.fillStyle = barColor;
        this.ctx.fillRect(x, y, barWidth, height);

        // Border
        this.ctx.strokeStyle = '#ffffff';
        this.ctx.lineWidth = 2;
        this.ctx.strokeRect(x, y, width, height);

        // Text
        this.ctx.fillStyle = '#ffffff';
        this.ctx.font = 'bold 12px Arial';
        this.ctx.textAlign = 'center';
        this.ctx.fillText(`${confidence.toFixed(1)}%`, x + width / 2, y + 15);
    }
}

/**
 * Frame Rate Monitor
 */
class FPSMonitor {
    constructor() {
        this.frames = 0;
        this.lastTime = performance.now();
        this.fps = 0;
    }

    update() {
        this.frames++;
        const currentTime = performance.now();
        const elapsed = currentTime - this.lastTime;

        if (elapsed >= 1000) {
            this.fps = Math.round((this.frames * 1000) / elapsed);
            this.frames = 0;
            this.lastTime = currentTime;
        }

        return this.fps;
    }

    getFPS() {
        return this.fps;
    }
}

/**
 * Utility function to resize image
 */
function resizeImage(base64Image, maxWidth = 640, maxHeight = 480) {
    return new Promise((resolve, reject) => {
        const img = new Image();
        
        img.onload = function() {
            const canvas = document.createElement('canvas');
            let width = img.width;
            let height = img.height;

            // Calculate new dimensions
            if (width > height) {
                if (width > maxWidth) {
                    height *= maxWidth / width;
                    width = maxWidth;
                }
            } else {
                if (height > maxHeight) {
                    width *= maxHeight / height;
                    height = maxHeight;
                }
            }

            canvas.width = width;
            canvas.height = height;

            const ctx = canvas.getContext('2d');
            ctx.drawImage(img, 0, 0, width, height);

            resolve(canvas.toDataURL('image/jpeg', 0.95));
        };

        img.onerror = function() {
            reject(new Error('Failed to load image'));
        };

        img.src = base64Image;
    });
}

/**
 * Utility function to check browser compatibility
 */
function checkCameraSupport() {
    const support = {
        getUserMedia: !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia),
        webRTC: !!(window.RTCPeerConnection || window.webkitRTCPeerConnection),
        canvas: !!document.createElement('canvas').getContext,
        result: false,
        message: ''
    };

    if (support.getUserMedia && support.canvas) {
        support.result = true;
        support.message = 'Camera support available';
    } else {
        support.message = 'Camera features not supported in this browser';
    }

    return support;
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        CameraManager,
        OverlayManager,
        FPSMonitor,
        resizeImage,
        checkCameraSupport
    };
}