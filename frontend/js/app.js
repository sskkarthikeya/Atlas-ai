const API = window.APP_CONFIG.API_BASE_URL;

const $ = (id) => document.getElementById(id);
const els = {
  messages: $("messages"), empty: $("empty"), error: $("error"),
  form: $("composer"), input: $("input"), send: $("sendBtn"),
  history: $("history"), sidebar: $("sidebar"), title: $("viewTitle"),
};

// Chat history stays in the browser until the page is closed.
const chats = [];        // { id: conversationId|null, title, messages: [{role, text, meta}] }
let current = null;

function newChat() {
  current = { id: null, title: "New chat", messages: [] };
  chats.unshift(current);
  render();
  els.input.focus();
}

function render() {
  els.messages.innerHTML = "";
  if (current.messages.length === 0) els.messages.appendChild(els.empty);
  current.messages.forEach((m) => addBubble(m.role, m.text, m.meta));
  els.history.innerHTML = "";
  chats.forEach((c) => {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = c.title;
    if (c === current) b.className = "active";
    b.onclick = () => { current = c; render(); els.sidebar.classList.remove("open"); };
    li.appendChild(b);
    els.history.appendChild(li);
  });
}

function addBubble(role, text, meta) {
  if (els.empty.parentNode) els.empty.remove();
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = text; // Keep replies as text instead of treating them as HTML.
  if (role === "assistant" && meta) {
    const tag = document.createElement("span");
    tag.className = "tag";
    tag.textContent = "AI-generated · " + meta;
    div.appendChild(tag);
  }
  els.messages.appendChild(div);
  els.messages.scrollTop = els.messages.scrollHeight;
  return div;
}

function showError(msg) { els.error.textContent = msg; els.error.hidden = false; }
function clearError() { els.error.hidden = true; }

async function sendMessage(text) {
  clearError();
  els.send.disabled = true;
  current.messages.push({ role: "user", text });
  if (current.title === "New chat") current.title = text.slice(0, 40);
  render();

  const typing = document.createElement("div");
  typing.className = "msg assistant typing";
  typing.innerHTML = "<span></span><span></span><span></span>";
  els.messages.appendChild(typing);
  els.messages.scrollTop = els.messages.scrollHeight;

  try {
    const res = await fetch(`${API}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, conversation_id: current.id }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data?.error?.message || `Request failed (${res.status}).`);
    current.id = data.conversation_id;
    current.messages.push({ role: "assistant", text: data.reply, meta: `${data.provider} ${data.model}` });
  } catch (err) {
    const offline = err instanceof TypeError;
    showError(offline ? `Cannot reach the server at ${API}. Is the backend running?` : err.message);
  } finally {
    els.send.disabled = false;
    render();
    els.input.focus();
  }
}

els.form.addEventListener("submit", (e) => {
  e.preventDefault();
  const text = els.input.value.trim();
  if (!text || els.send.disabled) return;
  els.input.value = "";
  els.input.style.height = "auto";
  sendMessage(text);
});
els.input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); els.form.requestSubmit(); }
});
els.input.addEventListener("input", () => {
  els.input.style.height = "auto";
  els.input.style.height = Math.min(els.input.scrollHeight, 160) + "px";
});

$("newChatBtn").onclick = () => { newChat(); els.sidebar.classList.remove("open"); };
$("menuBtn").onclick = () => els.sidebar.classList.toggle("open");

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.onclick = () => {
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    btn.classList.add("active");
    $("view-" + btn.dataset.view).classList.add("active");
    els.title.textContent = btn.textContent;
    els.sidebar.classList.remove("open");
  };
});

newChat();
