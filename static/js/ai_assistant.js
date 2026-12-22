(function () {
    if (window.__ESTATEIQ_AI_LOADED__) return;
    window.__ESTATEIQ_AI_LOADED__ = true;

    const LANGS = [
        { code: "en-IN", short: "EN", label: "English", greeting: "Hello! Welcome to EstateIQ AI. How can I help you with properties today?" },
        { code: "gu-IN", short: "ગુજ", label: "ગુજરાતી", greeting: "નમસ્તે! EstateIQ AI માં તમારું સ્વાગત છે. આજે હું તમને પ્રોપર્ટી વિશે કેવી રીતે મદદ કરી શકું?" },
        { code: "hi-IN", short: "हिं", label: "हिन्दी", greeting: "नमस्ते! EstateIQ AI में आपका स्वागत है। आज मैं प्रॉपर्टी के बारे में आपकी क्या मदद कर सकता हूँ?" }
    ];

    let currentLangIdx = 0;
    let chatHistory = [];
    let historyLoaded = false;

    // Clean WAV Recorder State (works 100% with Sarvam STT)
    let chatWavRec = null;
    let isChatRecording = false;

    // Hands-Free Voice Call State
    let callActive = false;
    let callMuted = false;
    let callWavRec = null;
    let isCallListening = false;
    const callAudioPlayer = new Audio();
    let ringInterval = null;
    let ringAudioCtx = null;

    /* ================= PROFESSIONAL SVG ICONS ================= */
    const ICONS = {
        assistant: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a4 4 0 0 1 4 4v2h2a4 4 0 0 1 4 4v5a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4v-5a4 4 0 0 1 4-4h2V6a4 4 0 0 1 4-4Z"/><circle cx="9" cy="14" r="1.2" fill="currentColor"/><circle cx="15" cy="14" r="1.2" fill="currentColor"/></svg>`,
        phone: `<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>`,
        mic: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>`,
        micOff: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="2" y1="2" x2="22" y2="22"/><path d="M18.89 13.23A7.12 7.12 0 0 0 19 12v-2"/><path d="M5 10v2a7 7 0 0 0 12 5"/><path d="M15 9.34V5a3 3 0 0 0-5.68-1.33"/><path d="M9 9v3a3 3 0 0 0 5.12 2.12"/><line x1="12" y1="19" x2="12" y2="22"/></svg>`,
        send: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>`,
        endCall: `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.68 13.31a16 16 0 0 0 3.41 2.6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7 2 2 0 0 1 1.72 2v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.42 19.42 0 0 1-3.33-2.67m-2.67-3.34a19.79 19.79 0 0 1-3.07-8.63A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91"/><line x1="23" y1="1" x2="1" y2="23"/></svg>`,
        globe: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>`
    };

    /* ================= CLEAN 16kHz MONO WAV RECORDER + SILENCE DETECTOR ================= */
    function createWavRecorder({ onSilenceDetected, silenceMs = 1700, maxDurationMs = 15000 } = {}) {
        let ctx, stream, source, processor, analyser;
        let samples = [];
        let sampleRate = 44100;
        let stopped = false;
        let hasSpoken = false;
        let silenceStart = null;
        let maxTimer = null;
        let rafId = null;

        function encodeWAV(floatSamples, inputRate) {
            const targetRate = 16000;
            const ratio = inputRate / targetRate;
            const newLen = Math.round(floatSamples.length / ratio);
            const resampled = new Float32Array(newLen);
            for (let i = 0; i < newLen; i++) {
                resampled[i] = floatSamples[Math.min(Math.floor(i * ratio), floatSamples.length - 1)];
            }

            const buffer = new ArrayBuffer(44 + resampled.length * 2);
            const view = new DataView(buffer);
            const writeStr = (offset, str) => { for (let i = 0; i < str.length; i++) view.setUint8(offset + i, str.charCodeAt(i)); };

            writeStr(0, "RIFF");
            view.setUint32(4, 36 + resampled.length * 2, true);
            writeStr(8, "WAVE");
            writeStr(12, "fmt ");
            view.setUint32(16, 16, true);
            view.setUint16(20, 1, true); // PCM
            view.setUint16(22, 1, true); // Mono
            view.setUint32(24, targetRate, true);
            view.setUint32(28, targetRate * 2, true);
            view.setUint16(32, 2, true);
            view.setUint16(34, 16, true);
            writeStr(36, "data");
            view.setUint32(40, resampled.length * 2, true);

            let offset = 44;
            for (let i = 0; i < resampled.length; i++, offset += 2) {
                const s = Math.max(-1, Math.min(1, resampled[i]));
                view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
            }
            return new Blob([view], { type: "audio/wav" });
        }

        return {
            async start() {
                stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
                ctx = new (window.AudioContext || window.webkitAudioContext)();
                sampleRate = ctx.sampleRate;
                source = ctx.createMediaStreamSource(stream);
                analyser = ctx.createAnalyser();
                analyser.fftSize = 1024;
                processor = ctx.createScriptProcessor(4096, 1, 1);

                source.connect(analyser);
                source.connect(processor);
                processor.connect(ctx.destination);

                samples = [];
                stopped = false;
                hasSpoken = false;
                silenceStart = null;

                processor.onaudioprocess = (e) => {
                    if (stopped) return;
                    samples.push(new Float32Array(e.inputBuffer.getChannelData(0)));
                };

                if (onSilenceDetected) {
                    const dataArr = new Uint8Array(analyser.fftSize);
                    const checkSilence = () => {
                        if (stopped) return;
                        analyser.getByteTimeDomainData(dataArr);
                        let sum = 0;
                        for (let i = 0; i < dataArr.length; i++) {
                            const v = (dataArr[i] - 128) / 128;
                            sum += v * v;
                        }
                        const rms = Math.sqrt(sum / dataArr.length);

                        if (rms > 0.025) {
                            hasSpoken = true;
                            silenceStart = null;
                        } else if (hasSpoken) {
                            if (!silenceStart) silenceStart = Date.now();
                            if (Date.now() - silenceStart >= silenceMs) {
                                onSilenceDetected();
                                return;
                            }
                        }
                        rafId = requestAnimationFrame(checkSilence);
                    };
                    rafId = requestAnimationFrame(checkSilence);

                    maxTimer = setTimeout(() => {
                        if (!stopped) onSilenceDetected();
                    }, maxDurationMs);
                }
            },
            stop() {
                if (stopped) return null;
                stopped = true;
                if (rafId) cancelAnimationFrame(rafId);
                if (maxTimer) clearTimeout(maxTimer);
                try { processor.disconnect(); source.disconnect(); } catch (e) {}
                try { stream.getTracks().forEach(t => t.stop()); } catch (e) {}
                try { ctx.close(); } catch (e) {}

                let totalLen = samples.reduce((acc, a) => acc + a.length, 0);
                const merged = new Float32Array(totalLen);
                let pos = 0;
                for (const chunk of samples) { merged.set(chunk, pos); pos += chunk.length; }
                return encodeWAV(merged, sampleRate);
            }
        };
    }

    /* ================= INJECT LUXURY CSS ================= */
    const style = document.createElement("style");
    style.textContent = `
        .eiq-fab-wrap {
            position: fixed; right: 24px; bottom: 24px; z-index: 9998;
            display: flex; flex-direction: column; gap: 11px; align-items: flex-end;
            font-family: 'Plus Jakarta Sans', sans-serif;
        }
        .eiq-fab-pill {
            display: inline-flex; align-items: center; gap: 10px;
            padding: 12px 20px; border-radius: 999px; border: none; cursor: pointer;
            font-size: 13.5px; font-weight: 700; color: #fff; letter-spacing: 0.2px;
            box-shadow: 0 12px 28px rgba(15, 30, 54, 0.22); transition: all 0.25s ease;
        }
        .eiq-fab-pill:hover { transform: translateY(-3px); box-shadow: 0 16px 34px rgba(15, 30, 54, 0.3); }
        .eiq-fab-call { background: linear-gradient(135deg, #16a34a, #15803d); }
        .eiq-fab-chat { background: linear-gradient(135deg, #0f1e36, #1e3454); border: 1px solid rgba(215,175,100,0.45); }
        .eiq-fab-chat svg { color: #d7af64; }

        /* CHAT DRAWER */
        .eiq-chat-box {
            position: fixed; right: 24px; bottom: 138px; width: 390px; max-width: calc(100vw - 32px);
            height: 540px; max-height: calc(100vh - 165px); z-index: 9999;
            background: rgba(255, 253, 249, 0.98); backdrop-filter: blur(20px);
            border: 1px solid #e5dfd2; border-radius: 22px; box-shadow: 0 24px 60px rgba(15, 30, 54, 0.22);
            display: none; flex-direction: column; overflow: hidden; font-family: 'Plus Jakarta Sans', sans-serif;
        }
        .eiq-chat-box.open { display: flex; }
        .eiq-chat-head {
            padding: 16px 18px; background: #0f1e36; color: #fff;
            display: flex; justify-content: space-between; align-items: center;
        }
        .eiq-chat-head h4 { margin: 0; font-size: 15px; font-weight: 700; }
        .eiq-chat-head small { color: #d7af64; font-size: 11px; display: block; margin-top: 2px; }
        .eiq-head-actions { display: flex; gap: 8px; align-items: center; }
        .eiq-lang-mini {
            background: rgba(255,255,255,0.14); color: #fff; border: 1px solid rgba(255,255,255,0.25);
            padding: 5px 11px; border-radius: 999px; font-size: 11px; font-weight: 700; cursor: pointer;
        }
        .eiq-close-btn { background: transparent; border: none; color: #fff; font-size: 22px; cursor: pointer; line-height: 1; }

        .eiq-chat-msgs {
            flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 11px;
        }
        .eiq-msg {
            max-width: 85%; padding: 11px 14px; border-radius: 14px; font-size: 13.5px; line-height: 1.55;
            white-space: pre-wrap; word-wrap: break-word;
        }
        .eiq-msg.ai { align-self: flex-start; background: #f3ede2; color: #142033; border-bottom-left-radius: 4px; }
        .eiq-msg.user { align-self: flex-end; background: #0f1e36; color: #fff; border-bottom-right-radius: 4px; }

        .eiq-chat-input-bar {
            padding: 12px; border-top: 1px solid #e8e2d5; background: #fff;
            display: flex; gap: 8px; align-items: center;
        }
        .eiq-chat-input-bar input {
            flex: 1; height: 42px; padding: 0 14px; border: 1px solid #e0d8c8; border-radius: 999px;
            font-size: 13.5px; outline: none; background: #faf8f5; color: #142033;
        }
        .eiq-chat-input-bar input:focus { border-color: #c59b4e; background: #fff; }
        .eiq-icon-btn {
            width: 40px; height: 40px; border-radius: 50%; border: none; cursor: pointer;
            display: grid; place-items: center; transition: 0.2s; flex-shrink: 0;
        }
        .eiq-mic-btn { background: #f3ede2; color: #0f1e36; }
        .eiq-mic-btn:hover { background: #e8decb; }
        .eiq-mic-btn.recording { background: #dc2626; color: #fff; animation: eiqPulse 1.1s infinite; }
        .eiq-send-btn { background: linear-gradient(135deg, #d7af64, #b38434); color: #fff; }

        /* VOICE CALL MODAL */
        .eiq-call-overlay {
            position: fixed; inset: 0; z-index: 10000; display: none;
            align-items: center; justify-content: center;
            background: rgba(10, 20, 35, 0.75); backdrop-filter: blur(14px);
            font-family: 'Plus Jakarta Sans', sans-serif;
        }
        .eiq-call-overlay.open { display: flex; }
        .eiq-call-card {
            width: 370px; max-width: 92vw; padding: 38px 26px 32px; border-radius: 30px;
            background: linear-gradient(165deg, #0f1e36 0%, #1a3154 100%); color: #fff;
            text-align: center; box-shadow: 0 30px 80px rgba(0,0,0,0.45); border: 1px solid rgba(215,175,100,0.35);
        }
        .eiq-call-avatar {
            width: 94px; height: 94px; margin: 0 auto 18px; border-radius: 50%;
            background: linear-gradient(135deg, #d7af64, #b38434); display: grid; place-items: center;
            color: #0f1e36; box-shadow: 0 0 0 12px rgba(215, 175, 100, 0.16);
        }
        .eiq-call-avatar svg { width: 42px; height: 42px; }
        .eiq-call-avatar.active-wave { animation: eiqPulse 1.2s infinite; }
        .eiq-call-name { font-size: 22px; font-weight: 800; margin-bottom: 6px; }
        .eiq-call-status { font-size: 13.5px; color: #d7af64; font-weight: 600; min-height: 22px; margin-bottom: 18px; }
        .eiq-call-transcript {
            min-height: 58px; padding: 12px 14px; border-radius: 14px; background: rgba(255,255,255,0.08);
            font-size: 13px; color: #e2e8f0; margin-bottom: 28px; line-height: 1.55;
        }
        .eiq-call-controls { display: flex; justify-content: center; align-items: center; gap: 18px; }
        .eiq-call-btn {
            height: 56px; border-radius: 999px; border: none; cursor: pointer;
            font-weight: 700; font-size: 13.5px; display: inline-flex; align-items: center; justify-content: center; gap: 7px;
            transition: 0.25s;
        }
        .eiq-btn-mic { width: 56px; background: rgba(255,255,255,0.14); color: #fff; border: 1px solid rgba(255,255,255,0.22); }
        .eiq-btn-mic.listening { background: #16a34a; border-color: #16a34a; }
        .eiq-btn-mic.muted { background: #475569; color: #cbd5e1; }
        .eiq-btn-end { width: 64px; height: 64px; background: #dc2626; color: #fff; box-shadow: 0 10px 26px rgba(220,38,38,0.4); }
        .eiq-btn-end:hover { background: #b91c1c; transform: scale(1.06); }
        .eiq-btn-lang { padding: 0 16px; background: rgba(255,255,255,0.14); color: #fff; border: 1px solid rgba(255,255,255,0.25); }
        .eiq-btn-lang:hover { background: rgba(215,175,100,0.3); }

        @keyframes eiqPulse {
            0% { box-shadow: 0 0 0 0 rgba(215, 175, 100, 0.55); }
            70% { box-shadow: 0 0 0 18px rgba(215, 175, 100, 0); }
            100% { box-shadow: 0 0 0 0 rgba(215, 175, 100, 0); }
        }
    `;
    document.head.appendChild(style);

    /* ================= INJECT HTML ================= */
    const wrapper = document.createElement("div");
    wrapper.innerHTML = `
        <div class="eiq-fab-wrap">
            <button class="eiq-fab-pill eiq-fab-call" id="eiqOpenCall" title="AI Voice Call">
                ${ICONS.phone} <span>Call</span>
            </button>
            <button class="eiq-fab-pill eiq-fab-chat" id="eiqOpenChat" title="Estate Assistant">
                ${ICONS.assistant} <span>Estate Assistant</span>
            </button>
        </div>

        <!-- CHATBOX -->
        <div class="eiq-chat-box" id="eiqChatBox">
            <div class="eiq-chat-head">
                <div>
                    <h4>Estate Assistant</h4>
                    <small id="eiqAuthBadge">Checking status...</small>
                </div>
                <div class="eiq-head-actions">
                    <button class="eiq-lang-mini" id="eiqChatLangBtn">EN</button>
                    <button class="eiq-close-btn" id="eiqCloseChat">×</button>
                </div>
            </div>
            <div class="eiq-chat-msgs" id="eiqChatMsgs">
                <div class="eiq-msg ai">Hello! Ask me anything about real estate or EstateIQ properties.</div>
            </div>
            <div class="eiq-chat-input-bar">
                <button class="eiq-icon-btn eiq-mic-btn" id="eiqChatMic" title="Voice Input">${ICONS.mic}</button>
                <input type="text" id="eiqChatInput" placeholder="Ask about properties...">
                <button class="eiq-icon-btn eiq-send-btn" id="eiqChatSend" title="Send">${ICONS.send}</button>
            </div>
        </div>

        <!-- VOICE CALL OVERLAY -->
        <div class="eiq-call-overlay" id="eiqCallOverlay">
            <div class="eiq-call-card">
                <div class="eiq-call-avatar" id="eiqCallAvatar">${ICONS.assistant}</div>
                <div class="eiq-call-name">Estate Assistant</div>
                <div class="eiq-call-status" id="eiqCallStatus">Ringing...</div>
                <div class="eiq-call-transcript" id="eiqCallTranscript">Connecting to your AI property advisor...</div>
                <div class="eiq-call-controls">
                    <button class="eiq-call-btn eiq-btn-mic" id="eiqCallMuteBtn" title="Mute / Unmute">${ICONS.mic}</button>
                    <button class="eiq-call-btn eiq-btn-end" id="eiqCallEndBtn" title="End Call">${ICONS.endCall}</button>
                    <button class="eiq-call-btn eiq-btn-lang" id="eiqCallLangBtn" title="Switch Language">${ICONS.globe} <span id="eiqCallLangText">EN</span></button>
                </div>
            </div>
        </div>
    `;
    document.body.appendChild(wrapper);

    /* ================= HELPERS ================= */
    const getAuthHeaders = () => {
        const token = localStorage.getItem("access_token");
        return token ? { "Authorization": `Bearer ${token}` } : {};
    };

    const updateLangUI = () => {
        const l = LANGS[currentLangIdx];
        document.getElementById("eiqChatLangBtn").textContent = l.short;
        document.getElementById("eiqCallLangText").textContent = l.short;
    };

    const cycleLanguage = () => {
        currentLangIdx = (currentLangIdx + 1) % LANGS.length;
        updateLangUI();
    };

    document.getElementById("eiqChatLangBtn").addEventListener("click", cycleLanguage);
    document.getElementById("eiqCallLangBtn").addEventListener("click", cycleLanguage);

    const chatBox = document.getElementById("eiqChatBox");
    const chatMsgs = document.getElementById("eiqChatMsgs");
    const chatInput = document.getElementById("eiqChatInput");

    function appendMsg(role, text) {
        const div = document.createElement("div");
        div.className = `eiq-msg ${role}`;
        div.textContent = text;
        chatMsgs.appendChild(div);
        chatMsgs.scrollTop = chatMsgs.scrollHeight;
        return div;
    }

    async function loadUserHistory() {
        const loggedIn = !!localStorage.getItem("access_token");
        document.getElementById("eiqAuthBadge").textContent = loggedIn
            ? "● Live Database Connected"
            : "● Guest Mode (Login for DB)";

        if (!loggedIn || historyLoaded) return;
        try {
            const res = await fetch("/chat/history", { headers: getAuthHeaders() });
            const data = await res.json();
            if (res.ok && data.history && data.history.length > 0) {
                chatMsgs.innerHTML = "";
                chatHistory = data.history;
                data.history.forEach(m => appendMsg(m.role === "assistant" ? "ai" : "user", m.content));
            }
            historyLoaded = true;
        } catch (e) {}
    }

    document.getElementById("eiqOpenChat").addEventListener("click", () => {
        chatBox.classList.toggle("open");
        if (chatBox.classList.contains("open")) loadUserHistory();
    });
    document.getElementById("eiqCloseChat").addEventListener("click", () => chatBox.classList.remove("open"));

    /* ================= CHAT SEND & MIC STT (CLEAN WAV) ================= */
    async function sendChatMessage() {
        const text = chatInput.value.trim();
        if (!text) return;
        chatInput.value = "";
        appendMsg("user", text);
        const thinking = appendMsg("ai", "Thinking...");

        try {
            const res = await fetch("/chat/ask", {
                method: "POST",
                headers: { "Content-Type": "application/json", ...getAuthHeaders() },
                body: JSON.stringify({
                    message: text,
                    language: LANGS[currentLangIdx].code,
                    is_voice: false,
                    history: chatHistory
                })
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "AI error");
            thinking.textContent = data.reply;
            chatHistory.push({ role: "user", content: text }, { role: "assistant", content: data.reply });
        } catch (err) {
            thinking.textContent = "Error: " + err.message;
        }
    }

    document.getElementById("eiqChatSend").addEventListener("click", sendChatMessage);
    chatInput.addEventListener("keydown", (e) => { if (e.key === "Enter") sendChatMessage(); });

    const chatMicBtn = document.getElementById("eiqChatMic");
    chatMicBtn.addEventListener("click", async () => {
        if (!isChatRecording) {
            try {
                chatWavRec = createWavRecorder();
                await chatWavRec.start();
                isChatRecording = true;
                chatMicBtn.classList.add("recording");
                chatInput.placeholder = "Listening... tap mic again to stop";
            } catch (e) {
                alert("Please allow microphone permission.");
            }
        } else {
            isChatRecording = false;
            chatMicBtn.classList.remove("recording");
            chatInput.placeholder = "Converting speech to text...";
            const wavBlob = chatWavRec.stop();
            if (wavBlob) {
                const fd = new FormData();
                fd.append("file", wavBlob, "audio.wav");
                fd.append("language", LANGS[currentLangIdx].code);
                try {
                    const res = await fetch("/chat/stt", { method: "POST", body: fd });
                    const data = await res.json();
                    if (res.ok && data.text) {
                        chatInput.value = data.text;
                        chatInput.focus();
                    }
                } catch (e) {}
            }
            chatInput.placeholder = "Ask about properties...";
        }
    });

    /* ================= HANDS-FREE AUTO-LISTENING VOICE CALL ================= */
    const callOverlay = document.getElementById("eiqCallOverlay");
    const callAvatar = document.getElementById("eiqCallAvatar");
    const callStatus = document.getElementById("eiqCallStatus");
    const callTranscript = document.getElementById("eiqCallTranscript");
    const callMuteBtn = document.getElementById("eiqCallMuteBtn");

    function playRingtoneBurst() {
        try {
            if (!ringAudioCtx) ringAudioCtx = new (window.AudioContext || window.webkitAudioContext)();
            const osc1 = ringAudioCtx.createOscillator();
            const osc2 = ringAudioCtx.createOscillator();
            const gain = ringAudioCtx.createGain();
            osc1.frequency.value = 440; osc2.frequency.value = 480;
            gain.gain.value = 0.08;
            osc1.connect(gain); osc2.connect(gain); gain.connect(ringAudioCtx.destination);
            osc1.start(); osc2.start();
            setTimeout(() => { osc1.stop(); osc2.stop(); }, 900);
        } catch (e) {}
    }

    function stopRingtone() {
        if (ringInterval) { clearInterval(ringInterval); ringInterval = null; }
    }

    async function startAutoListening() {
        if (!callActive || callMuted || isCallListening) return;
        try {
            isCallListening = true;
            callMuteBtn.classList.add("listening");
            callAvatar.classList.add("active-wave");
            callStatus.textContent = "Listening... Speak now";

            callWavRec = createWavRecorder({
                silenceMs: 1600,
                maxDurationMs: 14000,
                onSilenceDetected: () => processCallAudio()
            });
            await callWavRec.start();
        } catch (e) {
            isCallListening = false;
            callMuteBtn.classList.remove("listening");
            callStatus.textContent = "Microphone access required";
        }
    }

    async function processCallAudio() {
        if (!isCallListening || !callActive) return;
        isCallListening = false;
        callMuteBtn.classList.remove("listening");
        callAvatar.classList.remove("active-wave");

        const wavBlob = callWavRec ? callWavRec.stop() : null;
        if (!wavBlob || !callActive) return;

        callStatus.textContent = "Understanding...";
        const fd = new FormData();
        fd.append("file", wavBlob, "audio.wav");
        fd.append("language", LANGS[currentLangIdx].code);

        try {
            const sttRes = await fetch("/chat/stt", { method: "POST", body: fd });
            const sttData = await sttRes.json();
            const userText = (sttData.text || "").trim();

            if (!userText) {
                if (callActive) startAutoListening();
                return;
            }

            callTranscript.textContent = "You: " + userText;
            callStatus.textContent = "AI Thinking...";

            const askRes = await fetch("/chat/ask", {
                method: "POST",
                headers: { "Content-Type": "application/json", ...getAuthHeaders() },
                body: JSON.stringify({
                    message: userText,
                    language: LANGS[currentLangIdx].code,
                    is_voice: true,
                    history: chatHistory
                })
            });
            const askData = await askRes.json();
            if (askRes.ok && askData.reply) {
                chatHistory.push({ role: "user", content: userText }, { role: "assistant", content: askData.reply });
                await speakWithSarvam(askData.reply);
            } else {
                if (callActive) startAutoListening();
            }
        } catch (e) {
            if (callActive) {
                callStatus.textContent = "Reconnecting...";
                setTimeout(() => startAutoListening(), 1000);
            }
        }
    }

    async function speakWithSarvam(text) {
        if (!callActive) return;
        callStatus.textContent = "AI Speaking...";
        callTranscript.textContent = text;
        callAvatar.classList.add("active-wave");

        try {
            const res = await fetch("/chat/tts", {
                method: "POST",
                headers: { "Content-Type": "application/json", ...getAuthHeaders() },
                body: JSON.stringify({ text, language: LANGS[currentLangIdx].code })
            });
            const data = await res.json();
            if (!res.ok || !data.audio_base64) {
                console.error("TTS API Error:", data);
                throw new Error(data.detail || "TTS failed");
            }
            if (!callActive) return;

            callAudioPlayer.pause();
            callAudioPlayer.src = "data:audio/wav;base64," + data.audio_base64;
            callAudioPlayer.onended = () => {
                callAvatar.classList.remove("active-wave");
                if (callActive && !callMuted) startAutoListening();
            };
            callAudioPlayer.onerror = () => {
                callAvatar.classList.remove("active-wave");
                if (callActive && !callMuted) startAutoListening();
            };
            await callAudioPlayer.play();
        } catch (e) {
            console.error("Voice Playback Error:", e);
            callAvatar.classList.remove("active-wave");
            if (callActive && !callMuted) startAutoListening();
        }
    }

    document.getElementById("eiqOpenCall").addEventListener("click", () => {
        // Unlock audio element on user click so browser never blocks AI voice
        callAudioPlayer.src = "data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA";
        callAudioPlayer.play().catch(() => {});

        callActive = true;
        callMuted = false;
        callMuteBtn.innerHTML = ICONS.mic;
        callMuteBtn.classList.remove("muted");
        callOverlay.classList.add("open");
        callAvatar.classList.add("active-wave");
        callStatus.textContent = "Ringing...";
        callTranscript.textContent = "Calling Estate Assistant...";

        playRingtoneBurst();
        ringInterval = setInterval(playRingtoneBurst, 1700);

        setTimeout(() => {
            if (!callActive) return;
            stopRingtone();
            speakWithSarvam(LANGS[currentLangIdx].greeting);
        }, 3500);
    });

    callMuteBtn.addEventListener("click", () => {
        if (!callActive) return;
        callMuted = !callMuted;
        if (callMuted) {
            callMuteBtn.innerHTML = ICONS.micOff;
            callMuteBtn.classList.add("muted");
            callMuteBtn.classList.remove("listening");
            if (isCallListening && callWavRec) { callWavRec.stop(); isCallListening = false; }
            callStatus.textContent = "Muted";
        } else {
            callMuteBtn.innerHTML = ICONS.mic;
            callMuteBtn.classList.remove("muted");
            startAutoListening();
        }
    });

    document.getElementById("eiqCallEndBtn").addEventListener("click", () => {
        callActive = false;
        stopRingtone();
        callAudioPlayer.pause();
        callAudioPlayer.currentTime = 0;
        if (isCallListening && callWavRec) { callWavRec.stop(); isCallListening = false; }
        callMuteBtn.classList.remove("listening", "muted");
        callAvatar.classList.remove("active-wave");
        callOverlay.classList.remove("open");
    });
})();