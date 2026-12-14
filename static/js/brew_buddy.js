/* Brew Buddy chat UI connected to POST /api/chat */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const submitBtn = document.getElementById("chat-submit");
  const messagesEl = document.getElementById("chat-messages");
  const errorEl = document.getElementById("chat-error");
  const chipsContainer = document.getElementById("suggested-chips");
  const focusBtn = document.getElementById("focus-chat-btn");

  if (!form || !input || !submitBtn || !messagesEl) {
    return;
  }

  function appendMessage(role, text, metaText = "") {
    const wrapper = document.createElement("div");
    wrapper.className = `msg msg--${role}`;

    const bubble = document.createElement("div");
    bubble.className = "msg__bubble";
    bubble.textContent = text;
    wrapper.appendChild(bubble);

    if (metaText) {
      const meta = document.createElement("div");
      meta.className = "msg__meta";
      meta.textContent = metaText;
      wrapper.appendChild(meta);
    }

    messagesEl.appendChild(wrapper);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return wrapper;
  }

  function setError(message) {
    if (!errorEl) return;
    if (!message) {
      errorEl.hidden = true;
      errorEl.textContent = "";
      return;
    }
    errorEl.hidden = false;
    errorEl.textContent = message;
  }

  async function sendMessage(text) {
    const trimmed = text.trim();
    if (!trimmed) return;

    setError("");
    appendMessage("user", trimmed);
    input.value = "";
    input.disabled = true;
    submitBtn.disabled = true;

    const loadingNode = appendMessage("bot", "Brew Buddy is checking the knowledge base...");

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: trimmed }),
      });

      const data = await res.json();
      loadingNode.remove();

      if (!res.ok) {
        setError(data.error || "Something went wrong. Please try again.");
        return;
      }

      const kbIds = Array.isArray(data.retrieved_kb_ids) && data.retrieved_kb_ids.length
        ? data.retrieved_kb_ids.join(", ")
        : "none";
      const meta = `KB: ${kbIds} · ${data.input_tokens} in / ${data.output_tokens} out · ${data.latency_s}s`;
      appendMessage("bot", data.answer, meta);
    } catch (err) {
      loadingNode.remove();
      setError("Network error while reaching Brew Buddy. Please verify the server is running.");
    } finally {
      input.disabled = false;
      submitBtn.disabled = false;
      input.focus();
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(input.value);
  });

  if (chipsContainer) {
    chipsContainer.addEventListener("click", (e) => {
      const btn = e.target.closest(".chip-btn");
      if (!btn || submitBtn.disabled) return;
      const question = btn.dataset.question || btn.textContent;
      sendMessage(question);
    });
  }

  if (focusBtn) {
    focusBtn.addEventListener("click", () => {
      input.scrollIntoView({ behavior: "smooth", block: "center" });
      input.focus();
    });
  }

  // Prefill & focus if routed via ?q=... from Home or Product page
  const urlParams = new URLSearchParams(window.location.search);
  const prefilled = (urlParams.get("q") || "").trim();
  if (prefilled) {
    input.value = prefilled;
    input.focus();
  }
});
