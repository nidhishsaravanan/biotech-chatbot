/* =============================================
   NeuroviaX AI — main.js
   Frontend ↔ FastAPI Backend Bridge
   Paste in: static/js/main.js
   ============================================= */

const API = "http://localhost:8000/api";

/* ══════════════════════════════════════════
   UTILITY HELPERS
══════════════════════════════════════════ */

// Get/set current user from sessionStorage
const NVX = {
  get username() { return sessionStorage.getItem("nvx_username") || ""; },
  get name()     { return sessionStorage.getItem("nvx_name")     || ""; },
  get email()    { return sessionStorage.getItem("nvx_email")    || ""; },
  get level()    { return sessionStorage.getItem("nvx_level")    || "intermediate"; },
  get xp()       { return sessionStorage.getItem("nvx_xp")       || "0"; },

  save(data) {
    sessionStorage.setItem("nvx_username", data.username || "");
    sessionStorage.setItem("nvx_name",     data.name     || "");
    sessionStorage.setItem("nvx_email",    data.email    || "");
    sessionStorage.setItem("nvx_level",    data.level    || "intermediate");
    sessionStorage.setItem("nvx_xp",       data.xp       || "0");
  },

  clear() {
    ["nvx_username","nvx_name","nvx_email","nvx_level","nvx_xp","nvx_scores"]
      .forEach(k => sessionStorage.removeItem(k));
  },

  isLoggedIn() { return !!this.username; },
};

// Generic API call wrapper
async function apiCall(endpoint, method = "GET", body = null) {
  try {
    const opts = {
      method,
      headers: { "Content-Type": "application/json" },
    };
    if (body) opts.body = JSON.stringify(body);
    const res  = await fetch(`${API}${endpoint}`, opts);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "API error");
    return data;
  } catch (err) {
    console.error(`[NeuroviaX] API error at ${endpoint}:`, err.message);
    throw err;
  }
}

// Show toast notification
function showToast(msg, type = "info") {
  // Remove existing
  document.querySelectorAll(".nvx-toast").forEach(t => t.remove());

  const colors = {
    success: "linear-gradient(135deg,rgba(168,255,62,0.15),rgba(0,245,255,0.1))",
    error:   "linear-gradient(135deg,rgba(239,68,68,0.15),rgba(239,68,68,0.05))",
    info:    "linear-gradient(135deg,rgba(0,245,255,0.12),rgba(123,79,255,0.08))",
  };
  const borders = { success:"rgba(168,255,62,0.4)", error:"rgba(239,68,68,0.4)", info:"rgba(0,245,255,0.3)" };
  const icons   = { success:"✓", error:"⚠", info:"ℹ" };

  const toast = document.createElement("div");
  toast.className = "nvx-toast";
  toast.style.cssText = `
    position:fixed; bottom:70px; left:50%; transform:translateX(-50%);
    background:${colors[type]}; border:1px solid ${borders[type]};
    backdrop-filter:blur(12px); border-radius:10px;
    padding:0.8rem 1.5rem; z-index:9999;
    font-family:'Rajdhani',sans-serif; font-size:0.9rem;
    color:#e8f4ff; letter-spacing:0.04em;
    display:flex; align-items:center; gap:0.6rem;
    box-shadow:0 8px 32px rgba(0,0,0,0.4);
    animation:toastIn 0.3s cubic-bezier(0.22,1,0.36,1);
    white-space:nowrap;
  `;
  toast.innerHTML = `<span style="font-size:1rem">${icons[type]}</span> ${msg}`;
  document.body.appendChild(toast);

  // Inject keyframe once
  if (!document.getElementById("nvx-toast-style")) {
    const s = document.createElement("style");
    s.id = "nvx-toast-style";
    s.textContent = `
      @keyframes toastIn {
        from { opacity:0; transform:translateX(-50%) translateY(12px); }
        to   { opacity:1; transform:translateX(-50%) translateY(0); }
      }`;
    document.head.appendChild(s);
  }

  setTimeout(() => toast.remove(), 3000);
}

// Set button loading state
function setLoading(btnId, loading, text = "Loading...") {
  const btn = document.getElementById(btnId);
  if (!btn) return;
  if (loading) {
    btn.dataset.origText = btn.textContent;
    btn.textContent = text;
    btn.disabled = true;
    btn.style.opacity = "0.7";
  } else {
    btn.textContent = btn.dataset.origText || text;
    btn.disabled = false;
    btn.style.opacity = "1";
  }
}

/* ══════════════════════════════════════════
   AUTH — login.html
══════════════════════════════════════════ */

async function handleLogin(event) {
  if (event) event.preventDefault();

  const username = document.getElementById("login-username")?.value.trim();
  const password = document.getElementById("login-password")?.value.trim();
  const errEl    = document.getElementById("login-error");
  const okEl     = document.getElementById("login-success");

  if (errEl) errEl.style.display = "none";
  if (okEl)  okEl.style.display  = "none";

  if (!username || !password) {
    if (errEl) { errEl.textContent = "⚠ Please fill in both fields."; errEl.style.display = "block"; }
    return;
  }

  setLoading("loginBtn", true, "Authenticating...");

  try {
    const data = await apiCall("/login", "POST", { username, password });
    NVX.save(data);
    if (okEl) { okEl.textContent = `✓ Welcome back, ${data.name}! Redirecting...`; okEl.style.display = "block"; }
    showToast(`Welcome back, ${data.name}!`, "success");
    setTimeout(() => { window.location.href = "learn.html"; }, 1200);
  } catch (err) {
    if (errEl) { errEl.textContent = `⚠ ${err.message}`; errEl.style.display = "block"; }
    setLoading("loginBtn", false);
  }
}

async function handleRegister(event) {
  if (event) event.preventDefault();

  const full_name = document.getElementById("reg-name")?.value.trim();
  const username  = document.getElementById("reg-username")?.value.trim();
  const email     = document.getElementById("reg-email")?.value.trim();
  const level     = document.getElementById("reg-level")?.value;
  const password  = document.getElementById("reg-password")?.value.trim();
  const errEl     = document.getElementById("signup-error");
  const okEl      = document.getElementById("signup-success");

  if (errEl) errEl.style.display = "none";
  if (okEl)  okEl.style.display  = "none";

  if (!full_name || !username || !email || !level || !password) {
    if (errEl) { errEl.textContent = "⚠ Please fill in all fields."; errEl.style.display = "block"; }
    return;
  }

  setLoading("registerBtn", true, "Creating account...");

  try {
    const data = await apiCall("/register", "POST", { full_name, username, email, level, password });
    NVX.save({ ...data, email });
    if (okEl) { okEl.textContent = "✓ Account created! Redirecting..."; okEl.style.display = "block"; }
    showToast("Account created successfully!", "success");
    setTimeout(() => { window.location.href = "learn.html"; }, 1200);
  } catch (err) {
    if (errEl) { errEl.textContent = `⚠ ${err.message}`; errEl.style.display = "block"; }
    setLoading("registerBtn", false);
  }
}

function handleLogout() {
  NVX.clear();
  showToast("Logged out successfully", "info");
  setTimeout(() => { window.location.href = "index.html"; }, 800);
}

/* ══════════════════════════════════════════
   CHAT — learn.html
══════════════════════════════════════════ */

// Chat history array
let chatHistory = [];

async function sendChatMessage(userMessage) {
  if (!userMessage.trim()) return;

  // Add to UI instantly
  appendChatBubble("user", userMessage);
  chatHistory.push({ role: "user", content: userMessage });

  // Hide quick chips after first message
  const chips = document.getElementById("quickChips");
  if (chips) chips.style.display = "none";

  // Show typing indicator
  showTypingIndicator();

  try {
    const data = await apiCall("/chat", "POST", {
      message:  userMessage,
      username: NVX.username || "guest",
      level:    NVX.level,
      history:  chatHistory.slice(-6),
    });

    hideTypingIndicator();

    // Add AI reply to UI
    appendChatBubble("ai", data.reply);
    chatHistory.push({ role: "assistant", content: data.reply });

    // If AI returned a pathway → render path card
    if (data.pathway && data.pathway.length > 0) {
      appendPathCard(data.pathway);
    }

  } catch (err) {
    hideTypingIndicator();
    appendChatBubble("ai",
      `⚠ Connection issue. Make sure the server is running at <strong>localhost:8000</strong><br/>
       <span style="font-size:0.8rem;color:rgba(200,230,255,0.5)">Error: ${err.message}</span>`
    );
  }
}

function appendChatBubble(role, html) {
  const box    = document.getElementById("chatMessages");
  if (!box) return;

  const name   = NVX.name || "You";
  const initials = name.substring(0,2).toUpperCase();

  const div    = document.createElement("div");
  div.className = `msg ${role}`;
  div.innerHTML = `
    <div class="msg-avatar ${role === "ai" ? "ai" : "user-av"}">
      ${role === "ai" ? "NX" : initials}
    </div>
    <div class="msg-bubble">${html}</div>`;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function appendPathCard(steps) {
  const box = document.getElementById("chatMessages");
  if (!box) return;

  const last = box.querySelector(".msg.ai:last-child .msg-bubble");
  if (!last) return;

  const card = document.createElement("div");
  card.className = "path-card";
  card.innerHTML = `
    <div class="path-card-title">📍 Your Personalised Learning Path</div>
    ${steps.map((s, i) => `
      <div class="path-step">
        <div class="path-num">${i + 1}</div>
        <span>${s}</span>
      </div>`).join("")}
    <button class="path-start-btn" onclick="window.location.href='quiz.html'">
      Start Learning →
    </button>`;
  last.appendChild(card);
  box.scrollTop = box.scrollHeight;
}

function showTypingIndicator() {
  const box = document.getElementById("chatMessages");
  if (!box) return;
  const div = document.createElement("div");
  div.className = "msg ai"; div.id = "typingIndicator";
  div.innerHTML = `
    <div class="msg-avatar ai">NX</div>
    <div class="msg-bubble">
      <div class="typing-dots">
        <span></span><span></span><span></span>
      </div>
    </div>`;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function hideTypingIndicator() {
  document.getElementById("typingIndicator")?.remove();
}

// Called from learn.html send button
function sendMessage() {
  const input = document.getElementById("chatInput");
  if (!input) return;
  const msg = input.value.trim();
  if (!msg) return;
  input.value = "";
  input.style.height = "auto";
  sendChatMessage(msg);
}

// Called from quick chip buttons
function sendChip(text) {
  sendChatMessage(text);
}

function handleKey(e) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

function autoResize(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 120) + "px";
}

/* ══════════════════════════════════════════
   LESSON GENERATOR — learn.html
══════════════════════════════════════════ */

async function loadLesson(topic) {
  const lessonBox = document.getElementById("lessonContent");
  const loadingEl = document.getElementById("lessonLoading");
  const titleEl   = document.getElementById("lessonTitle");
  const bodyEl    = document.getElementById("lessonBody");

  if (loadingEl) loadingEl.style.display = "flex";
  if (lessonBox) lessonBox.classList.add("d-none");

  try {
    const data = await apiCall("/lesson", "POST", {
      topic,
      level:    NVX.level,
      username: NVX.username || "guest",
    });

    if (loadingEl) loadingEl.style.display = "none";
    if (lessonBox) lessonBox.classList.remove("d-none");
    if (titleEl)   titleEl.textContent = topic;
    if (bodyEl)    bodyEl.innerHTML    = formatLesson(data.lesson);

    showToast(`Lesson loaded: ${topic}`, "success");
  } catch (err) {
    if (loadingEl) loadingEl.style.display = "none";
    if (bodyEl)    bodyEl.innerHTML = `<p style="color:#ef4444">⚠ Could not load lesson. Check server connection.</p>`;
    showToast("Failed to load lesson", "error");
  }
}

// Convert markdown-like lesson to HTML
function formatLesson(text) {
  return text
    .replace(/## (.+)/g, '<h4 style="color:var(--cyan);margin:1.2rem 0 0.5rem;font-family:\'Orbitron\',sans-serif;font-size:0.9rem;letter-spacing:0.08em">$1</h4>')
    .replace(/\*\*(.+?)\*\*/g, '<strong style="color:#e8f4ff">$1</strong>')
    .replace(/\* (.+)/g, '<li style="color:rgba(200,230,255,0.8);margin-bottom:0.3rem">$1</li>')
    .replace(/(<li.*<\/li>)/gs, '<ul style="padding-left:1.2rem;margin-bottom:0.8rem">$1</ul>')
    .replace(/\n\n/g, '</p><p style="margin-bottom:0.8rem;color:rgba(200,230,255,0.75);line-height:1.8">')
    .replace(/^/, '<p style="margin-bottom:0.8rem;color:rgba(200,230,255,0.75);line-height:1.8">')
    .replace(/$/, '</p>');
}

/* ══════════════════════════════════════════
   QUIZ — quiz.html
══════════════════════════════════════════ */

// Store AI-generated questions globally
let aiQuestions = [];

async function fetchAIQuiz(topic, numQuestions = 5) {
  try {
    showToast("Generating AI questions...", "info");
    const data = await apiCall("/quiz/generate", "POST", {
      topic,
      level:         NVX.level,
      num_questions: numQuestions,
      username:      NVX.username || "guest",
    });
    aiQuestions = data.questions;
    showToast(`${aiQuestions.length} AI questions ready!`, "success");
    return aiQuestions;
  } catch (err) {
    showToast("Using offline questions", "info");
    return [];   // fallback to built-in questions in quiz.html
  }
}

async function submitQuizToServer(topic, mode, questions, answers) {
  try {
    const data = await apiCall("/quiz/submit", "POST", {
      username: NVX.username || "guest",
      topic,
      mode,
      questions,
      answers,
    });

    // Save score to sessionStorage for dashboard
    const scores = JSON.parse(sessionStorage.getItem("nvx_scores") || "[]");
    scores.push({
      pct:   data.result.percentage,
      score: data.result.correct,
      tot:   data.result.total,
      topic,
      date:  new Date().toISOString(),
    });
    sessionStorage.setItem("nvx_scores", JSON.stringify(scores));

    // Update XP display
    if (NVX.username) {
      const newXP = parseInt(NVX.xp) + data.result.xp_earned;
      sessionStorage.setItem("nvx_xp", newXP);
    }

    showToast(`+${data.result.xp_earned} XP earned!`, "success");
    return data.result;
  } catch (err) {
    showToast("Score saved locally", "info");
    return null;
  }
}

/* ══════════════════════════════════════════
   DASHBOARD — dashboard.html
══════════════════════════════════════════ */

async function loadDashboard() {
  if (!NVX.username) {
    // No user logged in — use sessionStorage data (offline mode)
    console.log("[NeuroviaX] No user logged in — using local data");
    return;
  }

  try {
    const data = await apiCall(`/dashboard/${NVX.username}`, "GET");

    // Update stat cards
    animateCount("s-topics",  data.topics_studied);
    animateCount("s-quizzes", data.total_quizzes);
    animateCount("s-avg",     data.avg_score, "%");
    animateCount("s-streak",  data.streak);

    // Update XP bar
    const xpPct = Math.min((data.xp / 500) * 100, 100);
    const xpBar = document.getElementById("xpBar");
    const xpTot = document.getElementById("xpTotal");
    if (xpBar) setTimeout(() => xpBar.style.width = xpPct + "%", 400);
    if (xpTot) xpTot.textContent = `${data.xp} XP`;

    // Update recommendation cards
    if (data.learning_path?.ai_recs?.length > 0) {
      updateRecCards(data.learning_path.ai_recs);
    }

    showToast("Dashboard updated!", "success");
  } catch (err) {
    console.log("[NeuroviaX] Dashboard using local data:", err.message);
  }
}

function animateCount(elId, target, suffix = "") {
  const el = document.getElementById(elId);
  if (!el) return;
  let current = 0;
  const step  = target / 50;
  const timer = setInterval(() => {
    current = Math.min(current + step, target);
    el.textContent = Math.round(current) + suffix;
    if (current >= target) clearInterval(timer);
  }, 20);
}

function updateRecCards(recs) {
  const grid = document.getElementById("recCards");
  if (!grid || !recs.length) return;
  grid.innerHTML = "";

  const colors = {
    urgent:    { bg: "rgba(239,68,68,0.08)",   border: "rgba(239,68,68,0.2)",   icon: "🔴" },
    suggested: { bg: "rgba(245,158,11,0.06)",  border: "rgba(245,158,11,0.2)",  icon: "🟡" },
    next:      { bg: "rgba(168,255,62,0.06)",  border: "rgba(168,255,62,0.2)",  icon: "🟢" },
  };

  recs.forEach(r => {
    const c   = colors[r.priority] || colors.next;
    const div = document.createElement("div");
    div.className = "rec-card";
    div.style.background  = c.bg;
    div.style.borderColor = c.border;
    div.innerHTML = `
      <div class="rec-priority">${c.icon} ${r.priority.charAt(0).toUpperCase() + r.priority.slice(1)}</div>
      <div class="rec-topic-name">${r.topic}</div>
      <div class="rec-reason">${r.reason}</div>
      <a href="${r.priority === "urgent" ? "learn.html" : "quiz.html"}" class="rec-btn">
        ${r.priority === "urgent" ? "Study Now →" : "Take Quiz →"}
      </a>`;
    grid.appendChild(div);
  });
}

/* ══════════════════════════════════════════
   GREETING — extract name from email
══════════════════════════════════════════ */

function getDisplayName() {
  if (NVX.name) return NVX.name;
  if (NVX.email) {
    const local = NVX.email.split("@")[0];
    const part  = local.split(/[._-]/)[0];
    return part.charAt(0).toUpperCase() + part.slice(1);
  }
  return "there";
}

function setGreeting() {
  const greetEl  = document.getElementById("greetName");
  const nameEl   = document.getElementById("navName");
  const avatarEl = document.getElementById("navAvatar");
  const name     = getDisplayName();

  if (greetEl)  greetEl.textContent  = name;
  if (nameEl)   nameEl.textContent   = name;
  if (avatarEl) avatarEl.textContent = name.substring(0, 2).toUpperCase();
}

/* ══════════════════════════════════════════
   HEALTH CHECK — verify server is running
══════════════════════════════════════════ */

async function checkServerHealth() {
  try {
    const data = await apiCall("/health");
    console.log(`[NeuroviaX] Server online — ${data.app} v${data.version}`);
    return true;
  } catch {
    console.warn("[NeuroviaX] Server offline — running in offline mode");
    return false;
  }
}

/* ══════════════════════════════════════════
   AUTO INIT — runs on every page load
══════════════════════════════════════════ */

document.addEventListener("DOMContentLoaded", async () => {
  const page = window.location.pathname.split("/").pop() || "index.html";

  // Always set greeting if elements exist
  setGreeting();

  // Logout buttons
  document.querySelectorAll(".nav-logout, .logout-btn").forEach(btn => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      handleLogout();
    });
  });

  // Page-specific init
  switch (page) {
    case "login.html":
      // Wire up login form submit via Enter key
      document.getElementById("login-password")?.addEventListener("keydown", e => {
        if (e.key === "Enter") handleLogin(e);
      });
      break;

    case "learn.html":
      await checkServerHealth();
      break;

    case "dashboard.html":
      await loadDashboard();
      break;

    case "quiz.html":
      // Quiz page handles itself — no extra init needed
      break;
  }

  console.log(`[NeuroviaX] Page ready: ${page}`);
});