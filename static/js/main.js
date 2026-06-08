// Low-Light Enhancer - Frontend Application
(function () {
    const state = {
        filename: "",
        fileType: "",
        method: "clahe",
        resultFilename: "",
        processing: false
    };

    const $ = (s) => document.querySelector(s);
    const $$ = (s) => document.querySelectorAll(s);

    const uploadZone = $("#uploadZone");
    const uploadPanel = $("#uploadPanel");
    const fileInput = $("#fileInput");
    const workspace = $("#workspace");
    const methodBtns = $$(".method-btn");
    const originalImg = $("#originalImg");
    const originalVideo = $("#originalVideo");
    const resultImg = $("#resultImg");
    const resultVideo = $("#resultVideo");
    const originalPlaceholder = $("#originalPlaceholder");
    const resultPlaceholder = $("#resultPlaceholder");
    const processBtn = $("#processBtn");
    const autoBtn = $("#autoBtn");
    const analyzeBtn = $("#analyzeBtn");
    const downloadBtn = $("#downloadBtn");
    const resetBtn = $("#resetBtn");
    const progressBar = $("#progressBar");
    const progressFill = $("#progressFill");
    const methodLabel = $("#methodLabel");
    const analysisCard = $("#analysisCard");

    const claheParams = $("#claheParams");
    const gammaParams = $("#gammaParams");

    function updateParamVisibility() {
        const m = state.method;
        claheParams.classList.toggle("hidden", m !== "clahe" && m !== "he" && m !== "msrcr");
        gammaParams.classList.toggle("hidden", m !== "gamma");
    }

    methodBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            methodBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            state.method = btn.dataset.method;
            updateParamVisibility();
        });
    });

    ["#clipLimit", "#tileGrid", "#gamma", "#alpha", "#beta"].forEach(id => {
        const el = $(id); if (!el) return;
        el.addEventListener("input", () => {
            const valEl = $("#" + id.replace("#", "") + "Val");
            if (valEl) valEl.textContent = el.value;
        });
    });

    // ── Upload ──
    uploadZone.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length) handleFile(e.target.files[0]);
    });
    uploadZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        uploadZone.classList.add("drag-over");
    });
    uploadZone.addEventListener("dragleave", () => {
        uploadZone.classList.remove("drag-over");
    });
    uploadZone.addEventListener("drop", (e) => {
        e.preventDefault();
        uploadZone.classList.remove("drag-over");
        if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
    });

    async function handleFile(file) {
        const ext = file.name.split(".").pop().toLowerCase();
        const imgExts = ["png", "jpg", "jpeg", "bmp", "tiff", "tif", "webp"];
        const vidExts = ["mp4", "avi", "mov", "mkv", "wmv", "flv"];
        let fileType = imgExts.includes(ext) ? "image" : vidExts.includes(ext) ? "video" : null;
        if (!fileType) { alert("Unsupported format"); return; }

        const form = new FormData();
        form.append("file", file);
        form.append("type", fileType);

        const r = await fetch("/upload", { method: "POST", body: form });
        const data = await r.json();
        if (data.error) { alert(data.error); return; }

        state.filename = data.filename;
        state.fileType = data.type;
        state.resultFilename = "";

        const previewUrl = "/preview/" + state.filename + "?t=" + Date.now();
        if (state.fileType === "image") {
            originalImg.src = previewUrl;
            originalImg.hidden = false;
            originalVideo.hidden = true;
        } else {
            originalVideo.src = previewUrl;
            originalVideo.hidden = false;
            originalImg.hidden = true;
        }
        originalPlaceholder.hidden = true;
        resultImg.hidden = true;
        resultVideo.hidden = true;
        resultPlaceholder.hidden = false;
        progressBar.classList.add("hidden");

        uploadPanel.classList.add("hidden");
        workspace.classList.remove("hidden");
        downloadBtn.disabled = true;
        analysisCard.classList.add("hidden");

        // Auto-analyze on upload
        if (state.fileType === "image") {
            runAnalyze();
        }
    }

    // ── Analyze ──
    async function runAnalyze() {
        if (!state.filename || state.fileType !== "image") return;
        try {
            const r = await fetch("/analyze", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ filename: state.filename })
            });
            const data = await r.json();
            if (data.error) return;

            // Update analysis card
            analysisCard.classList.remove("hidden");
            $("#acLevel").textContent = data.brightness_level;
            $("#acMean").textContent = data.mean;
            $("#acStd").textContent = data.std;
            $("#acDark").textContent = (data.dark_ratio * 100).toFixed(1) + "%";
            $("#acMethod").textContent = data.method.toUpperCase();

            // Highlight recommended method
            methodBtns.forEach(b => {
                b.classList.toggle("active", b.dataset.method === data.method);
            });
            state.method = data.method;
            updateParamVisibility();

            // Apply recommended params
            if (data.clip_limit !== undefined) {
                $("#clipLimit").value = data.clip_limit;
                $("#clipVal").textContent = data.clip_limit;
            }
            if (data.tile_grid_size !== undefined) {
                $("#tileGrid").value = data.tile_grid_size;
                $("#tileVal").textContent = data.tile_grid_size;
            }
            if (data.gamma !== undefined) {
                $("#gamma").value = data.gamma;
                $("#gammaVal").textContent = data.gamma;
            }
            if (data.alpha !== undefined) {
                $("#alpha").value = data.alpha;
                $("#alphaVal").textContent = data.alpha;
            }
            if (data.beta !== undefined) {
                $("#beta").value = data.beta;
                $("#betaVal").textContent = data.beta;
            }
        } catch (e) {
            // silent fail
        }
    }

    analyzeBtn.addEventListener("click", runAnalyze);

    // ── Process ──
    processBtn.addEventListener("click", () => doProcess(false));
    autoBtn.addEventListener("click", () => doProcess(true));

    async function doProcess(auto) {
        if (!state.filename || state.processing) return;
        state.processing = true;
        processBtn.disabled = true;
        autoBtn.disabled = true;
        autoBtn.textContent = "Processing...";
        processBtn.textContent = "Processing...";

        if (state.fileType === "video") {
            progressBar.classList.remove("hidden");
            progressFill.style.width = "0%";
        }

        let url, body;
        if (auto && state.fileType === "image") {
            url = "/auto_enhance";
            body = JSON.stringify({ filename: state.filename });
        } else {
            url = "/process";
            body = JSON.stringify({
                filename: state.filename,
                method: state.method,
                clip_limit: parseFloat($("#clipLimit")?.value || 3.0),
                tile_grid_size: parseInt($("#tileGrid")?.value || 8),
                gamma: parseFloat($("#gamma")?.value || 1.5),
                alpha: parseFloat($("#alpha")?.value || 1.3),
                beta: parseFloat($("#beta")?.value || 40.0)
            });
        }

        const r = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: body
        });
        const data = await r.json();

        if (data.error) {
            alert(data.error);
        } else {
            state.resultFilename = data.result_filename;
            const resultUrl = "/preview/" + state.resultFilename + "?t=" + Date.now();

            if (state.fileType === "image") {
                resultImg.src = resultUrl;
                resultImg.hidden = false;
                resultVideo.hidden = true;
            } else {
                resultVideo.src = resultUrl;
                resultVideo.hidden = false;
                resultImg.hidden = true;
                pollProgress(state.filename);
            }

            resultPlaceholder.hidden = true;
            downloadBtn.disabled = false;

            let label = "(" + (data.method || state.method).toUpperCase() + ")";
            if (data.analysis) {
                label += " [auto]";
            }
            methodLabel.textContent = label;

            // If auto, show analysis
            if (data.analysis) {
                const a = data.analysis;
                analysisCard.classList.remove("hidden");
                $("#acLevel").textContent = a.brightness_level;
                $("#acMean").textContent = a.mean;
                $("#acStd").textContent = a.std;
                $("#acDark").textContent = (a.dark_ratio * 100).toFixed(1) + "%";
                $("#acMethod").textContent = a.method.toUpperCase() + " [auto]";
            }
        }

        state.processing = false;
        processBtn.disabled = false;
        autoBtn.disabled = false;
        autoBtn.textContent = "Auto Enhance";
        processBtn.textContent = "Enhance";
    }

    async function pollProgress(filename) {
        const taskId = "video_" + filename;
        const check = async () => {
            const r = await fetch("/progress/" + taskId);
            const d = await r.json();
            progressFill.style.width = d.progress + "%";
            if (d.progress < 100) setTimeout(check, 500);
            else setTimeout(() => progressBar.classList.add("hidden"), 1500);
        };
        check();
    }

    downloadBtn.addEventListener("click", () => {
        if (state.resultFilename) {
            window.open("/download/" + state.resultFilename, "_blank");
        }
    });

    resetBtn.addEventListener("click", () => {
        state.filename = "";
        state.resultFilename = "";
        state.fileType = "";
        uploadPanel.classList.remove("hidden");
        workspace.classList.add("hidden");
        originalImg.src = "";
        originalVideo.src = "";
        resultImg.src = "";
        resultVideo.src = "";
        downloadBtn.disabled = true;
        fileInput.value = "";
        progressBar.classList.add("hidden");
        analysisCard.classList.add("hidden");
    });

    updateParamVisibility();
})();
