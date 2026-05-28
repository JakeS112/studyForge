// ============================================================
// script.js — StudyForge AI Study Guide Generator
// ============================================================

// ── State ────────────────────────────────────────────────────
let currentGuide    = null;   // The full study guide data object
let flashcardIndex  = 0;      // Which flashcard is showing
let cardFlipped     = false;  // Is the current flashcard flipped?
let allFlashcardsVisible = false;

// ── Scroll Helper ────────────────────────────────────────────
function scrollToSection(id) {
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: "smooth" });
}

// ── Tab Switching (file / text) ──────────────────────────────
function switchTab(tab) {
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
  document.getElementById("tab-" + tab).classList.add("active");
  document.getElementById("panel-" + tab).classList.add("active");
}

// ── File Drag & Drop ─────────────────────────────────────────
function handleDragOver(e) {
  e.preventDefault();
  document.getElementById("dropzone").classList.add("drag-over");
}

function handleDragLeave(e) {
  document.getElementById("dropzone").classList.remove("drag-over");
}

function handleDrop(e) {
  e.preventDefault();
  document.getElementById("dropzone").classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file) setFile(file);
}

function handleFileSelect(e) {
  const file = e.target.files[0];
  if (file) setFile(file);
}

function setFile(file) {
  const allowed = ["application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain"];
  const ext = file.name.split(".").pop().toLowerCase();
  if (!["pdf","docx","txt"].includes(ext)) {
    showError("Unsupported file type. Please use PDF, DOCX, or TXT.");
    return;
  }

  // Show the chosen-file chip inside the dropzone
  document.getElementById("file-chosen").style.display = "flex";
  document.getElementById("file-name-display").textContent = file.name;
  document.getElementById("dropzone").classList.add("has-file");

  // Sync to the real file input
  const dt = new DataTransfer();
  dt.items.add(file);
  document.getElementById("file-input").files = dt.files;
}

function removeFile(e) {
  e.stopPropagation();
  document.getElementById("file-input").value = "";
  document.getElementById("file-chosen").style.display = "none";
  document.getElementById("dropzone").classList.remove("has-file");
}

// ── Character / Word Counter ─────────────────────────────────
function updateCharCount() {
  const ta   = document.getElementById("text-input");
  const text = ta.value;
  document.getElementById("char-count").textContent = text.length.toLocaleString();
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  document.getElementById("word-count").textContent = words ? `· ${words.toLocaleString()} words` : "";
}

// ── Loading Overlay ──────────────────────────────────────────
let loadingStepTimer = null;
const STEP_DELAYS = [0, 2000, 4500, 7000, 10000, 13000];

function showLoading() {
  document.getElementById("loading-overlay").style.display = "flex";
  // Reset all steps
  for (let i = 1; i <= 6; i++) {
    const el = document.getElementById("lstep-" + i);
    el.classList.remove("active", "done");
  }
  document.getElementById("lstep-1").classList.add("active");

  // Sequence through steps automatically
  STEP_DELAYS.forEach((delay, idx) => {
    if (idx === 0) return;
    setTimeout(() => {
      const prev = document.getElementById("lstep-" + idx);
      const curr = document.getElementById("lstep-" + (idx + 1));
      if (prev) { prev.classList.remove("active"); prev.classList.add("done"); }
      if (curr) curr.classList.add("active");
    }, delay);
  });
}

function hideLoading() {
  document.getElementById("loading-overlay").style.display = "none";
}

// ── Error Display ────────────────────────────────────────────
function showError(msg) {
  // Re-use a toast or just alert for now
  const toast = document.createElement("div");
  toast.className = "error-toast";
  toast.textContent = msg;
  document.body.appendChild(toast);
  setTimeout(() => toast.classList.add("visible"), 10);
  setTimeout(() => {
    toast.classList.remove("visible");
    setTimeout(() => toast.remove(), 400);
  }, 4000);
}

// ── Generate Study Guide ─────────────────────────────────────
async function generateStudyGuide() {
  const btn = document.getElementById("generate-btn");

  // Determine what we're submitting
  const fileInput  = document.getElementById("file-input");
  const textInput  = document.getElementById("text-input");
  const activeFile = fileInput.files && fileInput.files[0];
  const activeText = textInput.value.trim();

  if (!activeFile && !activeText) {
    showError("Please upload a file or paste some text first.");
    return;
  }

  // Build FormData (works for both file and text)
  const formData = new FormData();
  if (activeFile) {
    formData.append("file", activeFile);
  } else {
    formData.append("text", activeText);
  }

  btn.disabled = true;
  showLoading();

  try {
    const res = await fetch("/generate", {
      method: "POST",
      body: formData          // No Content-Type header — let browser set boundary
    });

    const json = await res.json();

    if (!res.ok || json.error) {
      throw new Error(json.error || "Server error. Please try again.");
    }

    currentGuide = json.data;
    renderResults(currentGuide);

  } catch (err) {
    showError(err.message || "Something went wrong. Please try again.");
  } finally {
    hideLoading();
    btn.disabled = false;
  }
}

// ── Render All Results ───────────────────────────────────────
function renderResults(data) {
  // Meta line
  document.getElementById("results-meta").textContent =
    `Source: ${data.source} · ${(data.word_count || 0).toLocaleString()} words processed`;

  renderSummary(data.summary);
  renderConcepts(data.important_concepts || []);
  renderFlashcards(data.flashcards || []);
  renderQuiz(data.quiz || []);
  renderTerms(data.key_terms || []);

  // Show the results section and scroll to it
  const section = document.getElementById("results-section");
  section.style.display = "block";
  setTimeout(() => scrollToSection("results-section"), 100);

  // Default to summary tab
  showResultTab("summary");
}

// ── Summary ──────────────────────────────────────────────────
function renderSummary(text) {
  const el = document.getElementById("summary-text");
  // Paragraph breaks
  el.innerHTML = text
    .split(/\n+/)
    .filter(p => p.trim())
    .map(p => `<p>${escapeHtml(p)}</p>`)
    .join("");
}

// ── Concepts ─────────────────────────────────────────────────
function renderConcepts(concepts) {
  const grid = document.getElementById("concepts-grid");
  grid.innerHTML = concepts.map(c => `
    <div class="concept-card">
      <div class="concept-title">${escapeHtml(c.concept)}</div>
      <div class="concept-text">${escapeHtml(c.explanation)}</div>
    </div>
  `).join("");
}

// ── Flashcards ───────────────────────────────────────────────
function renderFlashcards(cards) {
  if (!cards.length) return;
  flashcardIndex = 0;
  cardFlipped    = false;
  showFlashcard(0);
  updateFlashcardCounter();

  // Render "all" list
  const allEl = document.getElementById("all-flashcards");
  allEl.innerHTML = cards.map((c, i) => `
    <div class="mini-card">
      <div class="mini-card-q">Q${i + 1}: ${escapeHtml(c.front)}</div>
      <div class="mini-card-a">${escapeHtml(c.back)}</div>
    </div>
  `).join("");
}

function showFlashcard(idx) {
  const cards = currentGuide.flashcards;
  if (!cards || !cards.length) return;
  const card = cards[idx];
  const el   = document.getElementById("flashcard-3d");

  // Reset flip
  cardFlipped = false;
  el.classList.remove("flipped");

  document.getElementById("fc-front-text").textContent = card.front;
  document.getElementById("fc-back-text").textContent  = card.back;
  updateFlashcardCounter();
}

function updateFlashcardCounter() {
  const total = (currentGuide && currentGuide.flashcards) ? currentGuide.flashcards.length : 0;
  document.getElementById("fc-counter").textContent = `${flashcardIndex + 1} / ${total}`;
}

function flipCard() {
  cardFlipped = !cardFlipped;
  document.getElementById("flashcard-3d").classList.toggle("flipped", cardFlipped);
}

function navigateFlashcard(dir) {
  const total = currentGuide.flashcards.length;
  flashcardIndex = (flashcardIndex + dir + total) % total;
  showFlashcard(flashcardIndex);
}

function toggleAllFlashcards() {
  allFlashcardsVisible = !allFlashcardsVisible;
  document.getElementById("all-flashcards").style.display = allFlashcardsVisible ? "grid" : "none";
}

// ── Quiz ─────────────────────────────────────────────────────
function renderQuiz(questions) {
  const container = document.getElementById("quiz-questions");
  container.innerHTML = questions.map((q, qi) => `
    <div class="quiz-question-block" id="qblock-${qi}">
      <div class="q-number">Question ${qi + 1} of ${questions.length}</div>
      <div class="q-text">${escapeHtml(q.question)}</div>
      <div class="q-options">
        ${q.options.map((opt, oi) => `
          <label class="q-option" id="qopt-${qi}-${oi}">
            <input type="radio" name="q${qi}" value="${oi}" />
            ${escapeHtml(opt)}
          </label>
        `).join("")}
      </div>
      <div class="q-explanation" id="qexp-${qi}">${escapeHtml(q.explanation || "")}</div>
    </div>
  `).join("");

  // Reset submit / results
  document.getElementById("quiz-submit-wrap").style.display = "block";
  document.getElementById("quiz-results").style.display = "none";
}

function submitQuiz() {
  const questions = currentGuide.quiz;
  let score = 0;

  questions.forEach((q, qi) => {
    const selected = document.querySelector(`input[name="q${qi}"]:checked`);
    const block    = document.getElementById("qblock-" + qi);
    const expEl    = document.getElementById("qexp-" + qi);

    if (!selected) return; // unanswered

    const chosen  = parseInt(selected.value);
    const correct = q.correct;

    // Highlight options
    q.options.forEach((_, oi) => {
      const optEl = document.getElementById(`qopt-${qi}-${oi}`);
      if (oi === correct) optEl.classList.add("correct-answer");
      else if (oi === chosen && oi !== correct) optEl.classList.add("wrong-answer");
    });

    // Mark block
    block.classList.add(chosen === correct ? "answered-correct" : "answered-wrong");

    // Show explanation
    expEl.style.display = "block";

    if (chosen === correct) score++;

    // Disable further selection
    document.querySelectorAll(`input[name="q${qi}"]`).forEach(r => r.disabled = true);
  });

  // Show score
  const pct  = Math.round((score / questions.length) * 100);
  const emoji = pct === 100 ? "🏆" : pct >= 80 ? "🎉" : pct >= 60 ? "📚" : "💪";
  const resultsEl = document.getElementById("quiz-results");
  resultsEl.innerHTML = `
    <div class="quiz-score-big" style="color:${pct >= 80 ? "var(--green)" : pct >= 60 ? "var(--accent)" : "var(--red)"}">
      ${pct}%
    </div>
    <div class="quiz-score-label">${emoji} You got ${score} out of ${questions.length} correct</div>
    <button class="quiz-retry-btn" onclick="retryQuiz()">Try Again</button>
  `;
  resultsEl.style.display = "block";
  document.getElementById("quiz-submit-wrap").style.display = "none";
}

function retryQuiz() {
  renderQuiz(currentGuide.quiz);
}

// ── Key Terms ────────────────────────────────────────────────
function renderTerms(terms) {
  const grid = document.getElementById("terms-grid");
  grid.innerHTML = terms.map(t => `
    <div class="term-card" data-term="${escapeHtml(t.term).toLowerCase()}">
      <div class="term-word">${escapeHtml(t.term)}</div>
      <div class="term-def">${escapeHtml(t.definition)}</div>
    </div>
  `).join("");
}

function filterTerms() {
  const q     = document.getElementById("terms-search").value.toLowerCase();
  const cards = document.querySelectorAll(".term-card");
  cards.forEach(card => {
    const match = card.dataset.term.includes(q) ||
                  card.querySelector(".term-def").textContent.toLowerCase().includes(q);
    card.classList.toggle("hidden", !match);
  });
}

// ── Results Tab Navigation ───────────────────────────────────
function showResultTab(tabName) {
  document.querySelectorAll(".rtab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".result-panel").forEach(p => p.classList.remove("active"));

  document.querySelector(`.rtab[data-tab="${tabName}"]`).classList.add("active");
  document.getElementById("panel-" + tabName).classList.add("active");
}

// ── Download ─────────────────────────────────────────────────
function downloadStudyGuide() {
  if (!currentGuide) return;

  const lines = [];
  lines.push("# Study Guide: " + (currentGuide.source || "My Notes"));
  lines.push("Generated by StudyForge · " + new Date().toLocaleDateString());
  lines.push("");

  lines.push("## Summary");
  lines.push(currentGuide.summary || "");
  lines.push("");

  lines.push("## Key Terms");
  (currentGuide.key_terms || []).forEach(t => {
    lines.push(`**${t.term}**: ${t.definition}`);
  });
  lines.push("");

  lines.push("## Important Concepts");
  (currentGuide.important_concepts || []).forEach(c => {
    lines.push(`### ${c.concept}`);
    lines.push(c.explanation);
    lines.push("");
  });

  lines.push("## Flashcards");
  (currentGuide.flashcards || []).forEach((f, i) => {
    lines.push(`Q${i + 1}: ${f.front}`);
    lines.push(`A: ${f.back}`);
    lines.push("");
  });

  lines.push("## Quiz");
  (currentGuide.quiz || []).forEach((q, i) => {
    lines.push(`${i + 1}. ${q.question}`);
    q.options.forEach((o, oi) => {
      lines.push(`   ${String.fromCharCode(65 + oi)}. ${o}${oi === q.correct ? " ✓" : ""}`);
    });
    lines.push(`   Explanation: ${q.explanation}`);
    lines.push("");
  });

  const blob = new Blob([lines.join("\n")], { type: "text/plain" });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement("a");
  a.href     = url;
  a.download = "study-guide.txt";
  a.click();
  URL.revokeObjectURL(url);
}

// ── History ──────────────────────────────────────────────────
function getHistory() {
  try { return JSON.parse(localStorage.getItem("studyforge_history") || "[]"); }
  catch { return []; }
}

function saveHistory(arr) {
  localStorage.setItem("studyforge_history", JSON.stringify(arr));
}

function saveToHistory() {
  if (!currentGuide) return;
  const history = getHistory();
  const entry = {
    id:     Date.now(),
    source: currentGuide.source || "Untitled",
    date:   new Date().toLocaleDateString(),
    data:   currentGuide
  };
  history.unshift(entry);
  if (history.length > 20) history.pop();
  saveHistory(history);
  renderHistoryList();
  showError("✅ Saved to history!");   // re-use toast as a success notification
}

function renderHistoryList() {
  const list    = document.getElementById("history-list");
  const history = getHistory();

  if (!history.length) {
    list.innerHTML = `<div class="history-empty">No saved study guides yet.<br/>Generate one and click 💾 Save!</div>`;
    return;
  }

  list.innerHTML = history.map(entry => `
    <div class="history-item" onclick="loadFromHistory(${entry.id})">
      <div class="hi-source">${escapeHtml(entry.source)}</div>
      <div class="hi-meta">${entry.date}</div>
    </div>
  `).join("");
}

function loadFromHistory(id) {
  const history = getHistory();
  const entry   = history.find(h => h.id === id);
  if (!entry) return;
  currentGuide = entry.data;
  renderResults(currentGuide);
  toggleHistory();   // close sidebar
}

function clearHistory() {
  saveHistory([]);
  renderHistoryList();
}

function toggleHistory() {
  const sidebar  = document.getElementById("history-sidebar");
  const overlay  = document.getElementById("history-overlay");
  const isOpen   = sidebar.classList.contains("open");

  if (isOpen) {
    sidebar.classList.remove("open");
    overlay.style.display = "none";
  } else {
    renderHistoryList();
    sidebar.classList.add("open");
    overlay.style.display = "block";
  }
}

// ── Reset App ────────────────────────────────────────────────
function resetApp() {
  currentGuide = null;
  document.getElementById("results-section").style.display = "none";
  document.getElementById("text-input").value = "";
  document.getElementById("char-count").textContent = "0";
  document.getElementById("word-count").textContent = "";
  removeFile({ stopPropagation: () => {} });
  scrollToSection("input-section");
}

// ── Utility ──────────────────────────────────────────────────
function escapeHtml(str) {
  if (typeof str !== "string") return "";
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ── Toast CSS (injected once) ─────────────────────────────────
(function injectToastStyle() {
  const style = document.createElement("style");
  style.textContent = `
    .error-toast {
      position: fixed; bottom: 32px; left: 50%; transform: translateX(-50%) translateY(20px);
      background: #1a1d26; border: 1px solid rgba(255,255,255,0.12);
      color: #f0f1f5; padding: 12px 24px; border-radius: 99px;
      font-size: 0.9rem; z-index: 9999;
      opacity: 0; transition: opacity 0.3s, transform 0.3s;
      box-shadow: 0 8px 32px rgba(0,0,0,0.5);
    }
    .error-toast.visible { opacity: 1; transform: translateX(-50%) translateY(0); }

    .dropzone.drag-over { border-color: var(--accent); background: var(--accent-glow); }
    .dropzone.has-file  { border-color: rgba(82,224,106,0.5); }

    .lstep { padding: 6px 0; font-size: 0.875rem; color: var(--text-muted); transition: color 0.3s; }
    .lstep.active { color: var(--accent); font-weight: 600; }
    .lstep.done   { color: var(--text-secondary); }

    .concept-card {
      background: var(--bg-elevated); border: 1px solid var(--border);
      border-radius: var(--radius-md); padding: 20px 22px;
    }
    .concept-title {
      font-family: var(--font-display); font-size: 1rem; font-weight: 700;
      color: var(--purple); margin-bottom: 8px;
    }
    .concept-text { font-size: 0.875rem; color: var(--text-secondary); line-height: 1.6; }
    .concepts-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; }

    .summary-text p { margin-bottom: 1rem; line-height: 1.75; color: var(--text-secondary); }

    .loading-overlay {
      position: fixed; inset: 0; z-index: 200;
      background: rgba(10,11,15,0.85); backdrop-filter: blur(8px);
      display: flex; align-items: center; justify-content: center;
    }
    .loading-card {
      background: var(--bg-elevated); border: 1px solid var(--border);
      border-radius: var(--radius-xl); padding: 40px 48px;
      text-align: center; min-width: 300px;
      box-shadow: var(--shadow-card);
    }
    .spinner-ring {
      width: 48px; height: 48px; margin: 0 auto 24px;
      border: 3px solid var(--bg-hover);
      border-top-color: var(--accent);
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    .loading-title {
      font-family: var(--font-display); font-size: 1.15rem; font-weight: 700;
      margin-bottom: 20px;
    }
    .loading-steps { text-align: left; }

    .flashcard-3d {
      width: 100%; max-width: 560px; height: 260px; margin: 24px auto;
      perspective: 1200px; cursor: pointer;
      position: relative;
      transform-style: preserve-3d;
      transition: transform 0.55s ease;
    }
    .flashcard-3d.flipped { transform: rotateY(180deg); }
    .card-face {
      position: absolute; inset: 0;
      background: var(--bg-elevated); border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      display: flex; flex-direction: column; align-items: center;
      justify-content: center; padding: 32px;
      backface-visibility: hidden;
    }
    .card-back { transform: rotateY(180deg); background: var(--bg-hover); }
    .flashcard-stage { padding: 0 16px; }
    .flashcard-controls {
      display: flex; align-items: center; justify-content: center; gap: 24px;
      margin-bottom: 4px;
    }
    .fc-nav-btn {
      background: var(--bg-surface); border: 1px solid var(--border);
      color: var(--text-primary); padding: 8px 20px; border-radius: 99px;
      font-size: 0.875rem; cursor: pointer; transition: all var(--transition);
    }
    .fc-nav-btn:hover { border-color: var(--accent); color: var(--accent); }
    .fc-counter { font-size: 0.875rem; color: var(--text-muted); min-width: 60px; text-align: center; }
  `;
  document.head.appendChild(style);
})();