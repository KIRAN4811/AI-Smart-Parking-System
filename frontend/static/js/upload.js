/**
 * Upload Page Integration Script (Phase 3.2)
 * Manages file selection, client preview, validation, and POST /api/v1/predict integration.
 */

document.addEventListener('DOMContentLoaded', () => {
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');
    const previewContainer = document.getElementById('preview-container');
    const previewImg = document.getElementById('preview-img');
    const fileNameEl = document.getElementById('file-name');
    const fileSizeEl = document.getElementById('file-size');
    const btnDetect = document.getElementById('btn-detect');
    const btnClear = document.getElementById('btn-clear');
    const errorCard = document.getElementById('error-card');
    const errorMessageEl = document.getElementById('error-message');

    let currentFile = null;

    if (!dropzone || !fileInput) return;

    // Trigger file input click
    dropzone.addEventListener('click', () => fileInput.click());

    // Drag and drop event handlers
    ['dragenter', 'dragover'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.remove('dragover');
        });
    });

    dropzone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            handleFileSelect(fileInput.files[0]);
        }
    });

    if (btnClear) {
        btnClear.addEventListener('click', clearFileSelection);
    }

    function handleFileSelect(file) {
        hideError();
        const allowedExtensions = ['jpg', 'jpeg', 'png'];
        const ext = file.name.split('.').pop().toLowerCase();

        if (!allowedExtensions.includes(ext)) {
            showError(`Invalid file format '.${ext}'. Please upload a valid JPG, JPEG, or PNG image.`);
            return;
        }

        currentFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImg.src = e.target.result;
            fileNameEl.textContent = file.name;
            fileSizeEl.textContent = (file.size / (1024 * 1024)).toFixed(2) + ' MB';
            previewContainer.style.display = 'block';
            dropzone.style.display = 'none';
        };
        reader.readAsDataURL(file);
    }

    function clearFileSelection() {
        currentFile = null;
        fileInput.value = '';
        previewContainer.style.display = 'none';
        dropzone.style.display = 'block';
        hideError();
    }

    function showError(message) {
        if (errorCard && errorMessageEl) {
            errorMessageEl.textContent = message;
            errorCard.style.display = 'block';
        } else {
            alert(message);
        }
    }

    function hideError() {
        if (errorCard) {
            errorCard.style.display = 'none';
        }
    }

    // Submit File to FastAPI Prediction API
    if (btnDetect) {
        btnDetect.addEventListener('click', async () => {
            if (!currentFile) {
                showError('Please select a parking lot image first.');
                return;
            }

            hideError();
            setLoadingState(true);

            const formData = new FormData();
            formData.append('file', currentFile);

            try {
                const response = await fetch('/api/v1/predict', {
                    method: 'POST',
                    body: formData,
                });

                if (!response.ok) {
                    const errData = await response.json().catch(() => ({}));
                    throw new Error(errData.detail || errData.message || `Server returned error status ${response.status}`);
                }

                const result = await response.json();
                
                if (result && result.success !== false) {
                    // Store prediction result in sessionStorage
                    sessionStorage.setItem('parking_prediction_result', JSON.stringify(result));
                    // Redirect to Results Page
                    window.location.href = '/results';
                } else {
                    throw new Error('Prediction failed to return valid detection data.');
                }

            } catch (error) {
                console.error('Upload Prediction Error:', error);
                showError(`Prediction failed: ${error.message || 'Network timeout or backend server unavailable.'}`);
                setLoadingState(false);
            }
        });
    }

    function setLoadingState(isLoading) {
        if (!btnDetect) return;
        if (isLoading) {
            btnDetect.disabled = true;
            btnDetect.innerHTML = '⏳ Analyzing Image...';
            btnDetect.style.opacity = '0.75';
        } else {
            btnDetect.disabled = false;
            btnDetect.innerHTML = '🔍 Detect Parking';
            btnDetect.style.opacity = '1';
        }
    }
});
