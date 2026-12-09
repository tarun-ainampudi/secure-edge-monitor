const API = "/api/v1";
const PAGE_SIZE = 20;
let offset = 0;

// ---------- Helpers ----------
// Log data is untrusted: always escape before putting it in HTML.
function esc(value) {
  const div = document.createElement("div");
  div.textContent = value ?? "";
  return div.innerHTML;
}

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

// ---------- Tabs ----------
document.querySelectorAll("nav button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("nav button").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab").forEach((t) => t.classList.add("hidden"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.remove("hidden");
    if (btn.dataset.tab === "dead") loadDeadLetters();
  });
});

// ---------- Stats ----------
async function loadStats() {
  const s = await api("/stats");
  const cards = [
    ["Total events", s.total_events],
    ["Acknowledged", s.acknowledged],
    ["Unacknowledged", s.unacknowledged],
    ["Rejected rows", s.dead_letter.total],
    ...Object.entries(s.severity).map(([k, v]) => [k, v]),
  ];
  document.getElementById("stats").innerHTML = cards
    .map(([label, value]) => `<div class="card"><div class="label">${esc(label)}</div><div class="value">${esc(value)}</div></div>`)
    .join("");
}

// ---------- Events ----------
async function loadEvents() {
  const params = new URLSearchParams({ limit: PAGE_SIZE, offset });
  const device = document.getElementById("f-device").value.trim();
  const severity = document.getElementById("f-severity").value;
  const ack = document.getElementById("f-ack").value;
  if (device) params.set("device_id", device);
  if (severity) params.set("severity", severity);
  if (ack) params.set("acknowledged", ack);

  const data = await api("/events?" + params);
  const body = document.getElementById("events-body");
  body.innerHTML = data.events.length
    ? data.events.map(eventRow).join("")
    : `<tr><td colspan="7">No events found</td></tr>`;

  document.getElementById("page-info").textContent = `Page ${offset / PAGE_SIZE + 1}`;
  document.getElementById("prev").disabled = offset === 0;
  document.getElementById("next").disabled = data.events.length < PAGE_SIZE;
}

function eventRow(e) {
  const ackBtn = e.is_acknowledged ? "" : `<button onclick="ackEvent('${esc(e.event_id)}')">Ack</button> `;
  return `<tr>
    <td>${esc(new Date(e.timestamp).toLocaleString())}</td>
    <td>${esc(e.device_id)}</td>
    <td>${esc(e.subsystem)}</td>
    <td><span class="badge ${esc(e.severity)}">${esc(e.severity)}</span></td>
    <td class="msg" title="${esc(e.event_id)}">${esc(e.raw_message)}</td>
    <td>${e.is_acknowledged ? "Acked" + (e.ack_notes ? ": " + esc(e.ack_notes) : "") : "Open"}</td>
    <td class="actions">${ackBtn}<button class="danger" onclick="deleteEvent('${esc(e.event_id)}')">Delete</button></td>
  </tr>`;
}

async function ackEvent(id) {
  const notes = prompt("Operator notes:");
  if (notes === null) return;
  await api(`/events/${encodeURIComponent(id)}/ack`, { method: "PATCH", body: JSON.stringify({ notes }) });
  refresh();
}

async function deleteEvent(id) {
  if (!confirm("Delete this event?")) return;
  await api(`/events/${encodeURIComponent(id)}`, { method: "DELETE" });
  refresh();
}

function refresh() {
  loadStats();
  loadEvents();
}

document.getElementById("f-apply").addEventListener("click", () => { offset = 0; loadEvents(); });
document.getElementById("f-refresh").addEventListener("click", refresh);
document.getElementById("prev").addEventListener("click", () => { offset -= PAGE_SIZE; loadEvents(); });
document.getElementById("next").addEventListener("click", () => { offset += PAGE_SIZE; loadEvents(); });

// ---------- Dead letters ----------
async function loadDeadLetters() {
  const rows = await api("/dead-letters");
  document.getElementById("dead-body").innerHTML = rows.length
    ? rows.map((r) => `<tr><td>${esc(r.reason)}</td><td class="msg">${esc(typeof r.data === "string" ? r.data : JSON.stringify(r.data))}</td></tr>`).join("")
    : `<tr><td colspan="2">No rejected rows</td></tr>`;
}

// ---------- Chat ----------
const chatLog = document.getElementById("chat-log");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");

function addMessage(html, type) {
  const div = document.createElement("div");
  div.className = "msg-bubble " + type;
  div.innerHTML = html;
  chatLog.appendChild(div);
  chatLog.scrollTop = chatLog.scrollHeight;
  return div;
}

function list(items, fmt = (i) => i) {
  return items?.length ? `<ul>${items.map((i) => `<li>${esc(fmt(i))}</li>`).join("")}</ul>` : "<div>None</div>";
}

function renderDiagnostics(r) {
  return `
    <h4>Root cause hypothesis</h4><div>${esc(r.root_cause_hypothesis)}</div>
    <h4>Tools invoked</h4>${list(r.tools_invoked)}
    <h4>Cited events</h4>${list(r.cited_event_ids)}
    <h4>Recommended actions</h4>${list(r.recommended_actions, (a) => `${a.action} (risk: ${a.risk}) - ${a.rationale}`)}
    <h4>Security alerts</h4><div class="alert">${list(r.security_alerts, (a) => `${a.category}: ${a.excerpt}`)}</div>`;
}

chatForm.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const question = chatInput.value.trim();
  if (!question) return;

  addMessage(esc(question), "user");
  chatInput.value = "";
  const pending = addMessage("Thinking...", "bot");

  try {
    const result = await api("/diagnostics/query", { method: "POST", body: JSON.stringify({ question }) });
    pending.innerHTML = renderDiagnostics(result);
  } catch (err) {
    pending.className = "msg-bubble bot error";
    pending.textContent = err.message;
  }
  chatLog.scrollTop = chatLog.scrollHeight;
});

// Enter sends, Shift+Enter adds a new line
chatInput.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter" && !ev.shiftKey) {
    ev.preventDefault();
    chatForm.requestSubmit();
  }
});

// ---------- Init ----------
refresh();
setInterval(loadStats, 10000);
