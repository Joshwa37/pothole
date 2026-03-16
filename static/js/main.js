/* ================================================================
   main.js — Upload, progress & video replay logic
   ================================================================ */

(function () {
    "use strict";

    // ── DOM refs ──────────────────────────────────────────────────
    const uploadCard      = document.getElementById("upload-card");
    const fileInput       = document.getElementById("file-input");
    const progressCtn     = document.getElementById("progress-container");
    const progressBar     = document.getElementById("progress-bar");
    const progressPct     = document.getElementById("progress-pct");
    const progressFile    = document.getElementById("progress-filename");
    const progressStatus  = document.getElementById("progress-status");
    const resultsSection  = document.getElementById("results-section");
    const uploadSection   = document.getElementById("upload-section");
    const originalVideo   = document.getElementById("original-video");
    const processedVideo  = document.getElementById("processed-video");
    const statFrames      = document.getElementById("stat-frames");
    const statDetected    = document.getElementById("stat-detected");
    const statTotal       = document.getElementById("stat-total");
    const btnNew          = document.getElementById("btn-new");

    // ── Drag & drop ──────────────────────────────────────────────
    ["dragenter", "dragover"].forEach(evt =>
        uploadCard.addEventListener(evt, e => {
            e.preventDefault();
            uploadCard.classList.add("drag-over");
        })
    );
    ["dragleave", "drop"].forEach(evt =>
        uploadCard.addEventListener(evt, e => {
            e.preventDefault();
            uploadCard.classList.remove("drag-over");
        })
    );

    uploadCard.addEventListener("drop", e => {
        const file = e.dataTransfer.files[0];
        if (file) handleFile(file);
    });

    uploadCard.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => {
        if (fileInput.files[0]) handleFile(fileInput.files[0]);
    });

    // ── "Analyze Another" button ─────────────────────────────────
    btnNew.addEventListener("click", () => {
        resultsSection.classList.remove("visible");
        uploadSection.style.display = "";
        progressCtn.classList.remove("visible");
        uploadCard.style.display = "";
        fileInput.value = "";
    });

    // ── Upload handler ───────────────────────────────────────────
    function handleFile(file) {
        // Show progress, hide upload card
        uploadCard.style.display = "none";
        progressCtn.classList.add("visible");
        progressFile.textContent = file.name;
        progressPct.textContent = "0%";
        progressBar.style.width = "0%";
        progressStatus.textContent = "Uploading…";

        const formData = new FormData();
        formData.append("video", file);

        const xhr = new XMLHttpRequest();
        xhr.open("POST", "/upload");

        // ── Upload progress ──────────────────────────────────────
        xhr.upload.addEventListener("progress", e => {
            if (e.lengthComputable) {
                const pct = Math.round((e.loaded / e.total) * 100);
                progressBar.style.width = pct + "%";
                progressPct.textContent = pct + "%";
                if (pct >= 100) {
                    progressStatus.textContent = "Processing video… this may take a moment ⏳";
                }
            }
        });

        // ── Response ─────────────────────────────────────────────
        xhr.addEventListener("load", () => {
            if (xhr.status === 200) {
                const data = JSON.parse(xhr.responseText);
                showResults(data);
            } else {
                let msg = "Upload failed.";
                try { msg = JSON.parse(xhr.responseText).error; } catch (_) {}
                showToast(msg);
                resetUpload();
            }
        });

        xhr.addEventListener("error", () => {
            showToast("Network error — please try again.");
            resetUpload();
        });

        xhr.send(formData);
    }

    // ── Show results ─────────────────────────────────────────────
    function showResults(data) {
    uploadSection.style.display = "none";

    // Force refresh by adding timestamp
    originalVideo.src  = data.original_video + "?t=" + Date.now();
    processedVideo.src = data.processed_video + "?t=" + Date.now();

    originalVideo.load();
    processedVideo.load();

    statFrames.textContent   = data.stats.total_frames.toLocaleString();
    statDetected.textContent = data.stats.frames_with_detections.toLocaleString();
    statTotal.textContent    = data.stats.total_detections.toLocaleString();

    resultsSection.classList.add("visible");
}

    // ── Reset upload card ────────────────────────────────────────
    function resetUpload() {
        progressCtn.classList.remove("visible");
        uploadCard.style.display = "";
        fileInput.value = "";
    }

    // ── Toast notification ───────────────────────────────────────
    function showToast(msg) {
        let toast = document.querySelector(".toast");
        if (!toast) {
            toast = document.createElement("div");
            toast.className = "toast";
            document.body.appendChild(toast);
        }
        toast.textContent = msg;
        requestAnimationFrame(() => toast.classList.add("visible"));
        setTimeout(() => {
            toast.classList.remove("visible");
        }, 4000);
    }
})();
