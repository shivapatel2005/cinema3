/* ============================================================
   CineMate AI — Frontend Script
   ============================================================ */

const chatHistory = document.getElementById("chatHistory");
const userInput   = document.getElementById("userInput");
const sendBtn     = document.getElementById("sendBtn");
const statusBadge = document.getElementById("statusBadge");
const statusText  = document.getElementById("statusText");
const statusDot   = statusBadge.querySelector(".status-dot");
const stepsPanel  = document.getElementById("stepsPanel");
const stepsList   = document.getElementById("stepsList");
const moviesGrid  = document.getElementById("moviesGrid");

let isProcessing = false;

/* ── STATUS HELPERS ─────────────────────────────────────── */
function setStatus(state, label) {
  statusDot.className = `status-dot ${state}`;
  statusText.textContent = label;
}

/* ── AUTO-RESIZE TEXTAREA ───────────────────────────────── */
userInput.addEventListener("input", () => {
  userInput.style.height = "auto";
  userInput.style.height = Math.min(userInput.scrollHeight, 120) + "px";
});

/* ── ENTER KEY SUPPORT ──────────────────────────────────── */
userInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    if (!isProcessing) sendMessage();
  }
});

/* ── SEND EXAMPLE ───────────────────────────────────────── */
function sendExample(text) {
  userInput.value = text;
  userInput.style.height = "auto";
  sendMessage();
}

/* ── APPEND MESSAGE ─────────────────────────────────────── */
function appendMessage(role, content) {
  const div = document.createElement("div");
  div.className = `message ${role === "user" ? "user-message" : "ai-message"} fade-in`;

  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = role === "user" ? "👤" : "🎬";

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.innerHTML = formatMessage(content);

  div.appendChild(avatar);
  div.appendChild(bubble);
  chatHistory.appendChild(div);
  scrollChat();
  return div;
}

/* ── FORMAT AI RESPONSE ─────────────────────────────────── */
function formatMessage(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(/^(\d+\.) /gm, "<br><strong>$1</strong> ")
    .replace(/\n\n/g, "</p><p>")
    .replace(/\n/g, "<br>")
    .replace(/^/, "<p>")
    .replace(/$/, "</p>");
}

/* ── TYPING INDICATOR ───────────────────────────────────── */
function showTyping() {
  const div = document.createElement("div");
  div.className = "message ai-message fade-in";
  div.id = "typingMsg";

  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = "🎬";

  const indicator = document.createElement("div");
  indicator.className = "typing-indicator";
  indicator.innerHTML = `<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>`;

  div.appendChild(avatar);
  div.appendChild(indicator);
  chatHistory.appendChild(div);
  scrollChat();
}

function removeTyping() {
  const el = document.getElementById("typingMsg");
  if (el) el.remove();
}

/* ── RENDER STEPS ───────────────────────────────────────── */
function renderSteps(steps) {
  stepsPanel.style.display = "block";
  stepsList.innerHTML = "";
  steps.forEach((step, i) => {
    const div = document.createElement("div");
    div.className = "step-item";
    div.textContent = step;
    div.style.animationDelay = `${i * 0.3}s`;
    stepsList.appendChild(div);
  });
}

function clearSteps() {
  setTimeout(() => {
    stepsPanel.style.display = "none";
    stepsList.innerHTML = "";
  }, 3000);
}

/* ── RENDER MOVIE CARDS ─────────────────────────────────── */
function renderMovies(movies) {
  moviesGrid.innerHTML = "";
  if (!movies || movies.length === 0) return;

  movies.forEach((m) => {
    const card = document.createElement("div");
    card.className = "movie-card";

    const posterHtml = m.poster
      ? `<img class="card-poster" src="${m.poster}" alt="${m.title}" loading="lazy" onerror="this.parentNode.innerHTML='<div class=\\"card-poster-placeholder\\">🎬</div>'">`
      : `<div class="card-poster-placeholder">🎬</div>`;

    card.innerHTML = `
      ${posterHtml}
      <div class="card-body">
        <div class="card-title">${m.title}</div>
        <div class="card-meta">
          <span class="card-rating">⭐ ${m.rating || "N/A"}</span>
          <span class="card-year">${m.release_date || ""}</span>
        </div>
        <div class="card-overview">${m.overview || ""}</div>
      </div>
    `;
    moviesGrid.appendChild(card);
  });
}

/* ── UPDATE MEMORY SIDEBAR ──────────────────────────────── */
function updateMemory(mem) {
  if (!mem) return;

  renderTags("memGenres", mem.favorite_genres);
  renderTags("memActors", mem.favorite_actors);
  renderTags("memLanguages", mem.preferred_languages);
  renderTags("memHistory", mem.previous_recommendations);
}

function renderTags(containerId, items) {
  const el = document.getElementById(containerId);
  if (!el) return;

  if (!items || items.length === 0) {
    el.innerHTML = `<span class="empty-tag">None yet</span>`;
    return;
  }

  el.innerHTML = items
    .map((item) => `<span class="memory-tag">${item}</span>`)
    .join("");
}

/* ── SCROLL CHAT ─────────────────────────────────────────── */
function scrollChat() {
  chatHistory.scrollTo({ top: chatHistory.scrollHeight, behavior: "smooth" });
}

/* ── SEND MESSAGE ────────────────────────────────────────── */
async function sendMessage() {
  const msg = userInput.value.trim();
  if (!msg || isProcessing) return;

  isProcessing = true;
  sendBtn.disabled = true;
  userInput.value = "";
  userInput.style.height = "auto";

  // Show user message
  appendMessage("user", msg);

  // Clear previous movies
  moviesGrid.innerHTML = "";

  // Show typing
  showTyping();
  setStatus("planning", "Planning...");

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: msg }),
    });

    const data = await res.json();

    // Show planning steps
    setStatus("searching", "Searching...");
    if (data.steps && data.steps.length) {
      renderSteps(data.steps);
    }

    // Wait for step animation to start, then proceed
    await delay(600);
    setStatus("recommending", "Recommending...");
    await delay(800);

    removeTyping();

    // Show AI response
    appendMessage("assistant", data.response || "No recommendations found.");

    // Show movies
    setStatus("done", "Done ✓");
    if (data.movies && data.movies.length) {
      renderMovies(data.movies);
    }

    // Update memory sidebar
    if (data.memory) {
      updateMemory(data.memory);
    }

    // Clear steps after delay
    clearSteps();

    // Reset status
    setTimeout(() => setStatus("idle", "Idle"), 4000);

  } catch (err) {
    removeTyping();
    appendMessage("assistant", "⚠️ Connection error. Please check your setup and try again.");
    setStatus("idle", "Idle");
    stepsPanel.style.display = "none";
  }

  isProcessing = false;
  sendBtn.disabled = false;
  userInput.focus();
}

/* ── CLEAR SESSION ───────────────────────────────────────── */
async function clearSession() {
  try {
    await fetch("/api/clear", { method: "POST" });
  } catch (_) {}

  chatHistory.innerHTML = `
    <div class="message ai-message fade-in">
      <div class="message-avatar">🎬</div>
      <div class="message-bubble">
        <p>Session cleared! Let's start fresh. 🎬</p>
        <p>What kind of movies are you in the mood for today?</p>
      </div>
    </div>
  `;

  moviesGrid.innerHTML = "";
  stepsPanel.style.display = "none";
  updateMemory({ favorite_genres: [], favorite_actors: [], preferred_languages: [], previous_recommendations: [] });
  setStatus("idle", "Idle");
}

/* ── UTILITY ─────────────────────────────────────────────── */
function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/* ── INIT ────────────────────────────────────────────────── */
(async function init() {
  // Load any existing memory on page load
  try {
    const res = await fetch("/api/memory");
    const data = await res.json();
    if (data.memory) updateMemory(data.memory);
  } catch (_) {}

  userInput.focus();
})();
