const form = document.querySelector("#search");
const input = document.querySelector("#question");
const status = document.querySelector("#status");
const results = document.querySelector("#results");
const template = document.querySelector("#result");
let pending;

async function showIndex() {
  const info = document.querySelector("#index");
  try {
    const response = await fetch("/api/index");
    if (!response.ok) throw new Error();
    const { chunks, dimension } = await response.json();
    info.textContent = `${chunks} ta parcha · ${dimension} o‘lcham`;
  } catch {
    info.textContent = "Indeks ma’lumoti yuklanmadi";
  }
}

// Parcha va sarlavhani oddiy matn sifatida chiqaramiz.
function render(hit) {
  const item = template.content.firstElementChild.cloneNode(true);
  item.querySelector(".id").textContent = hit.chunk_id;
  item.querySelector(".score").textContent = `Kosinus ${hit.score.toFixed(4)}`;
  item.querySelector("h3").textContent = hit.heading.split(" › ").at(-1);
  const passage = item.querySelector(".passage");
  // Sarlavha matn boshida takrorlansa, uni kartada bir marta ko‘rsatamiz.
  const [heading, ...paragraphs] = hit.text.split("\n\n");
  const body = heading.endsWith(item.querySelector("h3").textContent) && paragraphs.length
    ? paragraphs.join("\n\n") : hit.text;
  passage.textContent = body;
  const expand = item.querySelector(".expand");
  expand.hidden = body.length <= 700;
  if (!expand.hidden) {
    const preview = body.slice(0, body.lastIndexOf(" ", 700)) + "…";
    passage.textContent = preview;
    expand.addEventListener("click", () => {
      const open = expand.getAttribute("aria-expanded") === "false";
      expand.setAttribute("aria-expanded", String(open));
      expand.textContent = open ? "Qisqartirish" : "To‘liq matn";
      passage.textContent = open ? body : preview;
    });
  }
  const source = item.querySelector(".source");
  const url = URL.canParse(hit.source_url) ? new URL(hit.source_url) : null;
  if (url && (url.protocol === "https:" || url.protocol === "http:")) {
    source.href = url.href;
    source.textContent = `Manba · ${url.hostname} ↗`;
    source.setAttribute("aria-label", `Manbani ochish · ${url.hostname} · ${hit.chunk_id}`);
  } else {
    source.hidden = true;
  }
  return item;
}

async function search(event) {
  event.preventDefault();
  const question = input.value.trim();
  pending?.abort();
  results.replaceChildren();
  if (!question) {
    status.textContent = "Savol yozing.";
    input.focus();
    return;
  }

  const request = new AbortController();
  pending = request;
  status.textContent = "Parchalar solishtirilmoqda…";
  try {
    const response = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      signal: request.signal,
    });
    if (!response.ok) throw new Error();
    const hits = await response.json();
    if (request.signal.aborted) return;
    results.replaceChildren(...hits.map(render));
    status.textContent = `Eng yaqin ${hits.length} ta parcha`;
  } catch {
    if (!request.signal.aborted) {
      status.textContent = "Qidiruvda xatolik yuz berdi. Qayta urinib ko‘ring.";
    }
  }
}

form.addEventListener("submit", search);
input.addEventListener("input", () => {
  pending?.abort();
  results.replaceChildren();
  status.textContent = "Savol yozing yoki namunani tanlang";
});
for (const button of document.querySelectorAll("[data-question]")) {
  button.addEventListener("click", () => {
    input.value = button.dataset.question;
    form.requestSubmit();
  });
}
showIndex();
