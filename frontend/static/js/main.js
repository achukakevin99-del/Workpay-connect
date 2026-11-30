// Confirmation before destructive actions
document.querySelectorAll("form[data-confirm]").forEach(form =>
  form.addEventListener("submit", e => { if (!confirm(form.dataset.confirm)) e.preventDefault(); }));

// Show/hide passwords
document.getElementById("show-passwords")?.addEventListener("change", e =>
  ["password", "confirm"].forEach(id => document.getElementById(id).type = e.target.checked ? "text" : "password"));

// Invoice rows and live total (the server recalculates before saving)
const items = document.getElementById("items");
if (items) {
  const total = () => {
    let sum = 0;
    items.querySelectorAll(".item-row").forEach(r =>
      sum += (parseFloat(r.querySelector(".qty").value) || 0) * (parseFloat(r.querySelector(".price").value) || 0));
    document.getElementById("total").textContent =
      "KES " + sum.toLocaleString("en-KE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  };
  document.getElementById("add-item").addEventListener("click", () => {
    if (items.children.length >= 50) return;
    const row = items.firstElementChild.cloneNode(true);
    row.querySelectorAll("input").forEach(i => i.value = i.classList.contains("qty") ? 1 : "");
    items.appendChild(row);
  });
  items.addEventListener("click", e => {
    if (e.target.closest(".remove-item") && items.children.length > 1) { e.target.closest(".item-row").remove(); total(); }
  });
  items.addEventListener("input", total);
}

// Chat assistant. Text is inserted with textContent, never as HTML.
const chat = document.getElementById("chat");
if (chat) {
  const token = document.querySelector('meta[name="csrf-token"]').content;
  const language = document.getElementById("language");
  const input = document.getElementById("message");
  const post = (url, data) => fetch(url, { method: "POST", headers: { "X-CSRF-Token": token }, body: new URLSearchParams(data) });
  const bubble = (who, text) => {
    const div = document.createElement("div");
    div.className = "bubble " + who;
    div.textContent = text;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
    return div;
  };
  const send = async text => {
    bubble("user", text);
    try {
      const response = await post("/assistant/ask", { message: text, language: language.value });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error);
      const div = bubble("bot", [data.text, ...data.checklist.map(x => "• " + x)].join("\n"));
      if (data.source) {
        const link = document.createElement("a");
        link.href = data.source.url; link.textContent = data.source.title; link.target = "_blank"; link.rel = "noopener";
        div.append("\n", link);
      }
      div.append("\n" + data.note);
      chat.scrollTop = chat.scrollHeight;
    } catch (err) {
      bubble("bot", "Could not get an answer. Refresh the page and try again.");
    }
  };
  document.getElementById("chat-form").addEventListener("submit", e => {
    e.preventDefault();
    const text = input.value.trim();
    if (text) { input.value = ""; send(text); }
  });
  document.querySelectorAll(".suggestion").forEach(b => b.addEventListener("click", () => send(b.textContent)));
  document.getElementById("clear").addEventListener("click", async () => {
    const response = await post("/assistant/clear", {});
    if (response.ok) chat.replaceChildren();
  });
  language.addEventListener("change", () => {
    const lang = language.value;
    document.querySelectorAll("[data-en]").forEach(el => el.textContent = el.dataset[lang]);
    document.querySelectorAll(".suggestions").forEach(el => el.classList.toggle("d-none", el.dataset.lang !== lang));
    input.placeholder = input.getAttribute("data-placeholder-" + lang);
    document.documentElement.lang = lang;
  });
  chat.scrollTop = chat.scrollHeight;
}
