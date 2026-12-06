//------------------------------------------------IP
// Plusieurs services, essayés dans l'ordre : si l'un est bloqué (bloqueur de pub, réseau filtré) ou en panne,
// on passe au suivant. icanhazip est géré par Cloudflare : autre société qu'ipify.
const IP_SERVICES = [
  { url: "https://api.ipify.org?format=json", parse: async (r) => (await r.json()).ip },
  { url: "https://ipv4.icanhazip.com", parse: async (r) => (await r.text()).trim() },
  { url: "https://icanhazip.com", parse: async (r) => (await r.text()).trim() },   // IPv6 si pas d'IPv4
];
const IP_TIMEOUT_MS = 4000;

async function showIpAddress() {
  const target = document.getElementById("ip-address");
  for (const { url, parse } of IP_SERVICES) {
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(IP_TIMEOUT_MS), cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const ip = await parse(response);
      if (!/^[0-9a-f.:]+$/i.test(ip)) throw new Error(`unexpected answer: ${ip.slice(0, 40)}`);
      target.textContent = ip;
      target.classList.toggle("ipv6", ip.includes(":"));
      return;
    } catch (error) {
      console.warn(`IP service ${url} failed:`, error.message);
    }
  }
  target.textContent = "unavailable";
  target.title = "All IP services failed: ad blocker or filtered network?";
  target.classList.add("ip-unavailable");
}
showIpAddress();

//------------------------------------------------Network
// Mesures réelles vers Cloudflare (CORS + Timing-Allow-Origin autorisés), au lieu de navigator.connection
// qui n'est qu'une estimation plafonnée par Chrome et absente de Firefox / Safari.
const CF_DOWN = "https://speed.cloudflare.com/__down";
const setText = (id, text) => { document.getElementById(id).textContent = text; };
const median = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = sorted.length >> 1;
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
};

// Une requête vide ; renvoie le temps réseau pur (requête -> premier octet), sans DNS / TCP / TLS
async function pingOnce() {
  const url = `${CF_DOWN}?bytes=0&r=${Math.random().toString(36).slice(2)}`;
  const start = performance.now();
  await fetch(url, { cache: "no-store", signal: AbortSignal.timeout(5000) });
  const total = performance.now() - start;
  const entry = performance.getEntriesByName(url).pop();
  const network = entry && entry.responseStart > 0 ? entry.responseStart - entry.requestStart : 0;
  return network > 0 ? network : total;     // repli si le navigateur ne donne pas le détail
}

async function measureLatency() {
  try {
    await pingOnce();                         // échauffement : DNS, connexion, TLS
    const samples = [];
    for (let i = 0; i < 5; i++) samples.push(await pingOnce());
    const med = median(samples);
    const jitter = median(samples.map((x) => Math.abs(x - med)));
    setText("latency-status", `Latency: ${Math.round(med)} ms (±${Math.round(jitter)} ms)`);
  } catch (error) {
    console.warn("Latency measurement failed:", error.message);
    setText("latency-status", "Latency: unavailable");
  }
}

// IPv4 / IPv6 : ipv4.icanhazip.com n'a qu'une adresse IPv4, ipv6.icanhazip.com qu'une adresse IPv6
async function checkIpVersions() {
  const reachable = async (url) => {
    try {
      return (await fetch(url, { cache: "no-store", signal: AbortSignal.timeout(4000) })).ok;
    } catch {
      return false;
    }
  };
  const [v4, v6] = await Promise.all([reachable("https://ipv4.icanhazip.com"), reachable("https://ipv6.icanhazip.com")]);
  setText("ip-versions", "IP: " + (v4 && v6 ? "IPv4 + IPv6" : v4 ? "IPv4 only" : v6 ? "IPv6 only" : "unknown"));
}

// Test de débit à la demande : télécharge jusqu'à 10 Mo, 10 s maximum.
// Le chronomètre démarre au premier octet reçu, pour ne pas compter la latence.
const SPEED_BYTES = 10_000_000;
const SPEED_MAX_MS = 10_000;

async function speedTest() {
  const button = document.getElementById("speed-test");
  button.disabled = true;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), SPEED_MAX_MS);
  let received = 0, firstByte = 0;
  try {
    const response = await fetch(`${CF_DOWN}?bytes=${SPEED_BYTES}&r=${Math.random()}`,
                                 { cache: "no-store", signal: controller.signal });
    const reader = response.body.getReader();
    try {
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        if (!firstByte) firstByte = performance.now();
        received += value.length;
        setText("speed-result", `${Math.round(100 * received / SPEED_BYTES)} %`);
      }
    } catch (error) {
      if (error.name !== "AbortError") throw error;   // délai dépassé : on calcule sur ce qui est arrivé
    }
    const seconds = (performance.now() - firstByte) / 1000;
    if (!firstByte || received < 100_000 || seconds <= 0) throw new Error("not enough data received");
    const mbps = received * 8 / seconds / 1e6;
    setText("speed-result", `↓ ${mbps >= 100 ? Math.round(mbps) : mbps.toFixed(1)} Mbps`);
  } catch (error) {
    console.warn("Speed test failed:", error.message);
    setText("speed-result", "failed");
  } finally {
    clearTimeout(timer);
    button.disabled = false;
    button.textContent = "Retest";
  }
}
document.getElementById("speed-test").addEventListener("click", speedTest);

//------------------------------------------------Date
function clock() {
  const now = new Date();
  const date = now.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
  const time = now.toLocaleTimeString("en-GB", { hour12: false });
  document.getElementById("date-time").textContent = `${date} - ${time}`;
}

window.addEventListener("load", () => {
  measureLatency();
  checkIpVersions();
  clock();
  setInterval(clock, 1000);
});

//------------------------------------------------Vault (contenu chiffré, voir build/build.py)
const VAULT = "vault/";
const utf8 = new TextEncoder();
const fromB64 = (s) => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const toB64 = (buf) => {
  let s = "";
  for (const b of new Uint8Array(buf)) s += String.fromCharCode(b);   // sans « ... » : pas de limite de taille
  return btoa(s);
};
let vaultKey = null;

async function decryptFile(rel) {
  const response = await fetch(`${VAULT}${rel}.enc`, { cache: "no-cache" });
  if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
  const buf = await response.arrayBuffer();
  return crypto.subtle.decrypt(
    { name: "AES-GCM", iv: buf.slice(0, 12), additionalData: utf8.encode(rel) },
    vaultKey, buf.slice(12));
}

// Vérifie une clé en déchiffrant vault/check.enc (AES-GCM échoue si la clé est mauvaise)
async function tryKey(key) {
  vaultKey = key;
  try {
    await decryptFile("check");
    return true;
  } catch {
    vaultKey = null;
    return false;
  }
}

async function deriveKey(password) {
  const meta = await (await fetch(`${VAULT}meta.json`, { cache: "no-cache" })).json();
  const base = await crypto.subtle.importKey("raw", utf8.encode(password), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", hash: "SHA-256", salt: fromB64(meta.salt), iterations: meta.iterations },
    base, { name: "AES-GCM", length: 256 }, true, ["decrypt"]);
}

function unlock() {
  document.body.classList.add("authenticated");
}

async function checkSecret() {
  const input = document.getElementById("secret-input");
  const button = document.querySelector("#login-screen button");
  button.disabled = true;
  button.textContent = "…";
  try {
    const key = await deriveKey(input.value);
    if (await tryKey(key)) {
      sessionStorage.setItem("vaultKey", toB64(await crypto.subtle.exportKey("raw", key)));
      unlock();
    } else {
      alert("Incorrect secret code!");
      input.select();
    }
  } catch (error) {
    console.error(error);
    alert("Unable to check the code: " + error.message);
  } finally {
    button.disabled = false;
    button.textContent = "Submit";
  }
}

// Clé déjà dérivée dans cet onglet ? (invalide automatiquement si le site a été rechiffré)
(async () => {
  const stored = sessionStorage.getItem("vaultKey");
  if (!stored) return;
  const key = await crypto.subtle.importKey("raw", fromB64(stored), "AES-GCM", true, ["decrypt"]);
  if (await tryKey(key)) unlock();
  else sessionStorage.removeItem("vaultKey");
})();

//------------------------------------------------Hash tool
async function hash(input, algorithm) {
  const data = new TextEncoder().encode(input);
  const hashBuffer = await crypto.subtle.digest(algorithm, data);
  return Array.from(new Uint8Array(hashBuffer)).map(b => b.toString(16).padStart(2, "0")).join("");
}

async function hashSecret() {
  const input = document.getElementById("input-secret").value;
  const algorithm = document.getElementById("sha-algorithm").value;
  if (!input) {
    alert("Please enter a secret!");
    return;
  }
  document.getElementById("hash-output").textContent = await hash(input, algorithm);
}

//------------------------------------------------Encrypt / Decrypt tool
// Format (base64) : sel (16 octets) || IV (12 octets) || texte chiffré + tag GCM
// Clé : PBKDF2-SHA256, 600 000 itérations -> AES-256-GCM. Tout se passe dans le navigateur.
const CRYPT_ITERATIONS = 600000;

async function passphraseKey(passphrase, salt, usage) {
  const base = await crypto.subtle.importKey("raw", utf8.encode(passphrase), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", hash: "SHA-256", salt, iterations: CRYPT_ITERATIONS },
    base, { name: "AES-GCM", length: 256 }, false, [usage]);
}

async function cryptTool(mode) {
  const input = document.getElementById("crypt-input").value.trim();
  const passphrase = document.getElementById("crypt-key").value;
  const output = document.getElementById("crypt-output");
  if (!input || !passphrase) {
    alert("Please enter a text and a passphrase!");
    return;
  }
  output.textContent = "…";
  try {
    if (mode === "encrypt") {
      const salt = crypto.getRandomValues(new Uint8Array(16));
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const key = await passphraseKey(passphrase, salt, "encrypt");
      const ciphertext = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, utf8.encode(input)));
      output.textContent = toB64(new Uint8Array([...salt, ...iv, ...ciphertext]));
    } else {
      const data = fromB64(input.replace(/\s/g, ""));
      if (data.length < 16 + 12 + 16) throw new Error("not an encrypted text");
      const key = await passphraseKey(passphrase, data.slice(0, 16), "decrypt");
      const plain = await crypto.subtle.decrypt({ name: "AES-GCM", iv: data.slice(16, 28) }, key, data.slice(28));
      output.textContent = new TextDecoder().decode(plain);
    }
  } catch (error) {
    output.textContent = mode === "decrypt"
      ? "Unable to decrypt: wrong passphrase or corrupted text."
      : "Error: " + error.message;
  }
}

//------------------------------------------------Copy on click (tool outputs + code snippets)
document.addEventListener("click", (event) => {
  const code = event.target.closest("#content-area code, #hash-output, #crypt-output");
  if (!code || !navigator.clipboard) return;
  navigator.clipboard.writeText(code.innerText.trim()).then(() => {
    code.classList.add("copied");
    setTimeout(() => code.classList.remove("copied"), 800);
  });
});

//------------------------------------------------Content panel (modal)
const overlay = document.getElementById("content-overlay");
const contentArea = document.getElementById("content-area");
const contentTitle = document.getElementById("content-title");

async function openContent(filename, title) {
  contentTitle.textContent = title;
  contentArea.innerHTML = "";
  overlay.hidden = false;
  document.body.style.overflow = "hidden";
  try {
    const html = new TextDecoder().decode(await decryptFile(filename));
    const doc = new DOMParser().parseFromString(html, "text/html");
    // Fragments have their own title as first <h2>: drop it if it duplicates the panel title
    const first = doc.body.querySelector("h2");
    if (first && first.textContent.trim().toLowerCase().replace(/\s/g, "") === title.toLowerCase().replace(/\s/g, "")) {
      first.remove();
    }
    contentArea.innerHTML = doc.body.innerHTML;
  } catch (error) {
    console.error("Error loading file:", error);
    contentArea.innerHTML = `<p style="color:#f87171;">Error: ${error.message}</p>`;
  }
}

function closeContent() {
  overlay.hidden = true;
  document.body.style.overflow = "";
}

document.querySelectorAll(".tile[data-src]").forEach(tile => {
  tile.addEventListener("click", () => openContent(tile.dataset.src, tile.dataset.title));
});
document.getElementById("content-close").addEventListener("click", closeContent);
overlay.addEventListener("click", (event) => { if (event.target === overlay) closeContent(); });
document.addEventListener("keydown", (event) => { if (event.key === "Escape" && !overlay.hidden) closeContent(); });

// Liens relatifs dans une fiche (scripts/…, python/…) : fichiers chiffrés -> déchiffrer puis télécharger
contentArea.addEventListener("click", async (event) => {
  const link = event.target.closest("a[href]");
  const href = link && link.getAttribute("href");
  if (!href || /^([a-z][a-z0-9+.-]*:|#|\/)/i.test(href)) return;
  event.preventDefault();
  const rel = href.replace(/^\.\//, "");
  try {
    const blob = new Blob([await decryptFile(rel)], { type: "application/octet-stream" });
    const url = URL.createObjectURL(blob);
    const a = Object.assign(document.createElement("a"), { href: url, download: rel.split("/").pop() });
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (error) {
    alert(`Unable to load ${rel}: ${error.message}`);
  }
});
