function initCamera(options) {
    const video = document.querySelector(options.videoEl);
    const canvas = document.querySelector(options.canvasEl);
    const status = document.querySelector(options.statusEl);
    const form = document.querySelector(options.formEl);
    const submitBtn = document.querySelector(options.submitBtnEl);
    const overlay = document.querySelector(options.overlayEl);
    const resultEl = document.querySelector(options.resultEl);
    const notificationEl = document.querySelector(options.notificationEl);
    
    let stream;
    let verificationInterval;

    async function startCamera() {
        try {
            if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
                stream = await navigator.mediaDevices.getUserMedia({ video: { width: 1280, height: 720 } });
                video.srcObject = stream;
                status.textContent = "Camera is active.";
                if (options.mode === 'verify') {
                    startVerificationLoop();
                }
            } else {
                status.textContent = "getUserMedia not supported on your browser!";
                showNotification('error', 'Camera access is not supported on this browser.');
            }
        } catch (err) {
            status.textContent = "Error accessing camera: " + err.message;
            showNotification('error', 'Could not access the camera. Please grant permission and refresh.');
        }
    }

    function captureFrame() {
        if (!stream) return null;
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const context = canvas.getContext('2d');
        context.drawImage(video, 0, 0, canvas.width, canvas.height);
        return canvas.toDataURL('image/jpeg', 0.9);
    }
    
    function showNotification(type, message) {
        if (!notificationEl) return;
        notificationEl.textContent = message;
        notificationEl.className = 'fixed top-5 right-5 p-4 rounded-md text-white max-w-sm shadow-lg';
        if (type === 'success') {
            notificationEl.classList.add('bg-green-600');
        } else {
            notificationEl.classList.add('bg-red-600');
        }
        notificationEl.classList.remove('hidden');
        setTimeout(() => {
            notificationEl.classList.add('hidden');
        }, 5000);
    }

    async function handleRegistration(event) {
        event.preventDefault();
        const patientName = document.querySelector('#patient-name').value;
        if (!patientName) {
            showNotification('error', 'Patient name is required.');
            return;
        }

        const imageData = captureFrame();
        if (!imageData) {
            showNotification('error', 'Could not capture image from camera.');
            return;
        }

        overlay.classList.remove('hidden');
        submitBtn.disabled = true;

        try {
            const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
            const response = await fetch(options.endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({ name: patientName, image: imageData })
            });
            const result = await response.json();
            if (response.ok) {
                showNotification('success', result.message);
                form.reset();
                 setTimeout(() => {
                    window.location.href = '/dashboard';
                }, 2000);
            } else {
                showNotification('error', result.message || 'Registration failed.');
            }
        } catch (err) {
            showNotification('error', 'An error occurred while connecting to the server.');
        } finally {
            overlay.classList.add('hidden');
            submitBtn.disabled = false;
        }
    }
    
    async function verifyFrame() {
        const imageData = captureFrame();
        if (!imageData) return;

        try {
            const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
            const response = await fetch(options.endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({ image: imageData })
            });
            const result = await response.json();
            updateVerificationUI(result);
        } catch (err) {
            updateVerificationUI({ status: 'error', message: 'Connection to server failed.' });
        }
    }
    
    function updateVerificationUI(result) {
        const spinner = overlay.querySelector('#spinner');
        const overlayText = overlay.querySelector('#overlay-text');

        if (result.status === 'success') {
            const patient = result.patient;
            resultEl.innerHTML = `
                <div class="bg-green-500/20 border border-green-500/30 p-6 rounded-lg text-center">
                    <i data-lucide="check-circle" class="w-16 h-16 mx-auto text-green-400 mb-4"></i>
                    <h3 class="text-xl font-bold text-white">Match Found</h3>
                    <p class="text-green-300">${result.message}</p>
                </div>
                <div class="mt-4 text-sm text-gray-300 space-y-2">
                    <p><strong>Name:</strong> ${patient.name}</p>
                    <p><strong>ID:</strong> ${patient.unique_identifier}</p>
                    <p><strong>Status:</strong> <span class="status-badge ${patient.treatment_status.toLowerCase()}">${patient.treatment_status}</span></p>
                </div>
            `;
            lucide.createIcons();
            spinner.style.display = 'none';
            overlayText.textContent = 'Match Found!';
            overlay.style.backgroundColor = 'rgba(22, 163, 74, 0.7)'; // Green overlay
            clearInterval(verificationInterval);
            setTimeout(() => {
                window.location.href = '/dashboard';
            }, 5000);

        } else {
            resultEl.innerHTML = `
                 <div class="text-center text-gray-400 py-8">
                    <i data-lucide="search" class="w-16 h-16 mx-auto mb-4"></i>
                    <p>${result.message || 'No match found. Retrying...'}</p>
                </div>
            `;
            lucide.createIcons();
            spinner.style.display = 'block';
            overlayText.textContent = 'Verifying...';
            overlay.style.backgroundColor = 'rgba(0, 0, 0, 0.5)';
        }
    }
    
    function startVerificationLoop() {
        if (verificationInterval) clearInterval(verificationInterval);
        verificationInterval = setInterval(verifyFrame, 2000); // Verify every 2 seconds
    }

    startCamera();

    if (options.mode === 'register' && form) {
        form.addEventListener('submit', handleRegistration);
    }
}
