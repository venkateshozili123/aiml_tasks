const video = document.getElementById('webcam');
const countdownOverlay = document.getElementById('countdown-overlay');
const countdownNumber = document.getElementById('countdown-number');
const statusText = document.getElementById('status-text');
const successModal = document.getElementById('success-modal');

let isProcessing = false;

// 1. Initialize Webcam
async function init() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        video.srcObject = stream;
        startScanner();
    } catch (err) {
        console.error(err);
        statusText.innerText = "CAMERA ERROR: " + err.message;
    }
}

// 2. The Main Loop
async function startScanner() {
    if (isProcessing) return;

    // Show Countdown
    countdownOverlay.classList.remove('hidden');
    let count = 3;
    countdownNumber.innerText = count;

    const timer = setInterval(async () => {
        count--;
        countdownNumber.innerText = count;

        if (count <= 0) {
            clearInterval(timer);
            countdownOverlay.classList.add('hidden');
            await captureAndRecognize();
        }
    }, 1000);
}

// 3. Capture & Send to FastAPI
async function captureAndRecognize() {
    isProcessing = true;
    statusText.innerText = "RECOGNIZING...";

    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    const imageData = canvas.toDataURL('image/jpeg');

    try {
        const response = await fetch('/api/recognize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: imageData })
        });

        const data = await response.json();
        handleResponse(data);

    } catch (err) {
        statusText.innerText = "NETWORK ERROR";
        setTimeout(startScanner, 3000);
    }
}

// 4. Handle Results
function handleResponse(data) {
    if (data.status === "success") {
        showSuccess(data);
    } else if (data.status === "duplicate") {
        statusText.innerText = "ALREADY MARKED";
        alert(`${data.name}, you are already marked today.`);
        setTimeout(startScanner, 3000);
    } else if (data.status === "unauthorized") {
        statusText.innerText = "UNKNOWN FACE";
        alert("Access Denied: Unrecognized face.");
        setTimeout(startScanner, 3000);
    } else {
        statusText.innerText = "NO FACE DETECTED";
        setTimeout(startScanner, 2000);
    }
    isProcessing = false;
}

function showSuccess(data) {
    document.getElementById('res-name').innerText = data.name;
    document.getElementById('res-role').innerText = data.role;
    document.getElementById('res-class').innerText = data.class;
    document.getElementById('res-time').innerText = data.time;
    document.getElementById('res-photo').src = data.photo;

    successModal.classList.remove('hidden');

    let timeLeft = 5;
    const modalTimer = setInterval(() => {
        timeLeft--;
        document.getElementById('modal-close-timer').innerText = `Closing in ${timeLeft}...`;
        if (timeLeft <= 0) {
            clearInterval(modalTimer);
            successModal.classList.add('hidden');
            startScanner();
        }
    }, 1000);
}

// Clock logic
setInterval(() => {
    document.getElementById('live-clock').innerText = new Date().toLocaleTimeString();
}, 1000);

init();
