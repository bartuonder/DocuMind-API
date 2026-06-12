const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const browseLink = document.getElementById("browseLink");
const uploadInner = document.getElementById("uploadInner");
const uploadProgress = document.getElementById("uploadProgress");
const uploadProgressText = document.getElementById("uploadProgressText");
const docList = document.getElementById("docList");
const docEmpty = document.getElementById("docEmpty");
const docCount = document.getElementById("docCount");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const sendBtn = document.getElementById("sendBtn");
const chatMessages = document.getElementById("chatMessages");
const toastStack = document.getElementById("toastStack");
const apiStatus = document.getElementById("apiStatus");
const apiStatusText = document.getElementById("apiStatusText");

const documents = new Map();
const pollTimers = new Map();

async function checkHealth() {
  try {
    const res = await fetch("/health");
    if (res.ok) {
      apiStatus.classList.add("online");
      apiStatus.classList.remove("offline");
      apiStatusText.textContent = "Çevrimiçi";
    } else {
      throw new Error();
    }
  } catch {
    apiStatus.classList.add("offline");
    apiStatus.classList.remove("online");
    apiStatusText.textContent = "Çevrimdışı";
  }
}

checkHealth();
setInterval(checkHealth, 15000);

function showToast(message, type = "success") {
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  toastStack.appendChild(toast);
  setTimeout(() => {
    toast.classList.add("leaving");
    toast.addEventListener("animationend", () => toast.remove());
  }, 4200);
}

browseLink.addEventListener("click", (e) => {
  e.stopPropagation();
  fileInput.click();
});

dropZone.addEventListener("click", () => fileInput.click());

["dragenter", "dragover"].forEach((evt) =>
  dropZone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  })
);

["dragleave", "drop"].forEach((evt) =>
  dropZone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
  })
);

dropZone.addEventListener("drop", (e) => {
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  if (file) uploadFile(file);
  fileInput.value = "";
});

async function uploadFile(file) {
  uploadInner.hidden = true;
  uploadProgress.hidden = false;
  uploadProgressText.textContent = `${file.name} yükleniyor...`;

  const formData = new FormData();
  formData.append("file", file, file.name);

  try {
    const res = await fetch("/documents", { method: "POST", body: formData });
    if (!res.ok) {
      const detail = (await res.json()).detail || "Yükleme başarısız";
      throw new Error(detail);
    }
    const body = await res.json();
    showToast(`"${file.name}" kabul edildi, işleniyor`, "success");
    addDocument(body.document_id, file.name, body.status);
    startPolling(body.document_id);
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    uploadInner.hidden = false;
    uploadProgress.hidden = true;
  }
}

function addDocument(id, filename, status) {
  docEmpty.style.display = "none";
  const item = document.createElement("li");
  item.className = "doc-item";
  item.id = `doc-${id}`;
  item.innerHTML = `
    <span class="doc-name" title="${filename}">${filename}</span>
    <span class="doc-status ${status}">${statusLabel(status)}</span>
  `;
  docList.prepend(item);
  documents.set(id, { filename, status });
  docCount.textContent = documents.size;
}

function updateDocument(id, status, chunkCount) {
  const item = document.getElementById(`doc-${id}`);
  if (!item) return;
  const statusEl = item.querySelector(".doc-status");
  statusEl.className = `doc-status ${status}`;
  statusEl.textContent = statusLabel(status, chunkCount);
  const doc = documents.get(id);
  if (doc) doc.status = status;
}

function statusLabel(status, chunkCount) {
  switch (status) {
    case "pending": return "Sırada";
    case "processing": return "İşleniyor";
    case "completed": return chunkCount ? `Hazır · ${chunkCount} parça` : "Hazır";
    case "failed": return "Hata";
    default: return status;
  }
}

function startPolling(id) {
  const timer = setInterval(async () => {
    try {
      const res = await fetch(`/documents/${id}`);
      if (!res.ok) return;
      const body = await res.json();
      updateDocument(id, body.status, body.chunk_count);
      if (body.status === "completed" || body.status === "failed") {
        clearInterval(timer);
        pollTimers.delete(id);
        if (body.status === "completed") {
          showToast(`"${body.filename}" hazır, soru sorabilirsin`, "success");
        } else {
          showToast(`"${body.filename}" işlenemedi: ${body.error_message || "bilinmeyen hata"}`, "error");
        }
      }
    } catch {}
  }, 2500);
  pollTimers.set(id, timer);
}

function appendMessage(role, content) {
  const message = document.createElement("div");
  message.className = `message ${role}`;
  const avatar =
    role === "bot"
      ? `<div class="avatar bot-avatar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/></svg></div>`
      : `<div class="avatar user-avatar">S</div>`;
  message.innerHTML = `${avatar}<div class="bubble"></div>`;
  message.querySelector(".bubble").append(content);
  chatMessages.appendChild(message);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return message;
}

function appendTyping() {
  const typing = document.createElement("div");
  typing.className = "typing";
  typing.innerHTML = "<span></span><span></span><span></span>";
  return appendMessage("bot", typing);
}

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = chatInput.value.trim();
  if (question.length < 3) return;

  appendMessage("user", question);
  chatInput.value = "";
  sendBtn.disabled = true;
  const typingMessage = appendTyping();

  try {
    const res = await fetch("/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, top_k: 5 }),
    });
    typingMessage.remove();
    if (!res.ok) {
      const detail = (await res.json()).detail || "Sorgu başarısız";
      throw new Error(typeof detail === "string" ? detail : "Sorgu başarısız");
    }
    const body = await res.json();
    const bubbleContent = document.createDocumentFragment();
    bubbleContent.append(body.answer || "Bu soruya bağlamda cevap bulamadım.");

    if (body.sources && body.sources.length) {
      const sources = document.createElement("div");
      sources.className = "sources";
      sources.textContent = `${body.sources.length} kaynak parça · en yüksek skor ${body.sources[0].score.toFixed(3)}`;
      bubbleContent.append(sources);
    }
    if (body.cached) {
      const tag = document.createElement("span");
      tag.className = "cached-tag";
      tag.textContent = "cache'ten geldi";
      bubbleContent.append(tag);
    }
    appendMessage("bot", bubbleContent);
  } catch (err) {
    typingMessage.remove();
    appendMessage("bot", `Bir sorun oluştu: ${err.message}`);
    showToast(err.message, "error");
  } finally {
    sendBtn.disabled = false;
    chatInput.focus();
  }
});
