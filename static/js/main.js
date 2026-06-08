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
    const downloadBtn = $("#downloadBtn");
    const resetBtn = $("#resetBtn");
    const autoParamsBtn = $("#autoParamsBtn");
    const progressBar = $("#progressBar");
    const progressFill = $("#progressFill");
    const methodLabel = $("#methodLabel");

    const claheParams = $("#claheParams");
    const gammaParams = $("#gammaParams");
    const adaptiveParams = $("#adaptiveParams");

    function updateParamVisibility() {
        const m = state.method;
        claheParams.classList.toggle("hidden", m !== "clahe" && m !== "he" && m !== "msrcr");
        gammaParams.classList.toggle("hidden", m !== "gamma");
        // adaptive params always visible for adaptive method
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
            const valId = id.replace("#", "") + "Val";
            const valEl = $("#" + valId);
            if (valEl) valEl.textContent = el.value;
        });
    });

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

        // Show preview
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
    }

    processBtn.addEventListener("click", async () => {
        if (!state.filename || state.processing) return;
        state.processing = true;
        processBtn.disabled = true;
        processBtn.textContent = "Processing...";

        if (state.fileType === "video") {
            progressBar.classList.remove("hidden");
            progressFill.style.width = "0%";
        }

        const clipLimit = parseFloat($("#clipLimit")?.value || 3.0);
        const tileGridSize = parseInt($("#tileGrid")?.value || 8);
        const gamma = parseFloat($("#gamma")?.value || 1.5);
        const alpha = parseFloat($("#alpha")?.value || 1.3);
        const beta = parseFloat($("#beta")?.value || 40.0);

        const r = await fetch("/process", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                filename: state.filename,
                method: state.method,
                clip_limit: clipLimit,
                tile_grid_size: tileGridSize,
                gamma: gamma,
                alpha: alpha,
                beta: beta
            })
        });
        const data = await r.json();

        if (data.error) {
            alert(data.error);
            state.processing = false;
            processBtn.disabled = false;
            processBtn.textContent = "Enhance";
            return;
        }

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
        methodLabel.textContent = "(" + state.method.toUpperCase() + ")";

        state.processing = false;
        processBtn.disabled = false;
        processBtn.textContent = "Enhance";
    });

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
    });

    autoParamsBtn.addEventListener("click", async () => {
        if (!state.filename) return;
        const r = await fetch("/auto_params", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ filename: state.filename })
        });
        const data = await r.json();
        if (!data.error) {
            $("#alpha").value = data.alpha;
            $("#alphaVal").textContent = data.alpha;
            $("#beta").value = data.beta;
            $("#betaVal").textContent = data.beta;
        }
    });

    updateParamVisibility();
})();
