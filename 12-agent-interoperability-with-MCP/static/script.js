const NODE_ORDER = ["flight_agent", "hotel_agent", "itinerary_agent", "final_agent"];

let currentThreadId = localStorage.getItem("travel_thread_id") || null;
let latestAnswerMarkdown = "";
let isStreaming = false;
let renderTimer = null;
let elapsedTimer = null;
let streamAbortController = null;

if (typeof marked !== "undefined") {
    marked.setOptions({ gfm: true, breaks: true });
}

function setPrompt(text) {
    const input = document.getElementById("userInput");
    input.value = text;
    input.focus();
}

function switchTab(tab) {
    const map = {
        plan: { btn: "tabPlan", panel: "panelPlan" },
        flights: { btn: "tabFlights", panel: "panelFlights" },
        hotels: { btn: "tabHotels", panel: "panelHotels" },
    };

    Object.entries(map).forEach(([key, ids]) => {
        document.getElementById(ids.btn).classList.toggle("active", key === tab);
        document.getElementById(ids.panel).classList.toggle("hidden", key !== tab);
    });
}

function startNewThread() {
    if (isStreaming) stopStream();
    currentThreadId = null;
    latestAnswerMarkdown = "";
    localStorage.removeItem("travel_thread_id");

    document.getElementById("threadInfo").textContent = "Thread: -";
    document.getElementById("llmCallsInfo").classList.add("hidden");
    document.getElementById("elapsedTime").classList.add("hidden");
    document.getElementById("sectionNav").classList.add("hidden");
    document.getElementById("sectionNav").innerHTML = "";
    document.getElementById("resultSection").classList.add("hidden");
    resetPipelineTracker(false);
    hideError();
}

function setLoading(loading) {
    isStreaming = loading;
    const sendBtn = document.getElementById("sendBtn");
    const stopBtn = document.getElementById("stopBtn");
    const btnText = document.getElementById("btnText");
    const btnLoader = document.getElementById("btnLoader");
    const statusPill = document.getElementById("statusPill");
    const statusText = document.getElementById("statusText");
    const elapsedEl = document.getElementById("elapsedTime");

    sendBtn.disabled = loading;
    btnText.classList.toggle("hidden", loading);
    btnLoader.classList.toggle("hidden", !loading);
    stopBtn.classList.toggle("hidden", !loading);

    statusPill.classList.toggle("streaming", loading);
    statusText.textContent = loading ? "Streaming" : "Ready";

    if (loading) {
        const startedAt = performance.now();
        elapsedEl.classList.remove("hidden");
        elapsedEl.textContent = "0.0s";
        elapsedTimer = setInterval(() => {
            const secs = ((performance.now() - startedAt) / 1000).toFixed(1);
            elapsedEl.textContent = `${secs}s`;
        }, 100);
    } else if (elapsedTimer) {
        clearInterval(elapsedTimer);
        elapsedTimer = null;
    }
}

function stopStream() {
    if (streamAbortController) {
        streamAbortController.abort();
        streamAbortController = null;
    }
}

function showError(message) {
    const errorBox = document.getElementById("errorBox");
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
}

function hideError() {
    const errorBox = document.getElementById("errorBox");
    errorBox.classList.add("hidden");
    errorBox.textContent = "";
}

function resetPipelineTracker(visible) {
    const tracker = document.getElementById("pipelineTracker");
    tracker.classList.toggle("hidden", !visible);

    for (const step of tracker.querySelectorAll(".step")) {
        step.classList.remove("active", "done");
    }
}

function markPipelineActive(nodeName) {
    const tracker = document.getElementById("pipelineTracker");
    tracker.classList.remove("hidden");

    for (const step of tracker.querySelectorAll(".step")) {
        step.classList.toggle("active", step.dataset.node === nodeName);
    }
}

function updatePipelineStep(completedNode) {
    const tracker = document.getElementById("pipelineTracker");
    tracker.classList.remove("hidden");

    const completedIdx = NODE_ORDER.indexOf(completedNode);
    if (completedIdx === -1) return;

    NODE_ORDER.forEach((node, idx) => {
        const el = tracker.querySelector(`[data-node="${node}"]`);
        if (!el) return;

        el.classList.remove("active", "done");
        if (idx <= completedIdx) {
            el.classList.add("done");
        } else if (idx === completedIdx + 1) {
            el.classList.add("active");
        }
    });
}

function buildSectionNav() {
    const resultBox = document.getElementById("resultBox");
    const sectionNav = document.getElementById("sectionNav");
    const headings = resultBox.querySelectorAll("h2");

    sectionNav.innerHTML = "";
    if (!headings.length) {
        sectionNav.classList.add("hidden");
        return;
    }

    headings.forEach((heading, idx) => {
        const id = `plan-sec-${idx + 1}`;
        heading.id = id;

        const link = document.createElement("a");
        link.href = `#${id}`;
        link.textContent = heading.textContent.replace(/^\d+\.\s*/, "").trim();
        link.addEventListener("click", (e) => {
            e.preventDefault();
            switchTab("plan");
            heading.scrollIntoView({ behavior: "smooth", block: "start" });
        });
        sectionNav.appendChild(link);
    });

    sectionNav.classList.remove("hidden");
}

function renderResult(markdownText, { finalize = false } = {}) {
    latestAnswerMarkdown = markdownText;
    const resultSection = document.getElementById("resultSection");
    const resultBox = document.getElementById("resultBox");

    resultSection.classList.remove("hidden");

    if (!markdownText.trim()) {
        if (!finalize) {
            resultBox.innerHTML =
                '<div class="placeholder-state">Gathering live flights and hotel options before writing your plan...</div>';
        }
        return;
    }

    resultBox.classList.toggle("is-streaming", !finalize);

    if (typeof marked !== "undefined") {
        resultBox.innerHTML = marked.parse(markdownText);
    } else {
        resultBox.textContent = markdownText;
    }

    if (finalize) {
        buildSectionNav();
    }
}

function scheduleLiveRender(markdownText) {
    if (renderTimer) return;
    renderTimer = setTimeout(() => {
        renderTimer = null;
        renderResult(markdownText, { finalize: false });
    }, 75);
}

function flushLiveRender(markdownText) {
    if (renderTimer) {
        clearTimeout(renderTimer);
        renderTimer = null;
    }
    renderResult(markdownText, { finalize: true });
}

function updateMeta(threadId, llmCalls) {
    const threadInfo = document.getElementById("threadInfo");
    const llmCallsInfo = document.getElementById("llmCallsInfo");

    if (threadId) {
        threadInfo.textContent = `Thread: ${threadId.slice(0, 18)}`;
        threadInfo.title = threadId;
    }
    if (typeof llmCalls === "number") {
        llmCallsInfo.textContent = `Agent Steps: ${llmCalls}`;
        llmCallsInfo.classList.remove("hidden");
    }
}

function parseSseFrames(rawFrames, state) {
    for (const frame of rawFrames) {
        const dataLines = frame
            .split(/\r?\n/)
            .filter((line) => line.startsWith("data:"))
            .map((line) => line.slice(5).trimStart());

        if (dataLines.length === 0) continue;

        const rawPayload = dataLines.join("\n").trim();
        if (!rawPayload) continue;

        const payload = JSON.parse(rawPayload);
        handleStreamEvent(payload, state);
    }
}

function handleStreamEvent(event, state) {
    switch (event.type) {
        case "meta":
            if (event.thread_id) {
                currentThreadId = event.thread_id;
                localStorage.setItem("travel_thread_id", currentThreadId);
                updateMeta(currentThreadId);
            }
            markPipelineActive("flight_agent");
            break;

        case "status":
            if (event.node) {
                updatePipelineStep(event.node);
            }
            if (typeof event.llm_calls === "number") {
                updateMeta(currentThreadId, event.llm_calls);
            }
            if (event.flight_results) {
                document.getElementById("flightsRawBox").textContent = event.flight_results;
            }
            if (event.hotel_results) {
                document.getElementById("hotelsRawBox").textContent = event.hotel_results;
            }
            break;

        case "token":
            if (event.content) {
                state.answer += event.content;
                scheduleLiveRender(state.answer);
            }
            break;

        case "done":
            flushLiveRender(state.answer);
            for (const step of document.querySelectorAll("#pipelineTracker .step")) {
                step.classList.remove("active");
                step.classList.add("done");
            }
            break;

        case "error":
            throw new Error(event.message || "Streaming failed.");
    }
}

async function sendMessage() {
    if (isStreaming) return;

    hideError();
    const input = document.getElementById("userInput");
    const message = input.value.trim();

    if (!message) {
        showError("Please enter your travel request first.");
        return;
    }

    const streamState = { answer: "" };
    latestAnswerMarkdown = "";
    switchTab("plan");

    document.getElementById("sectionNav").classList.add("hidden");
    document.getElementById("sectionNav").innerHTML = "";
    document.getElementById("flightsRawBox").textContent = "Searching live flights...";
    document.getElementById("hotelsRawBox").textContent = "Researching hotels...";
    renderResult("", { finalize: false });

    resetPipelineTracker(true);
    markPipelineActive("flight_agent");
    setLoading(true);

    streamAbortController = new AbortController();

    try {
        const response = await fetch("/api/travel/stream", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            },
            body: JSON.stringify({
                message,
                thread_id: currentThreadId,
            }),
            signal: streamAbortController.signal,
        });

        if (!response.ok || !response.body) {
            let errMsg = `Request failed (HTTP ${response.status})`;
            try {
                const errJson = await response.json();
                errMsg = errJson.error || errJson.detail || errMsg;
            } catch (_) {
                // Non-JSON error response
            }
            throw new Error(errMsg);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const frames = buffer.split(/\r?\n\r?\n/);
            buffer = frames.pop() ?? "";
            parseSseFrames(frames, streamState);
        }

        if (buffer.trim()) {
            parseSseFrames([buffer], streamState);
        }

        flushLiveRender(streamState.answer);
    } catch (error) {
        flushLiveRender(streamState.answer);
        if (error.name !== "AbortError") {
            showError(error.message || "Something went wrong while streaming.");
        }
    } finally {
        streamAbortController = null;
        if (renderTimer) {
            clearTimeout(renderTimer);
            renderTimer = null;
        }
        setLoading(false);
    }
}

function copyResult() {
    const text = latestAnswerMarkdown || document.getElementById("resultBox").innerText;
    if (!text) return;

    navigator.clipboard.writeText(text)
        .then(() => {
            const copyBtn = document.querySelector(".copy-btn");
            const oldText = copyBtn.textContent;
            copyBtn.textContent = "Copied!";
            setTimeout(() => {
                copyBtn.textContent = oldText;
            }, 1400);
        })
        .catch(() => showError("Could not copy result."));
}

function downloadPDF() {
    const pdfContent = document.getElementById("pdfContent");
    const pdfMeta = document.getElementById("pdfMeta");

    if (!latestAnswerMarkdown || !pdfContent) {
        showError("No travel plan available to download.");
        return;
    }

    switchTab("plan");

    const downloadBtn = document.querySelector(".download-btn");
    const oldText = downloadBtn.textContent;
    downloadBtn.textContent = "Preparing PDF...";
    downloadBtn.disabled = true;

    const timestamp = new Date().toLocaleDateString();
    pdfMeta.textContent = `Generated ${timestamp}${currentThreadId ? ` · Thread: ${currentThreadId}` : ""}`;
    pdfContent.classList.add("exporting");

    const options = {
        margin: 0.45,
        filename: "tripmate-travel-plan.pdf",
        image: { type: "jpeg", quality: 0.98 },
        html2canvas: { scale: 2, useCORS: true, backgroundColor: "#ffffff" },
        jsPDF: { unit: "in", format: "a4", orientation: "portrait" },
        pagebreak: { mode: ["avoid-all", "css", "legacy"] },
    };

    html2pdf()
        .set(options)
        .from(pdfContent)
        .save()
        .finally(() => {
            pdfContent.classList.remove("exporting");
            downloadBtn.textContent = oldText;
            downloadBtn.disabled = false;
        })
        .catch(() => showError("Could not download PDF."));
}

document.addEventListener("keydown", function (event) {
    if (event.ctrlKey && event.key === "Enter") {
        sendMessage();
    }
});