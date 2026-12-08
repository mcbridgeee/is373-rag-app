// The chat works without this file (plain forms and links). This adds sending
// without a reload, a typing indicator, the source panel and the client card.
(() => {
  const app = document.getElementById("app");
  const thread = document.getElementById("thread");
  const composer = document.getElementById("composer");
  const box = document.getElementById("message");
  const upload = document.getElementById("upload");
  const fileInput = document.getElementById("transcript");
  const sourcePanel = document.getElementById("source");
  const card = document.getElementById("client-card");
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const finding = composer.dataset.mode === "find"; // no client open yet
  const clientId = composer.querySelector('input[name="client_id"]').value;
  const sessionCount = thread.dataset.sessions || "the";
  let busy = false;

  document.documentElement.classList.add("js");

  const chatIdInputs = () => document.querySelectorAll('input[name="chat_id"]');
  const currentChat = () => chatIdInputs()[0].value;

  const scrollDown = () => {
    const latest = thread.lastElementChild;
    if (latest) latest.scrollIntoView({ block: "end", behavior: "smooth" });
  };

  // ---- the message box ---------------------------------------------------
  const sendButton = composer.querySelector(".c-send");
  // Send is only clickable when there is something to send and nothing on its way.
  const refreshSend = () => {
    sendButton.disabled = busy || box.value.trim().length < (finding ? 1 : 2);
  };
  const resize = () => {
    box.style.height = "auto";
    box.style.height = Math.min(box.scrollHeight, 160) + "px";
    refreshSend();
  };
  box.addEventListener("input", resize);
  if (finding) box.addEventListener("input", () => narrow(box.value));
  // Enter sends; Shift+Enter adds a line. While an input method is still
  // composing a word (isComposing, or key code 229 in older Safari), Enter
  // confirms the word instead of sending.
  box.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing || event.keyCode === 229) return;
    event.preventDefault();
    if (!sendButton.disabled) composer.requestSubmit();
  });
  // Start typing right away on a computer; on a phone, opening the keyboard
  // unasked would cover the chat.
  if (window.matchMedia("(pointer: fine)").matches) box.focus({ preventScroll: true });

  // ---- finding a client ------------------------------------------------------
  // Typing a name (in the message box before a client is open, or in the
  // search above the client list) narrows both lists as you type.
  const findInput = document.getElementById("find");
  const narrow = (text) => {
    const wanted = text.trim().toLowerCase().replace(/\s+/g, " ");
    const shown = [];
    document.querySelectorAll(".c-client, .c-pick-row").forEach((row) => {
      const match = !wanted || row.dataset.name.includes(wanted);
      (row.closest("li") || row).hidden = !match;
      if (match && row.classList.contains("c-pick-row")) shown.push(row);
    });
    return shown;
  };
  findInput?.addEventListener("input", () => narrow(findInput.value));
  findInput?.closest("form").addEventListener("submit", (event) => {
    const rows = [...document.querySelectorAll(".c-client")].filter((r) => !r.hidden);
    if (rows.length === 1) {
      event.preventDefault();
      location.href = rows[0].href;
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey) && findInput) {
      event.preventDefault();
      if (!findInput.offsetParent) location.hash = "rail"; // phone: open the menu first
      findInput.focus();
      findInput.select();
    }
  });

  const bubble = (className, text) => {
    const div = document.createElement("div");
    div.className = `c-msg ${className}`;
    const p = document.createElement("p");
    p.textContent = text;
    div.append(p);
    thread.append(div);
    return div;
  };

  const typing = (steps) => {
    const div = bubble("c-them c-typing", steps[0]);
    div.setAttribute("role", "status");
    const label = div.querySelector("p");
    const dots = document.createElement("span");
    dots.className = "c-dots";
    dots.setAttribute("aria-hidden", "true");
    dots.innerHTML = "<i></i><i></i><i></i>";
    div.prepend(dots);
    const timers = steps.slice(1).map((step, i) =>
      setTimeout(() => (label.textContent = step), 1400 * (i + 1) + 600 * i)
    );
    return () => {
      timers.forEach(clearTimeout);
      div.remove();
    };
  };

  const clearEmpty = () => {
    document.getElementById("empty")?.remove();
    document.getElementById("suggestions")?.remove();
  };

  const addToRail = (result) => {
    const list = document.querySelector(".c-chats");
    if (!list || list.querySelector(`a[href="${result.url}"]`)) return;
    list.querySelector(".c-quiet")?.remove();
    list.querySelectorAll("a[aria-current]").forEach((a) => a.removeAttribute("aria-current"));
    const link = document.createElement("a");
    link.href = result.url;
    link.textContent = result.title;
    link.setAttribute("aria-current", "page");
    list.querySelector(".c-label").after(link);
  };

  const show = (result, placeholder) => {
    placeholder?.remove();
    const holder = document.createElement("template");
    holder.innerHTML = result.html; // rendered and escaped by the server
    const added = [...holder.content.children];
    added.forEach((node) => node.classList.add("c-fresh"));
    thread.append(...added);
    chatIdInputs().forEach((input) => (input.value = result.chat_id));
    if (location.pathname !== result.url) history.replaceState(null, "", result.url);
    document.title = `${result.title} · ${document.title.split(" · ").slice(-2).join(" · ")}`;
    const heading = document.querySelector(".c-title");
    if (heading) heading.textContent = result.title;
    addToRail(result);
    scrollDown();
  };

  const failed = (response, placeholder) => {
    if (response && response.status === 401) {
      location.href = "/login";
      return;
    }
    placeholder?.remove();
    bubble("c-them c-error", "That didn't go through. Check your connection and send it again.");
    scrollDown();
  };

  const send = async (text) => {
    text = text.trim();
    if (busy || text.length < 2) return;
    busy = true;
    clearEmpty();
    const mine = bubble("c-me", text);
    box.value = "";
    resize();
    composer.setAttribute("aria-busy", "true");
    scrollDown();
    const stop = typing([
      `Searching ${sessionCount} sessions`,
      "Reading the closest passages",
      "Writing the answer and checking its citations",
    ]);
    let response;
    try {
      response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
        body: JSON.stringify(
          currentChat()
            ? { message: text, chat_id: Number(currentChat()) }
            : { message: text, client_id: clientId }
        ),
      });
      stop();
      if (!response.ok) throw new Error(String(response.status));
      show(await response.json(), mine);
    } catch {
      stop();
      failed(response, null);
      box.value = text;
    } finally {
      busy = false;
      composer.removeAttribute("aria-busy");
      resize();
      box.focus({ preventScroll: true });
    }
  };

  composer.addEventListener("submit", (event) => {
    if (finding) {
      // One match: open that client. Otherwise let the server say what it found.
      const rows = narrow(box.value);
      if (rows.length === 1) {
        event.preventDefault();
        location.href = rows[0].href;
      }
      return;
    }
    event.preventDefault();
    send(box.value);
  });
  document.getElementById("suggestions")?.addEventListener("submit", (event) => {
    event.preventDefault();
    send(event.submitter?.value || "");
  });

  // ---- dropping in a transcript --------------------------------------------
  fileInput?.addEventListener("change", async () => {
    const file = fileInput.files[0];
    if (!file || busy) return;
    busy = true;
    refreshSend();
    clearEmpty();
    const mine = bubble("c-me", `📄 ${file.name}`);
    const stop = typing(["Reading the transcript", "Adding its passages to the search"]);
    const form = new FormData();
    form.append("transcript", file);
    form.append("chat_id", currentChat());
    form.append("client_id", clientId);
    let response;
    try {
      response = await fetch("/api/chat/upload", {
        method: "POST",
        headers: { "X-CSRF-Token": csrf },
        body: form,
      });
      stop();
      if (!response.ok) throw new Error(String(response.status));
      show(await response.json(), mine);
    } catch {
      stop();
      failed(response, null);
    } finally {
      busy = false;
      fileInput.value = "";
      refreshSend();
    }
  });
  upload?.addEventListener("submit", (event) => event.preventDefault());
  const attach = composer.querySelector(".c-attach");
  attach?.setAttribute("tabindex", "0");
  attach?.setAttribute("role", "button");
  attach?.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      fileInput.click();
    }
  });
  resize();

  // ---- the source panel and client card -------------------------------------
  const readableDate = (iso) => {
    const day = new Date(`${iso}T12:00:00`);
    return isNaN(day) ? iso : day.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
  };
  const readableTime = (stamp) => {
    const [h, m, s] = String(stamp).split(":").map(Number);
    if ([h, m, s].some(isNaN)) return stamp;
    return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
  };

  let opener = null;
  const closePanels = () => {
    sourcePanel.hidden = true;
    card?.classList.remove("is-open");
    app.classList.remove("has-panel");
    document.querySelectorAll(".c-cite.is-active").forEach((c) => c.classList.remove("is-active"));
    if (location.hash === "#client-card") history.replaceState(null, "", location.pathname);
    opener?.focus();
    opener = null;
  };

  const openSource = async (link) => {
    const id = link.dataset.passage;
    let data;
    try {
      const response = await fetch(`/api/passages/${encodeURIComponent(id)}`);
      if (!response.ok) throw new Error();
      data = await response.json();
    } catch {
      location.href = link.href; // fall back to the transcript page
      return;
    }
    card?.classList.remove("is-open");
    document.querySelectorAll(".c-cite.is-active").forEach((c) => c.classList.remove("is-active"));
    document.querySelectorAll(`.c-cite[data-passage="${id}"]`).forEach((c) => c.classList.add("is-active"));
    sourcePanel.querySelector(".c-panel-title").textContent = `Session ${data.session.session_number}`;
    const focus = data.passages.find((p) => p.id === data.focus);
    sourcePanel.querySelector(".c-panel-date").textContent =
      `${readableDate(data.session.session_date)} · ${readableTime(focus ? focus.start : "")} into the session`;
    const list = sourcePanel.querySelector(".c-passages");
    list.replaceChildren(
      ...data.passages.map((passage) => {
        const li = document.createElement("li");
        if (passage.id === data.focus) li.className = "is-focus";
        const code = document.createElement("code");
        const mark = "nearest" in link.dataset ? "nearest match" : "cited";
        code.textContent = passage.id === data.focus ? `${passage.id} · ${mark}` : passage.id;
        const text = document.createElement("p");
        text.textContent = passage.text;
        li.append(code, text);
        return li;
      })
    );
    sourcePanel.querySelector(".c-panel-full").href = data.url;
    sourcePanel.hidden = false;
    app.classList.add("has-panel");
    opener = link;
    sourcePanel.querySelector("[data-close]").focus({ preventScroll: true });
    sourcePanel.scrollTop = 0;
  };

  document.addEventListener("click", (event) => {
    const passage = event.target.closest("[data-passage]");
    if (passage) {
      event.preventDefault();
      openSource(passage);
      return;
    }
    const cardLink = event.target.closest('[data-open="client-card"]');
    if (cardLink) {
      event.preventDefault();
      if (location.hash === "#rail") history.replaceState(null, "", location.pathname);
      sourcePanel.hidden = true;
      card.classList.add("is-open");
      app.classList.add("has-panel");
      opener = cardLink;
      card.querySelector("[data-close]").focus({ preventScroll: true });
      return;
    }
    if (event.target.closest("[data-close]") || event.target.classList.contains("c-backdrop")) {
      event.preventDefault();
      closePanels();
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && app.classList.contains("has-panel")) closePanels();
  });

  // Deleting a chat can't be undone, so ask first.
  document.querySelectorAll("form[data-confirm]").forEach((form) =>
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    })
  );

  // Open on the latest message, not the top of a long chat.
  if (thread.querySelector(".c-msg")) thread.lastElementChild.scrollIntoView({ block: "end" });
})();
