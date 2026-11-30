// Small enhancements; every page still works without them.

// Example question buttons fill the question box, so you can edit before asking.
document.querySelectorAll("[data-question]").forEach((button) => {
  button.addEventListener("click", () => {
    const box = document.getElementById("question");
    box.value = button.dataset.question;
    box.focus();
  });
});

// While an answer is on its way, lock the button so nobody asks twice.
document.querySelectorAll("form[data-busy-label]").forEach((form) => {
  form.addEventListener("submit", () => {
    const button = form.querySelector("button[type=submit]");
    if (!button) return;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    button.textContent = form.dataset.busyLabel;
  });
});

// Copy the answer with its sources, for pasting into session notes.
document.querySelectorAll("[data-copy]").forEach((button) => {
  if (!navigator.clipboard) return;
  button.hidden = false;
  const status = button.parentElement.querySelector(".copy-status");
  button.addEventListener("click", async () => {
    const source = document.getElementById(button.dataset.copy);
    try {
      await navigator.clipboard.writeText(source.value);
      status.textContent = "Copied";
    } catch {
      status.textContent = "Couldn't copy. Select the text instead.";
    }
  });
});

// Find words in a transcript: show only matching exchanges and highlight the words.
const find = document.getElementById("find");
if (find) {
  const exchanges = [...document.querySelectorAll(".exchange")];
  const count = document.getElementById("find-count");
  exchanges.forEach((item) => {
    const pre = item.querySelector("pre");
    item.dataset.text = pre.textContent;
  });
  const escape = (text) =>
    text.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  find.addEventListener("input", () => {
    const term = find.value.trim().toLowerCase();
    let shown = 0;
    exchanges.forEach((item) => {
      const pre = item.querySelector("pre");
      const text = item.dataset.text;
      const match = !term || text.toLowerCase().includes(term);
      item.hidden = !match;
      if (match) shown += 1;
      if (!term || !match) {
        pre.textContent = text;
        return;
      }
      pre.innerHTML = escape(text).replace(
        new RegExp(escape(term).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"),
        (m) => `<mark>${m}</mark>`
      );
    });
    count.textContent = term ? `${shown} of ${exchanges.length} exchanges match` : "";
  });
}
