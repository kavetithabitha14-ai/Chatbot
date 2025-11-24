const el = id => document.getElementById(id);

const questionInput = el("questionInput");
const validateBtn = el("validateBtn");
const refineBtn = el("refineBtn");
const similarBtn = el("similarBtn");
const statusEl = el("status");
const validationBox = el("validationBox");
const historyList = el("historyList");
const similarBox = el("similarBox");

let history = [];
let lastRefinement = "";

function setStatus(msg, type="") {
  statusEl.textContent = msg;
  statusEl.className = "status " + type;
}

function renderHistory() {
  historyList.innerHTML = "";
  if (history.length === 0) {
    historyList.textContent = "No refinements yet.";
    historyList.classList.add("muted");
    return;
  }
  historyList.classList.remove("muted");

  history.forEach(h => {
    const li = document.createElement("li");
    li.textContent = h;
    historyList.appendChild(li);
  });
}

validateBtn.addEventListener("click", async () => {
  const text = questionInput.value.trim();
  if (!text) return;

  setStatus("Validating...", "busy");
  const r = await fetch("/validate", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({text})
  });

  const data = await r.json();
  validationBox.textContent = `${data.valid ? "✅ Valid" : "❌ Invalid"} — ${data.explanation}`;
  validationBox.classList.remove("muted");

  refineBtn.disabled = !data.valid;
  similarBtn.disabled = false;
  setStatus("Done", "ok");
});

refineBtn.addEventListener("click", async () => {
  const question = questionInput.value.trim();
  if (!question) return;

  setStatus("Refining...", "busy");

  const r = await fetch("/refine", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({question, last_refinement: lastRefinement})
  });

  const data = await r.json();
  lastRefinement = data.refined;
  history.push(data.refined);

  renderHistory();
  setStatus("Done", "ok");
});

similarBtn.addEventListener("click", async () => {
  const query = history[history.length - 1] || questionInput.value.trim();
  if (!query) return;

  setStatus("Searching...", "busy");

  const r = await fetch(`/similar?threshold=0.75&top_k=5`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({text: query})
  });

  const data = await r.json();

  if (data.similar_questions.length === 0) {
    similarBox.textContent = "No matches.";
  } else {
    similarBox.innerHTML = data.similar_questions.map(q => `
      <div>
        <b>${q.question}</b><br/>
        <small>${q.domain} / ${q.subdomain} / ${q.complexity} — score ${q.similarity_score.toFixed(3)}</small>
      </div>
    `).join("<hr/>");
  }

  similarBox.classList.remove("muted");
  setStatus("Done", "ok");
});
