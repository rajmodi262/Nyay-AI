/* ═══════════════════════════════════════════════
   NYAY AI v2 — Core Application Logic
   Features: SSE streaming, voice I/O, simplify,
   follow-ups, quality gauges, claim highlighting
   ═══════════════════════════════════════════════ */

// ── State ──
let isStreaming = false;
let isRecording = false;
let recognition = null;
let currentDraftTemplate = null;
let currentDraftDoc = null;
let currentStudioMode = 'courtroom';
let messageCounter = 0;
const sessionId = 'session_' + Date.now();

const studioModes = {
    courtroom: {
        title: 'AI Courtroom Debate',
        kicker: 'Adversarial Legal NLP',
        label: 'Ask the courtroom a legal question',
        placeholder: 'Example: Can the tenant claim refund of the security deposit based on this agreement?',
        endpoint: '/api/studio/courtroom',
        accent: 'var(--gold)',
        icon: 'gavel'
    },
    risk: {
        title: 'Legal Risk Heatmap',
        kicker: 'Clause Risk Extraction',
        label: 'Optional focus area',
        placeholder: 'Optional: focus on penalties, deadlines, termination, duties, or missing clauses.',
        endpoint: '/api/studio/risk-heatmap',
        accent: 'var(--red)',
        icon: 'scan-search'
    },
    twin: {
        title: 'Legal Twin Simulator',
        kicker: 'Situation To Legal Pathways',
        label: 'Describe the user situation',
        placeholder: 'Example: My phone was defective, the shop refused refund, and I have the invoice and WhatsApp messages.',
        endpoint: '/api/studio/legal-twin',
        accent: 'var(--accent)',
        icon: 'route'
    },
    movie: {
        title: 'Judgment Movie',
        kicker: 'Document To Visual Case Story',
        label: 'Optional direction for the movie',
        placeholder: 'Optional: focus on facts, judgment reasoning, legal principle, or final order.',
        endpoint: '/api/studio/judgment-movie',
        accent: 'var(--purple)',
        icon: 'clapperboard'
    },
    contract: {
        title: 'Contract Intelligence',
        kicker: 'Smart Fields Extraction',
        label: 'Extract structured data',
        placeholder: 'Extracting data automatically...',
        endpoint: '/api/studio/contract-intel',
        accent: 'var(--cyan)',
        icon: 'file-spreadsheet'
    },
    crossexam: {
        title: 'Deposition Builder',
        kicker: 'Cross-Examination Outline',
        label: 'Generate line of questioning',
        placeholder: 'Generating questions automatically...',
        endpoint: '/api/studio/deposition-builder',
        accent: 'var(--red)',
        icon: 'crosshair'
    },
    citecheck: {
        title: 'SmartCite Lite',
        kicker: 'Live Precedent Verification',
        label: 'Enter citation to check',
        placeholder: 'e.g. Kesavananda Bharati v. State of Kerala',
        endpoint: '/api/cite-check',
        accent: 'var(--green)',
        icon: 'check-circle'
    },
    negotiator: {
        title: 'Adversarial Drafter',
        kicker: 'Clause Redlining & Strategy',
        label: 'Enter opposing counsel clause',
        placeholder: 'Paste clause here to redline...',
        endpoint: '/api/studio/adversarial-draft',
        accent: 'var(--orange)',
        icon: 'pen-tool'
    }
};

function escapeHTML(value) {
    return String(value ?? '').replace(/[&<>"']/g, c => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    }[c]));
}

function icon(name) {
    return `<i data-lucide="${name}" aria-hidden="true"></i>`;
}

function refreshIcons() {
    if (window.lucide) window.lucide.createIcons();
}

window.refreshIcons = refreshIcons;

function toggleTheme() {
    const isLight = document.documentElement.getAttribute('data-theme') === 'light';
    document.documentElement.setAttribute('data-theme', isLight ? 'dark' : 'light');
    window.dispatchEvent(new Event('nyay-theme-change'));
}

// ── Init ──
document.addEventListener('DOMContentLoaded', () => {
    setTimeout(() => document.getElementById('preloader')?.style.setProperty('opacity', '0'), 800);
    setTimeout(() => document.getElementById('preloader')?.remove(), 1300);
    loadTheme();
    refreshIcons();
    setupUpload();
    setupInput();
    setupStudioButtons();
    loadTemplates();
    checkStatus();
    setTimeout(showGreetOverlay, 1500);
});

function showGreetOverlay() {
    const avatar = document.getElementById('avatarSection');
    if (!avatar) return;

    // Create click-to-start overlay on the avatar
    const overlay = document.createElement('div');
    overlay.id = 'greetOverlay';
    overlay.style.cssText = `
        position:absolute; inset:0; z-index:999; display:flex; flex-direction:column;
        align-items:center; justify-content:flex-end; padding-bottom:100px; cursor:pointer;
        background:rgba(0,0,0,0.15); backdrop-filter:blur(2px); transition:opacity 0.5s ease;
    `;
    overlay.innerHTML = `
        <div style="display:flex; align-items:center; gap:10px; padding:14px 28px;
            background:rgba(32,245,221,0.15); border:1px solid var(--teal);
            border-radius:999px; animation:pulse 2s infinite;">
            <iconify-icon icon="lucide:volume-2" style="font-size:20px; color:var(--teal);"></iconify-icon>
            <span style="font-family:'Cabinet Grotesk'; font-weight:700; font-size:13px;
                letter-spacing:0.1em; text-transform:uppercase; color:var(--teal);">
                Click to Start
            </span>
        </div>
    `;

    overlay.addEventListener('click', () => {
        overlay.style.opacity = '0';
        setTimeout(() => overlay.remove(), 500);
        avatarGreet();
    }, { once: true });

    avatar.appendChild(overlay);
    refreshIcons();
}

function avatarGreet() {
    if (!('speechSynthesis' in window)) return;

    const text = 'Hi, I am Nyay AI. Your intelligent legal assistant. Upload a document or ask me anything about Indian law.';
    const bubble = document.getElementById('speechBubble');
    const speechText = document.getElementById('speechText');
    const avatar = document.getElementById('avatarSection');
    const stopBtn = document.getElementById('avatarStopBtn');

    // Show speech bubble
    if (bubble && speechText) {
        speechText.textContent = 'Hi, I am Nyay AI!';
        bubble.style.display = 'block';
    }

    // Show stop button
    if (stopBtn) stopBtn.style.display = 'flex';

    // Start mouth animation
    avatar?.classList.add('avatar-speaking');

    // Speak with small delay (Chrome workaround)
    window.speechSynthesis.cancel();
    setTimeout(() => {
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 0.95;
        utterance.pitch = 1.05;
        utterance.volume = 1;

        // Try to pick a good English voice
        const voices = window.speechSynthesis.getVoices();
        const preferred = voices.find(v => v.name.includes('Google') && v.lang.startsWith('en'))
                       || voices.find(v => v.lang.startsWith('en'));
        if (preferred) utterance.voice = preferred;

        utterance.onend = () => {
            avatar?.classList.remove('avatar-speaking');
            if (stopBtn) stopBtn.style.display = 'none';
            setTimeout(() => { if (bubble) bubble.style.display = 'none'; }, 3000);
        };
        utterance.onerror = () => {
            avatar?.classList.remove('avatar-speaking');
            if (stopBtn) stopBtn.style.display = 'none';
            if (bubble) bubble.style.display = 'none';
        };

        window.speechSynthesis.speak(utterance);
    }, 150);
}

function setupStudioButtons() {
    const bindBtn = (id, mode) => {
        document.getElementById(id)?.addEventListener('click', () => {
            document.getElementById('tabAnalysis').click();
            runNlpStudioDirect(mode);
        });
    };
    bindBtn('btnCourtroom', 'courtroom');
    bindBtn('btnRisk', 'risk');
    bindBtn('btnTwin', 'twin');
    bindBtn('btnMovie', 'movie');
    bindBtn('btnContract', 'contract');
    bindBtn('btnCrossExam', 'crossexam');
    bindBtn('btnCiteCheck', 'citecheck');
    bindBtn('btnNegotiator', 'negotiator');
}

// ── Status Check ──
async function checkStatus() {
    try {
        const r = await fetch('/api/status');
        const d = await r.json();
        setPipelineDot('pipHyde', d.model_ready);
        setPipelineDot('pipCrag', d.model_ready);
        setPipelineDot('pipHybrid', d.model_ready);
        setPipelineDot('pipStream', true);
        setPipelineDot('pipEval', d.model_ready);
        if (d.documents_loaded) updateStats(d.stats, d.graph_stats);
    } catch(e) { console.error('Status check failed', e); }
}

function setPipelineDot(id, active) {
    const el = document.getElementById(id);
    if (el) el.classList.toggle('pending', !active);
}

// ── File Upload ──
function setupUpload() {
    const zone = document.getElementById('uploadZone');
    const input = document.getElementById('fileInput');

    zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('dragover'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));
    zone.addEventListener('drop', e => {
        e.preventDefault();
        zone.classList.remove('dragover');
        if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
    });
    input.addEventListener('change', () => { if (input.files.length) uploadFile(input.files[0]); });
}

function renderUploadState(state, iconName, labelHtml) {
    const zone = document.getElementById('uploadZone');
    const display = zone?.querySelector('.upload-display');
    if (!zone || !display) return;
    zone.dataset.state = state;
    display.innerHTML = `
        <span class="upload-icon">${icon(iconName)}</span>
        <span class="upload-label">${labelHtml}</span>
    `;
    refreshIcons();
}

async function uploadFile(file) {
    renderUploadState('processing', 'loader-circle', 'Processing document...');

    const fd = new FormData();
    fd.append('file', file);

    try {
        const r = await fetch('/api/upload', { method: 'POST', body: fd });
        const d = await r.json();
        if (d.error) {
            renderUploadState('error', 'circle-alert', escapeHTML(d.error));
            return;
        }
        renderUploadState('ready', 'badge-check', `<strong>${escapeHTML(d.doc_name)}</strong><br>${Number(d.chunks) || 0} chunks indexed`);
        updateStats(d, d.graph_stats);
        showToast(`${d.doc_name} loaded — ${d.chunks} chunks, ${d.entities} entities`);
    } catch (e) {
        renderUploadState('error', 'x-circle', '<span style="color:var(--red)">Upload failed</span>');
        setTimeout(() => renderUploadState('idle', 'upload-cloud', 'Drop PDF or <strong>browse</strong>'), 3000);
    }
}

// Removed duplicate toggleVoice
function updateStats(stats, graphStats) {
    document.getElementById('statChunks').textContent = stats.total_chunks || stats.chunks || 0;
    document.getElementById('statEntities').textContent = stats.total_entities || stats.entities || 0;
    document.getElementById('statDocs').textContent = stats.total_documents || stats.documents || 0;
    
    // Automatically switch to Analysis tab and load graph if it's the first time
    if (graphStats && typeof loadGraph === 'function') {
        setTimeout(loadGraph, 500);
    }
    refreshIcons();
}

// ── Input Handling ──
function setupInput() {
    const input = document.getElementById('queryInput');
    input.addEventListener('keydown', e => {
        if (e.key === 'Enter' && !e.shiftKey && !isStreaming) { e.preventDefault(); sendQuery(); }
    });
}

// ═══════════════════════════════════════════════
// SSE STREAMING — The star feature
// ═══════════════════════════════════════════════

async function sendQuery(queryOverride) {
    const input = document.getElementById('queryInput');
    const query = queryOverride || input.value.trim();
    if (!query || isStreaming) return;

    input.value = '';
    isStreaming = true;
    document.getElementById('sendBtn').disabled = true;
    document.getElementById('welcomeScreen')?.remove();

    // Add user message
    addMessage('user', query);

    // Add AI message placeholder
    const msgId = 'msg_' + (++messageCounter);
    const aiDiv = addMessage('ai', '', msgId);
    const bubble = aiDiv.querySelector('.bubble');
    const contentBox = bubble.querySelector('.content') || bubble;
    
    // Show loading
    contentBox.innerHTML = '<div class="loading-dots"><span></span><span></span><span></span></div>';

    // Start avatar speaking animation
    document.getElementById('avatarSection')?.classList.add('avatar-speaking');

    // Start SSE
    const url = `/api/ask-stream?q=${encodeURIComponent(query)}&session=${sessionId}`;
    const es = new EventSource(url);
    let gotFirstToken = false;
    let sources = [];
    let sourceType = '';
    let language = '';

    es.onmessage = (e) => {
        const data = JSON.parse(e.data);

        if (data.type === 'meta') {
            sources = data.sources || [];
            sourceType = data.source_type || '';
            language = data.language || '';
            if (!gotFirstToken) { contentBox.innerHTML = ''; gotFirstToken = true; }

        } else if (data.type === 'token') {
            if (!gotFirstToken) { contentBox.innerHTML = ''; gotFirstToken = true; }
            // Remove existing cursor
            contentBox.querySelector('.streaming-cursor')?.remove();
            // Append token + cursor
            const textNode = document.createTextNode(data.content);
            contentBox.appendChild(textNode);
            const cursor = document.createElement('span');
            cursor.className = 'streaming-cursor';
            contentBox.appendChild(cursor);
            // Auto scroll
            scrollChat();

        } else if (data.type === 'translated_answer') {
            // Replace with translated version
            contentBox.innerHTML = '';
            contentBox.textContent = data.content;

        } else if (data.type === 'done') {
            contentBox.querySelector('.streaming-cursor')?.remove();
            finishMessage(bubble, msgId, data, sources, sourceType, language);
            document.getElementById('avatarSection')?.classList.remove('avatar-speaking');
            es.close();
            isStreaming = false;
            document.getElementById('sendBtn').disabled = false;

        } else if (data.type === 'error') {
            contentBox.innerHTML = `<span style="color:var(--red)">Error: ${escapeHTML(data.content)}</span>`;
            document.getElementById('avatarSection')?.classList.remove('avatar-speaking');
            es.close();
            isStreaming = false;
            document.getElementById('sendBtn').disabled = false;
        }
    };

    es.onerror = () => {
        if (isStreaming) {
            contentBox.querySelector('.streaming-cursor')?.remove();
            if (!contentBox.textContent.trim()) {
                contentBox.innerHTML = '<span style="color:var(--red)">Connection error. Please try again.</span>';
            }
            document.getElementById('avatarSection')?.classList.remove('avatar-speaking');
            es.close();
            isStreaming = false;
            document.getElementById('sendBtn').disabled = false;
        }
    };
}

function finishMessage(bubble, msgId, data, sources, sourceType, language) {
    const contentBox = bubble.querySelector('.content') || bubble;

    // Build claims with highlighting
    const claims = data.claims || [];
    if (claims.length > 0) {
        contentBox.innerHTML = '';
        claims.forEach(c => {
            const div = document.createElement('div');
            div.className = `claim ${c.status}`;
            div.textContent = c.text;
            const tip = document.createElement('div');
            tip.className = 'claim-tooltip';
            tip.textContent = c.status === 'grounded' ? 'Verified in sources' :
                             c.status === 'partial' ? 'Partially supported' : 'Not found in sources';
            div.appendChild(tip);
            contentBox.appendChild(div);
        });
    }

    // Source badge
    if (sourceType) {
        const badge = document.createElement('div');
        badge.className = `source-badge ${sourceType}`;
        const icons = { documents: 'file-text', web_enhanced: 'globe-2', combined: 'layers-3' };
        const labels = { documents: 'From Documents', web_enhanced: 'Web-Enhanced', combined: 'Combined Sources' };
        badge.innerHTML = `${icon(icons[sourceType] || 'file-text')}<span>${labels[sourceType] || escapeHTML(sourceType)}</span>`;
        if (language && language !== 'English') {
            badge.innerHTML += `<span class="lang-badge">${icon('languages')}${escapeHTML(language)}</span>`;
        }
        bubble.appendChild(badge);
    }

    // Answer actions
    const actions = document.createElement('div');
    actions.className = 'answer-actions';
    actions.innerHTML = `
        <button class="action-btn" onclick="toggleQuality('${msgId}')">${icon('gauge')}<span>Quality</span></button>
        <button class="action-btn" onclick="simplifyAnswer('${msgId}')">${icon('wand-sparkles')}<span>Simplify</span></button>
        <button class="action-btn" onclick="speakText('${msgId}')">${icon('volume-2')}<span>Listen</span></button>
        <button class="action-btn" onclick="copyAnswer('${msgId}')">${icon('copy')}<span>Copy</span></button>
    `;
    bubble.appendChild(actions);

    // Reading level
    if (data.reading_level) {
        const rl = document.createElement('div');
        rl.className = 'reading-level';
        rl.innerHTML = `<span class="level">${icon('book-open-check')}${escapeHTML(data.reading_level)}</span>`;
        bubble.appendChild(rl);
    }

    // Quality gauges (now updates the global UI panel in Analysis Lab)
    if (data.quality) {
        const q = data.quality;
        const panel = document.getElementById('qualityGauges');
        if (panel) {
            document.getElementById('gaugeFaith').style.strokeDasharray = `${q.faithfulness} 100`;
            document.getElementById('gaugeFaithVal').textContent = Math.round(q.faithfulness);
            document.getElementById('gaugeRelev').style.strokeDasharray = `${q.relevancy} 100`;
            document.getElementById('gaugeRelevVal').textContent = Math.round(q.relevancy);
            document.getElementById('gaugePrec').style.strokeDasharray = `${q.precision} 100`;
            document.getElementById('gaugePrecVal').textContent = Math.round(q.precision);
        }
    }

    // Follow-up suggestions
    if (data.followups && data.followups.length) {
        const div = document.createElement('div');
        div.className = 'followups';
        data.followups.forEach(f => {
            const pill = document.createElement('button');
            pill.className = 'followup-pill';
            pill.textContent = f;
            pill.onclick = () => sendQuery(f);
            div.appendChild(pill);
        });
        bubble.appendChild(div);
    }

    // ── AUTO-SPEAK: Avatar reads every answer aloud ──
    avatarSpeak(contentBox.textContent || bubble.textContent);

    scrollChat();
    refreshIcons();
}

function _extractGist(text, maxSentences = 2) {
    /**
     * Pull out only the first 1-2 meaningful sentences from an answer,
     * skipping headings, source references, and tiny fragments.
     * This is what the avatar will actually say aloud.
     */
    if (!text) return '';

    // Remove markdown-style headings, source tags, bullet markers
    let clean = text
        .replace(/#{1,6}\s+/g, '')            // ## Headings
        .replace(/\[Source\s*\d+\]/gi, '')     // [Source 1]
        .replace(/\*{1,2}([^*]+)\*{1,2}/g, '$1') // **bold** / *italic*
        .replace(/^[-•●▸]\s*/gm, '')          // bullet points
        .replace(/\s+/g, ' ')                 // collapse whitespace
        .trim();

    // Split on sentence boundaries
    const sentences = clean.split(/(?<=[.!?])\s+/);

    // Keep only substantial sentences (> 30 chars, skip noise)
    const good = [];
    for (const s of sentences) {
        const trimmed = s.trim();
        if (trimmed.length < 30) continue;             // too short
        if (/^(note|disclaimer|source)/i.test(trimmed)) continue; // meta noise
        good.push(trimmed);
        if (good.length >= maxSentences) break;
    }

    return good.join(' ') || clean.substring(0, 160);
}

function stopAvatarSpeech() {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    const avatarEl = document.getElementById('avatarSection');
    const speechBubble = document.getElementById('speechBubble');
    const stopBtn = document.getElementById('avatarStopBtn');
    avatarEl?.classList.remove('avatar-speaking');
    if (speechBubble) speechBubble.style.display = 'none';
    if (stopBtn) stopBtn.style.display = 'none';
}

function avatarSpeak(text) {
    if (!('speechSynthesis' in window) || !text.trim()) return;

    const avatarEl = document.getElementById('avatarSection');
    const speechBubble = document.getElementById('speechBubble');
    const speechText = document.getElementById('speechText');
    const stopBtn = document.getElementById('avatarStopBtn');

    // Extract only the key 1-2 sentence gist
    const speakText = _extractGist(text, 2);
    if (!speakText) return;

    // Show speech bubble with the gist
    if (speechBubble && speechText) {
        speechText.textContent = speakText.substring(0, 100) + (speakText.length > 100 ? '...' : '');
        speechBubble.style.display = 'block';
    }

    // Show STOP button
    if (stopBtn) stopBtn.style.display = 'flex';

    // Start mouth animation
    avatarEl?.classList.add('avatar-speaking');

    // Cancel any ongoing speech
    window.speechSynthesis.cancel();

    // Small delay to let cancel() complete and voices to load
    setTimeout(() => {
        const utterance = new SpeechSynthesisUtterance(speakText);
        utterance.rate = 1;
        utterance.pitch = 1.05;
        utterance.volume = 1;

        // Pick best voice
        const voices = window.speechSynthesis.getVoices();
        const preferred = voices.find(v => v.name.includes('Google') && v.lang.startsWith('en'))
                       || voices.find(v => v.lang.startsWith('en'));
        if (preferred) utterance.voice = preferred;

        utterance.onend = () => {
            avatarEl?.classList.remove('avatar-speaking');
            if (stopBtn) stopBtn.style.display = 'none';
            setTimeout(() => { if (speechBubble) speechBubble.style.display = 'none'; }, 2000);
        };
        utterance.onerror = (e) => {
            console.warn('Speech error:', e.error);
            avatarEl?.classList.remove('avatar-speaking');
            if (speechBubble) speechBubble.style.display = 'none';
            if (stopBtn) stopBtn.style.display = 'none';
        };

        window.speechSynthesis.speak(utterance);
    }, 150);
}

// ── Pre-warm speech synthesis voices (Chrome requires this) ──
if ('speechSynthesis' in window) {
    // Load voices — Chrome loads them async
    window.speechSynthesis.getVoices();
    window.speechSynthesis.onvoiceschanged = () => {
        window.speechSynthesis.getVoices();
    };

    // Chrome bug workaround: speechSynthesis stops working after ~15s of inactivity.
    // Periodically poke it to keep it alive.
    setInterval(() => {
        if (!window.speechSynthesis.speaking) {
            window.speechSynthesis.cancel();
        }
    }, 5000);
}

// ── Quality Gauge SVG ──
function makeGauge(label, value) {
    const r = 25, c = 2 * Math.PI * r;
    const offset = c - (value / 100) * c;
    const color = value >= 75 ? 'var(--green)' : value >= 50 ? 'var(--orange)' : 'var(--red)';
    return `<div class="gauge">
        <div class="gauge-circle">
            <svg width="60" height="60" viewBox="0 0 60 60">
                <circle class="bg" cx="30" cy="30" r="${r}"/>
                <circle class="fg" cx="30" cy="30" r="${r}" stroke="${color}"
                    stroke-dasharray="${c}" stroke-dashoffset="${offset}"/>
            </svg>
            <span class="value" style="color:${color}">${value}</span>
        </div>
        <div class="gauge-label">${label}</div>
    </div>`;
}

function toggleQuality(msgId) {
    const panel = document.getElementById(`quality_${msgId}`);
    if (panel) panel.classList.toggle('visible');
}

// ── Message Helpers ──
function addMessage(type, text, id) {
    const chat = document.getElementById('chatArea');
    const div = document.createElement('div');
    div.className = `message message-${type}`;
    if (id) div.id = id;

    const bubble = document.createElement('div');
    bubble.className = 'bubble';

    if (type === 'ai') {
        bubble.innerHTML = `
            <div class="ai-meta">
                <div class="ai-avatar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M12 3 2 7l10 4 10-4-10-4Z"/><path d="M2 17l10 4 10-4"/><path d="M2 12l10 4 10-4"/></svg></div>
                <span class="ai-name">Nyay AI</span>
            </div>
            <div class="content"></div>
        `;
        if (text) bubble.querySelector('.content').textContent = text;
    } else {
        if (text) bubble.textContent = text;
    }

    div.appendChild(bubble);
    chat.appendChild(div);
    scrollChat();
    return div;
}

function scrollChat() {
    const chat = document.getElementById('chatArea');
    chat.scrollTop = chat.scrollHeight;
}

// ═══════════════════════════════════════════════
// SIMPLIFY TOGGLE
// ═══════════════════════════════════════════════

async function simplifyAnswer(msgId) {
    const msgEl = document.getElementById(msgId);
    if (!msgEl) return;
    const bubble = msgEl.querySelector('.bubble');
    const claims = bubble.querySelectorAll('.claim');
    const text = claims.length > 0
        ? Array.from(claims).map(c => c.childNodes[0].textContent).join(' ')
        : bubble.childNodes[0]?.textContent || bubble.textContent;

    if (!text.trim()) return;

    // Show loading on button
    const btn = bubble.querySelector('.action-btn:nth-child(2)');
    if (btn) {
        btn.innerHTML = `${icon('loader-circle')}<span>Simplifying</span>`;
        btn.disabled = true;
        refreshIcons();
    }

    try {
        const r = await fetch('/api/simplify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: text.substring(0, 2000) })
        });
        const d = await r.json();

        if (d.simplified) {
            // Remove existing claims
            claims.forEach(c => c.remove());
            // Insert simplified text
            const simpDiv = document.createElement('div');
            simpDiv.style.cssText = 'margin-bottom:10px';
            simpDiv.textContent = d.simplified;
            bubble.insertBefore(simpDiv, bubble.firstChild);

            // Update reading level
            const rl = bubble.querySelector('.reading-level');
            if (rl) {
                rl.innerHTML = `<span class="level">${icon('book-open-check')}${escapeHTML(d.simplified_level)}</span>
                    <span class="grade" style="color:var(--green)">Grade ${d.original_grade} → ${d.simplified_grade}</span>`;
            }
            if (btn) {
                btn.innerHTML = `${icon('check')}<span>Simplified</span>`;
                btn.style.color = 'var(--green)';
                btn.disabled = false;
                refreshIcons();
            }
        }
    } catch(e) {
        if (btn) {
            btn.innerHTML = `${icon('wand-sparkles')}<span>Simplify</span>`;
            btn.disabled = false;
            refreshIcons();
        }
    }
}

// ═══════════════════════════════════════════════
// VOICE I/O
// ═══════════════════════════════════════════════

function toggleVoice() {
    if (isRecording) { stopVoice(); return; }
    if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
        showToast('Voice input not supported in this browser');
        return;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = 'en-IN'; // English (India) — keeps input and output in English

    const input = document.getElementById('queryInput');
    const micBtn = document.getElementById('micBtn');

    recognition.onstart = () => {
        isRecording = true;
        micBtn.classList.add('recording');
        micBtn.innerHTML = icon('square');
        refreshIcons();
    };
    recognition.onresult = (e) => {
        const transcript = Array.from(e.results).map(r => r[0].transcript).join('');
        input.value = transcript;
    };
    recognition.onend = () => { stopVoice(); if (input.value.trim()) sendQuery(); };
    recognition.onerror = () => stopVoice();
    recognition.start();
}

function stopVoice() {
    isRecording = false;
    const micBtn = document.getElementById('micBtn');
    micBtn.classList.remove('recording');
    micBtn.innerHTML = icon('mic');
    refreshIcons();
    if (recognition) { try { recognition.stop(); } catch(e){} recognition = null; }
}

function speakText(msgId) {
    const msgEl = document.getElementById(msgId);
    if (!msgEl) return;
    const bubble = msgEl.querySelector('.bubble');
    const claims = bubble.querySelectorAll('.claim');
    const text = claims.length > 0
        ? Array.from(claims).map(c => c.childNodes[0].textContent).join('. ')
        : bubble.textContent;

    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text.substring(0, 1000));
        utterance.rate = 0.9;
        utterance.pitch = 1;
        document.getElementById('avatarSection')?.classList.add('avatar-speaking');
        utterance.onend = () => document.getElementById('avatarSection')?.classList.remove('avatar-speaking');
        window.speechSynthesis.speak(utterance);
        showToast('Reading aloud...');
    }
}

function copyAnswer(msgId) {
    const msgEl = document.getElementById(msgId);
    if (!msgEl) return;
    const bubble = msgEl.querySelector('.bubble');
    const text = bubble.textContent;
    navigator.clipboard.writeText(text).then(() => showToast('Copied to clipboard'));
}

// ═══════════════════════════════════════════════
// DOCUMENT DRAFTER
// ═══════════════════════════════════════════════

let templates = [];

async function loadTemplates() {
    try {
        const r = await fetch('/api/templates');
        templates = await r.json();
        renderTemplates();
    } catch(e) { console.error('Failed to load templates'); }
}

function renderTemplates() {
    const list = document.getElementById('templateList');
    if (!list) return;

    list.innerHTML = templates.map(t => `
        <div class="template-item" id="tmpl_${t.id}" onclick="selectTemplate('${t.id}', event)">
            <div class="template-icon">${escapeHTML(t.icon)}</div>
            <div class="template-info">
                <h5>${escapeHTML(t.name)}</h5>
                <p>${escapeHTML(t.description)}</p>
            </div>
        </div>
    `).join('');
}

function selectTemplate(id, event) {
    const tmpl = templates.find(t => t.id === id);
    if (!tmpl) return;
    currentDraftTemplate = tmpl;

    // Highlight selected
    document.querySelectorAll('.template-item').forEach(c => c.classList.remove('active'));
    event?.currentTarget?.classList.add('active');

    // Build form
    const form = document.getElementById('draftForm');
    form.innerHTML = tmpl.fields.map(f => {
        const label = f.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
        const isLong = ['details', 'information_sought', 'grounds', 'statements'].includes(f);
        return `<div class="form-group">
            <label>${label}</label>
            ${isLong ? `<textarea id="field_${f}" placeholder="Enter ${label.toLowerCase()}..."></textarea>`
                     : `<input type="text" id="field_${f}" placeholder="Enter ${label.toLowerCase()}...">`}
        </div>`;
    }).join('');

    form.style.display = 'flex';
    document.getElementById('draftGenBtn').style.display = 'flex';
    document.getElementById('draftResult').style.display = 'none';
    document.getElementById('draftPdfBtn').style.display = 'none';
    document.getElementById('vaultEmpty').style.display = 'none';
    refreshIcons();
}

async function generateDraft() {
    if (!currentDraftTemplate) return;
    const btn = document.getElementById('draftGenBtn');
    btn.innerHTML = `${icon('loader-circle')}<span>Generating</span>`;
    btn.disabled = true;
    refreshIcons();

    const fields = {};
    currentDraftTemplate.fields.forEach(f => {
        fields[f] = document.getElementById(`field_${f}`)?.value || '';
    });

    try {
        const r = await fetch('/api/draft', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ template_id: currentDraftTemplate.id, fields })
        });
        const d = await r.json();
        if (d.content) {
            currentDraftDoc = d;
            const result = document.getElementById('draftResult');
            result.innerHTML = `<div class="generated-doc">${escapeHTML(d.content)}</div>`;
            result.style.display = 'block';
            document.getElementById('draftPdfBtn').style.display = 'flex';
            document.getElementById('vaultEmpty').style.display = 'none';
            refreshIcons();
        }
    } catch(e) {
        showToast('Draft generation failed');
    }
    btn.innerHTML = `${icon('refresh-cw')}<span>Regenerate</span>`;
    btn.disabled = false;
    refreshIcons();
}

async function downloadDraftPDF() {
    if (!currentDraftDoc) return;
    try {
        const r = await fetch('/api/draft-pdf', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ document: currentDraftDoc })
        });
        const blob = await r.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `nyay_ai_${currentDraftDoc.template.toLowerCase().replace(/ /g, '_')}.pdf`;
        a.click();
        URL.revokeObjectURL(url);
        showToast('PDF downloaded');
    } catch(e) { showToast('PDF download failed'); }
}

// ── Export conversation PDF ──
async function exportPDF() {
    try {
        const r = await fetch('/api/export-pdf', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session: sessionId })
        });
        if (!r.ok) { showToast('No conversation to export'); return; }
        const blob = await r.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url; a.download = 'nyay_ai_report.pdf'; a.click();
        URL.revokeObjectURL(url);
        showToast('Report exported');
    } catch(e) { showToast('Export failed'); }
}

// ═══════════════════════════════════════════════
// WOW NLP STUDIO
// ═══════════════════════════════════════════════

function runNlpStudioDirect(mode) {
    currentStudioMode = mode;
    const cfg = studioModes[mode] || studioModes.courtroom;
    
    document.getElementById('studioPanel').style.display = 'block';
    document.getElementById('studioPanelTitle').textContent = `${cfg.title} — ${cfg.kicker}`;

    const prompt = document.getElementById('queryInput').value.trim() || cfg.placeholder;

    studioLoading(`Building ${cfg.title}...`);

    let body = {};
    if (mode === 'twin') body = { situation: prompt };
    else if (mode === 'courtroom') body = { query: prompt };
    else if (mode === 'citecheck') body = { citation: prompt };
    else if (mode === 'negotiator') body = { clause: prompt };
    else body = { focus: prompt };

    fetch(cfg.endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    })
    .then(r => r.json())
    .then(data => {
        if (data.error) {
            renderStudioError(data.error);
            return;
        }
        if (mode === 'courtroom') renderCourtroom(data);
        if (mode === 'risk') renderRiskHeatmap(data);
        if (mode === 'twin') renderLegalTwin(data);
        if (mode === 'movie') renderJudgmentMovie(data);
        if (mode === 'contract') renderContractIntel(data);
        if (mode === 'crossexam') renderCrossExam(data);
        if (mode === 'citecheck') renderCiteCheck(data);
        if (mode === 'negotiator') renderAdversarialDraft(data);
    })
    .catch(e => renderStudioError('Could not reach the NLP studio endpoint.'));
}

function studioLoading(label) {
    document.getElementById('studioResult').innerHTML = `
        <div style="display:flex;align-items:center;gap:12px;padding:32px;justify-content:center;color:var(--teal)">
            <iconify-icon icon="lucide:loader-circle" style="animation:spin 1s linear infinite;font-size:24px;"></iconify-icon>
            <span style="font-weight:bold;text-transform:uppercase;letter-spacing:0.1em;font-size:12px;">${escapeHTML(label)}</span>
        </div>
    `;
    refreshIcons();
}

// The runNlpStudioDirect replaces this function entirely, so we remove runNlpStudio

function renderStudioError(message) {
    document.getElementById('studioResult').innerHTML = `
        <div class="studio-empty">
            ${icon('circle-alert')}
            <p>${escapeHTML(message)}</p>
        </div>
    `;
    refreshIcons();
}

function renderSources(sources = []) {
    if (!sources.length) return '';
    return `
        <div class="studio-section-title">${icon('quote')}<span>Evidence Used</span></div>
        <div class="source-grid">
            ${sources.map(s => `
                <div class="source-tile">
                    <strong>Source ${escapeHTML(s.id || 'Web')} · ${escapeHTML(s.doc_name || s)}</strong>
                    ${s.excerpt ? escapeHTML(s.excerpt) : ''}
                </div>
            `).join('')}
        </div>
    `;
}

function renderContractIntel(data) {
    document.getElementById('studioResult').innerHTML = `
        <div class="studio-summary-card" style="border-color: var(--cyan)">
            <h3>${icon('file-spreadsheet')}<span style="color:var(--cyan)">Contract Intelligence</span></h3>
            <p>Smart Fields extracted directly from the document.</p>
        </div>
        <div style="display:flex; flex-direction:column; gap:16px; margin-top:24px;">
            ${Object.entries(data).filter(([k]) => k !== 'error' && k !== 'raw').map(([key, value]) => `
                <div class="glass-panel" style="padding: 16px;">
                    <div style="font-size:10px; font-weight:900; text-transform:uppercase; letter-spacing:0.1em; color:var(--cyan); margin-bottom:8px;">
                        ${escapeHTML(key.replace(/_/g, ' '))}
                    </div>
                    <div style="font-size:14px;">${Array.isArray(value) ? value.map(v => escapeHTML(v)).join('<br>') : escapeHTML(value)}</div>
                </div>
            `).join('')}
        </div>
    `;
    refreshIcons();
}

function renderCrossExam(data) {
    const qs = data.questions || [];
    document.getElementById('studioResult').innerHTML = `
        <div class="studio-summary-card" style="border-color: var(--red)">
            <h3>${icon('crosshair')}<span style="color:var(--red)">Deposition Builder</span></h3>
            <p>Strategic lines of questioning to probe factual weaknesses.</p>
        </div>
        <div style="display:flex; flex-direction:column; gap:24px; margin-top:24px;">
            ${qs.map((q, i) => `
                <div class="glass-panel">
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">
                        <div style="width:24px; height:24px; border-radius:50%; background:var(--red); color:#000; display:flex; align-items:center; justify-content:center; font-weight:bold; font-size:12px;">${i+1}</div>
                        <h4 style="color:var(--red); font-family:'Cabinet Grotesk'; font-size:16px;">${escapeHTML(q.Line_Of_Questioning)}</h4>
                    </div>
                    <div style="margin-bottom:12px; padding-left:32px;">
                        <strong>Q: </strong> ${escapeHTML(q.Question_To_Ask)}
                    </div>
                    <div style="display:grid; grid-template-columns:1fr 1fr; gap:16px; padding-left:32px;">
                        <div style="background:rgba(255,255,255,0.05); padding:12px; border-radius:8px; border-left:3px solid var(--text-dim);">
                            <div style="font-size:10px; text-transform:uppercase; color:var(--text-dim); margin-bottom:4px;">Expected Answer</div>
                            <div style="font-size:12px;">${escapeHTML(q.Expected_Answer)}</div>
                        </div>
                        <div style="background:rgba(248,113,113,0.1); padding:12px; border-radius:8px; border-left:3px solid var(--red);">
                            <div style="font-size:10px; text-transform:uppercase; color:var(--red); margin-bottom:4px;">Contradiction Trap</div>
                            <div style="font-size:12px;">${escapeHTML(q.Contradiction_Trap)}</div>
                        </div>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
    refreshIcons();
}

function renderCiteCheck(data) {
    const statusColor = data.Status?.includes('Good') ? 'var(--green)' : data.Status?.includes('Overruled') ? 'var(--red)' : 'var(--gold)';
    document.getElementById('studioResult').innerHTML = `
        <div class="studio-summary-card" style="border-color: ${statusColor}">
            <h3>${icon('scale')}<span style="color:${statusColor}">${escapeHTML(data.Status || 'Analyzed')}</span></h3>
            <div style="font-family:'JetBrains Mono'; font-size:14px; margin:12px 0;">${escapeHTML(data.citation)}</div>
            <p>${escapeHTML(data.Summary)}</p>
        </div>
        ${renderSources(data.sources || [])}
    `;
    refreshIcons();
}

function renderAdversarialDraft(data) {
    document.getElementById('studioResult').innerHTML = `
        <div class="studio-summary-card" style="border-color: var(--orange)">
            <h3>${icon('pen-tool')}<span style="color:var(--orange)">Adversarial Redline</span></h3>
            <p>Negotiation strategy and user-favorable rewrite.</p>
        </div>
        
        <div class="studio-section-title" style="margin-top:24px;">${icon('shield-alert')}<span>Traps Identified</span></div>
        <div style="display:flex; flex-direction:column; gap:8px;">
            ${(data.Traps_Identified || []).map(t => `
                <div style="background:rgba(240, 217, 97, 0.1); border:1px solid rgba(240, 217, 97, 0.3); padding:12px; border-radius:8px; color:var(--gold); font-size:13px;">
                    • ${escapeHTML(t)}
                </div>
            `).join('')}
        </div>

        <div class="studio-section-title" style="margin-top:24px;">${icon('file-edit')}<span>Favorable Redline</span></div>
        <div style="background:var(--slate-darker); border:1px solid var(--glass-border); padding:20px; border-radius:12px; font-family:'Satoshi'; font-size:15px; line-height:1.6; color:var(--text-main); border-left:4px solid var(--orange);">
            ${escapeHTML(data.Redlined_Clause)}
        </div>

        <div class="studio-section-title" style="margin-top:24px;">${icon('message-square')}<span>Negotiation Strategy</span></div>
        <div style="padding:16px; background:var(--glass); border-radius:12px; font-size:13px; line-height:1.5;">
            ${escapeHTML(data.Negotiation_Strategy)}
        </div>
    `;
    refreshIcons();
}

function renderCourtroom(data) {
    document.getElementById('studioResult').innerHTML = `
        <div class="courtroom-stage">
            <div class="studio-summary-card">
                <h3>${icon('scale')}<span>Issue Before The Bench</span></h3>
                <p>${escapeHTML(data.issue)}</p>
                <div class="risk-meta"><span>Evidence strength ${escapeHTML(data.evidence_strength)}%</span><span>${escapeHTML(data.sources?.length || 0)} sources</span></div>
                <div class="strength-meter" style="--strength:${Number(data.evidence_strength) || 0}%"><span></span></div>
            </div>
            <div class="courtroom-bench">
                ${(data.bench || []).map((b, i) => `
                    <div class="advocate-card ${i === 0 ? 'user-side' : i === 1 ? 'opposition-side' : 'judge-side'}">
                        <h3>${icon(b.icon || 'scale')}<span>${escapeHTML(b.role)}</span></h3>
                        <div class="risk-meta"><span>${escapeHTML(b.stance)}</span></div>
                        <p>${escapeHTML(b.argument)}</p>
                        <p><strong>Evidence:</strong> ${escapeHTML(b.evidence)}</p>
                    </div>
                `).join('')}
            </div>
            <div class="studio-section-title">${icon('messages-square')}<span>Debate Rounds</span></div>
            <div class="debate-rounds">
                ${(data.rounds || []).map(r => `
                    <div class="debate-round">
                        <div class="round-speaker">${escapeHTML(r.speaker)}</div>
                        <div class="round-argument">${escapeHTML(r.argument)}</div>
                        <div class="strength-meter" style="--strength:${Number(r.strength) || 0}%"><span></span></div>
                    </div>
                `).join('')}
            </div>
            ${renderSources(data.sources)}
        </div>
    `;
    refreshIcons();
}

function renderRiskHeatmap(data) {
    const items = data.items || [];
    document.getElementById('studioResult').innerHTML = `
        <div class="studio-summary-card">
            <h3>${icon('flame')}<span>Document Risk Pulse</span></h3>
            <p>Nyay AI scanned clauses for duties, penalties, deadlines, dispute forums, exceptions, and missing safeguards.</p>
            <div class="risk-meta">
                <span>Risk ${escapeHTML(data.risk_level)}</span>
                <span>Score ${escapeHTML(data.risk_score)}%</span>
                <span>${escapeHTML(items.length)} findings</span>
            </div>
            <div class="heat-score" style="--score:${Number(data.risk_score) || 0}%"></div>
        </div>
        <div class="studio-section-title">${icon('scan-search')}<span>Heatmap Findings</span></div>
        <div class="risk-grid">
            ${items.map(item => `
                <div class="risk-card ${escapeHTML(item.severity)}">
                    <h3>${icon(item.severity === 'high' ? 'triangle-alert' : item.severity === 'medium' ? 'timer' : 'info')}<span>${escapeHTML(item.label)}</span></h3>
                    <div class="risk-meta"><span>${escapeHTML(item.severity)}</span><span>${escapeHTML(item.score)}%</span></div>
                    <p>${escapeHTML(item.reason)}</p>
                    <p>${escapeHTML(item.excerpt)}</p>
                </div>
            `).join('')}
        </div>
        ${(data.missing || []).length ? `
            <div class="studio-section-title">${icon('list-checks')}<span>Missing Safeguards To Review</span></div>
            <div class="missing-list">${data.missing.map(m => `<span>${escapeHTML(m)}</span>`).join('')}</div>
        ` : ''}
    `;
    refreshIcons();
}

function renderLegalTwin(data) {
    const signalLabels = Object.entries(data.detected_signals || {})
        .filter(([, value]) => value)
        .map(([key]) => key.replace(/_/g, ' '));
    document.getElementById('studioResult').innerHTML = `
        <div class="studio-summary-card">
            <h3>${icon('route')}<span>Legal Twin Simulation</span></h3>
            <p>${escapeHTML(data.situation)}</p>
            <div class="risk-meta">
                ${(signalLabels.length ? signalLabels : ['general dispute']).map(s => `<span>${escapeHTML(s)}</span>`).join('')}
            </div>
        </div>
        <div class="studio-section-title">${icon('map')}<span>Possible Legal Paths</span></div>
        <div class="path-grid">
            ${(data.paths || []).map(path => `
                <div class="path-card ${path.recommended ? 'recommended' : ''}">
                    <h3>${icon(path.icon || 'route')}<span>${escapeHTML(path.name)}</span></h3>
                    <div class="path-meta">
                        <span>${escapeHTML(path.time)}</span>
                        <span>${escapeHTML(path.difficulty)}</span>
                        <span>risk ${escapeHTML(path.risk)}</span>
                        <span>match ${escapeHTML(path.match)}%</span>
                    </div>
                    <p>${escapeHTML(path.best_when)}</p>
                    <p><strong>Next:</strong> ${escapeHTML(path.next_step)}</p>
                    <div class="missing-list">${(path.docs || []).slice(0, 4).map(d => `<span>${escapeHTML(d)}</span>`).join('')}</div>
                </div>
            `).join('')}
        </div>
        <div class="studio-section-title">${icon('message-circle-question')}<span>Cross-Examination Questions</span></div>
        <div class="missing-list">${(data.questions || []).map(q => `<span>${escapeHTML(q)}</span>`).join('')}</div>
        ${renderSources(data.sources)}
    `;
    refreshIcons();
}

function renderJudgmentMovie(data) {
    document.getElementById('studioResult').innerHTML = `
        <div class="studio-summary-card">
            <h3>${icon('clapperboard')}<span>${escapeHTML(data.title)}</span></h3>
            <p>${escapeHTML(data.runtime)} generated from the uploaded document.</p>
        </div>
        <div class="studio-section-title">${icon('film')}<span>Scene Timeline</span></div>
        <div class="movie-strip">
            ${(data.scenes || []).map((scene, index) => `
                <div class="scene-card" data-scene="${index + 1}">
                    <h3>${icon(index === 4 ? 'badge-check' : 'sparkles')}<span>${escapeHTML(scene.title)}</span></h3>
                    <div class="scene-meta"><span>${escapeHTML(scene.beat)}</span></div>
                    <p><strong>Visual:</strong> ${escapeHTML(scene.visual)}</p>
                    <p><strong>Narration:</strong> ${escapeHTML(scene.narration)}</p>
                </div>
            `).join('')}
        </div>
        ${renderSources(data.sources)}
    `;
    refreshIcons();
}

// ── Knowledge Graph Toggle ──
function toggleGraph() {
    document.getElementById('graphOverlay').classList.toggle('visible');
    if (document.getElementById('graphOverlay').classList.contains('visible')) {
        loadGraph();
    }
}

// ── Toast Notification ──
function showToast(msg) {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = msg;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}

// ═══════════════════════════════════════════════
// DUAL THEME LOGIC
// ═══════════════════════════════════════════════

function loadTheme() {
    const saved = localStorage.getItem('nyay_theme');
    if (saved === 'light') {
        document.documentElement.setAttribute('data-theme', 'light');
    }
}

function toggleTheme() {
    // Show transition flash
    const flash = document.createElement('div');
    flash.className = 'theme-flash';
    document.body.appendChild(flash);
    setTimeout(() => flash.remove(), 600);

    // Swap theme halfway through flash
    setTimeout(() => {
        const html = document.documentElement;
        if (html.getAttribute('data-theme') === 'light') {
            html.removeAttribute('data-theme');
            localStorage.setItem('nyay_theme', 'dark');
        } else {
            html.setAttribute('data-theme', 'light');
            localStorage.setItem('nyay_theme', 'light');
        }
        window.dispatchEvent(new CustomEvent('nyay-theme-change'));
        refreshIcons();
    }, 100);
}
