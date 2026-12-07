// Version web statique des exercices : Python (numpy, matplotlib et le dossier exercices/)
// tourne dans le navigateur grâce à Pyodide. Les calculs sont faits par bridge.py.
"use strict";

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const $ = (selector) => document.querySelector(selector);

let pyodide;                 // interpréteur Python (Pyodide)
let bridge;                  // module Python bridge.py
const loadedPackages = new Set(["numpy", "matplotlib"]);
let catalogue = [];          // [{domain, exercises: [{key, title, level, help, fields}]}]
const exercises = {};        // key -> exercice
const domainOf = {};         // key -> domaine
let current;                 // exercice affiché

// petit utilitaire pour créer des éléments HTML sans risque d'injection
function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value === false || value == null) continue;
    if (name === "class") node.className = value;
    else node.setAttribute(name, value === true ? "" : value);
  }
  for (const child of children) node.append(child);
  return node;
}

async function fetchText(url) {
  const response = await fetch(url, { cache: "no-cache" });   // toujours la dernière version publiée
  if (!response.ok) throw new Error(`${url} : erreur ${response.status}`);
  return response.text();
}

// ------------------------------------------------------------------ démarrage
async function boot() {
  const status = $("#status");
  try {
    status.textContent = "Chargement de Python…";
    pyodide = await loadPyodide({ indexURL: PYODIDE_URL });

    status.textContent = "Chargement de numpy et matplotlib…";
    await pyodide.loadPackage(["numpy", "matplotlib"]);

    status.textContent = "Chargement des exercices…";
    const files = JSON.parse(await fetchText("exercices/manifest.json"));
    pyodide.FS.mkdirTree("/home/pyodide/exercices");
    await Promise.all(files.map(async (file) => {
      pyodide.FS.writeFile(`/home/pyodide/exercices/${file}`, await fetchText(`exercices/${file}`));
    }));
    pyodide.FS.writeFile("/home/pyodide/bridge.py", await fetchText("bridge.py"));
    pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
    bridge = pyodide.pyimport("bridge");

    catalogue = JSON.parse(bridge.catalogue());
    for (const { domain, exercises: list } of catalogue) {
      for (const exercise of list) {
        exercises[exercise.key] = exercise;
        domainOf[exercise.key] = domain;
      }
    }
    $("#loading").hidden = true;
    $("#app").hidden = false;
    showFromUrl();
  } catch (error) {
    console.error(error);
    $(".spinner").hidden = true;
    status.className = "error";
    status.textContent = "Impossible de charger les exercices : " + error.message;
  }
  showVersion();
}

async function showVersion() {
  try {
    const { commit, date } = JSON.parse(await fetchText("version.json"));
    $("#version").textContent = `Version ${commit} du ${date}`;
  } catch { /* pas de version.json : rien à afficher */ }
}

// ------------------------------------------------------------------ affichage
function renderMenu() {
  const menu = $("#menu");
  menu.replaceChildren();
  for (const { domain, exercises: list } of catalogue) {
    const items = list.map((exercise) => {
      const link = el("a", { href: `?ex=${exercise.key}`, class: exercise.key === current.key ? "active" : null },
        el("span", {}, exercise.title), el("span", { class: "level" }, exercise.level));
      link.addEventListener("click", (event) => {   // pas de rechargement : Python reste chargé
        event.preventDefault();
        history.pushState(null, "", link.href);
        showFromUrl();
      });
      return el("li", {}, link);
    });
    menu.append(el("details", { open: domain === domainOf[current.key] }, el("summary", {}, domain), el("ul", {}, ...items)));
  }
}

function renderForm(values) {
  $("#title").textContent = current.title;
  $("#help").textContent = current.help;
  document.title = `Maths – ${current.title}`;
  const fields = $("#fields");
  fields.replaceChildren();
  for (const field of current.fields) {
    const label = el("label", { for: field.name }, field.label + " ");
    if (!field.required) label.append(el("span", { class: "optional" }, "(facultatif)"));
    let input;
    if (field.options) {
      input = el("select", { id: field.name, name: field.name },
        ...field.options.map((option) => el("option", { selected: values[field.name] === option }, option)));
    } else {
      input = el("input", { type: "text", id: field.name, name: field.name,
                            placeholder: field.placeholder ? `ex. ${field.placeholder}` : null });
      input.value = values[field.name] || "";
    }
    fields.append(el("div", { class: "field", "data-name": field.name }, label, input));
  }
}

function showFromUrl() {
  const params = new URLSearchParams(location.search);
  current = exercises[params.get("ex")] || catalogue[0].exercises[0];
  const values = Object.fromEntries(current.fields.map((f) => [f.name, params.get(f.name) || ""]));
  renderMenu();
  renderForm(values);
  $("#results").replaceChildren(el("p", { class: "empty" },
    "Remplis les champs puis clique sur « Calculer », ou essaie « Exemple »."));
  if (params.has("calc")) calculate(false);
}

function showResults(answer) {
  const results = $("#results");
  results.replaceChildren();
  for (const field of document.querySelectorAll(".field")) {
    field.classList.remove("invalid");
    field.querySelector(".field-error")?.remove();
  }
  if (answer.field_errors) {
    for (const [name, message] of Object.entries(answer.field_errors)) {
      const field = document.querySelector(`.field[data-name="${name}"]`);
      field.classList.add("invalid");
      field.append(el("div", { class: "field-error" }, message));
    }
    results.append(el("p", { class: "empty" }, "Corrige les champs signalés."));
    return;
  }
  if (answer.error) {
    results.append(el("p", { class: "error" }, answer.error));
    return;
  }
  const list = el("ul", { class: "results" });
  for (const item of answer.results) {
    if (item.table) {
      const table = el("table", {}, ...item.table.map((row) => el("tr", {}, ...row.map((cell) => el("td", {}, cell)))));
      list.append(el("li", { class: "table-item" }, table));
    } else {
      list.append(el("li", {}, item.text));
    }
  }
  results.append(list);
  if (answer.image) {
    results.append(el("img", { class: "graph", src: `data:image/png;base64,${answer.image}`, alt: "Graphe de l'exercice" }));
  }
}

// ------------------------------------------------------------------ calcul
function calculate(updateUrl = true) {
  const raw = {};
  for (const field of current.fields) raw[field.name] = document.getElementById(field.name).value;
  if (updateUrl) {   // l'adresse contient les saisies : on peut la partager ou la mettre en favori
    history.replaceState(null, "", "?" + new URLSearchParams({ ex: current.key, ...raw, calc: 1 }));
  }
  const button = $("#calc");
  button.disabled = true;
  const exercise = current;
  (async () => {
    try {
      // paquets propres à cet exercice (ex. sympy) : téléchargés une seule fois, à la première utilisation
      const missing = (exercise.packages || []).filter((name) => !loadedPackages.has(name));
      if (missing.length) {
        button.textContent = `Chargement de ${missing.join(", ")}…`;
        await pyodide.loadPackage(missing);
        missing.forEach((name) => loadedPackages.add(name));
      }
      button.textContent = "Calcul…";
      await new Promise((resolve) => setTimeout(resolve, 20));   // laisse le navigateur afficher « Calcul… »
      showResults(JSON.parse(bridge.run(exercise.key, JSON.stringify(raw))));
    } catch (error) {
      console.error(error);
      showResults({ error: "Erreur inattendue pendant le calcul : " + error.message.split("\n").slice(-2).join(" ") });
    } finally {
      button.disabled = false;
      button.textContent = "Calculer";
    }
  })();
}

$("#form").addEventListener("submit", (event) => {
  event.preventDefault();
  calculate();
});
$("#example").addEventListener("click", () => {
  for (const field of current.fields) {
    document.getElementById(field.name).value = field.options ? field.options[0] : field.placeholder;
  }
  calculate();
});
window.addEventListener("popstate", showFromUrl);

boot();
