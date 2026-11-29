//------------------------------------------------IP
fetch('https://api.ipify.org?format=json')
  .then(response => response.json())
  .then(data => { document.getElementById('ip-address').textContent = data.ip; })
  .catch(error => console.error('Error fetching IP address:', error));

//------------------------------------------------Network
async function measureLatency() {
  const start = performance.now();
  await fetch("https://www.google.com", { mode: "no-cors" });
  const latency = Math.round(performance.now() - start);
  document.getElementById("latency-status").innerText = `Latency: ${latency} ms`;
}

function checkNetworkInfo() {
  const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  const set = (id, text) => { document.getElementById(id).innerText = text; };
  if (connection) {
    set("connection-type", `Connection Type: ${connection.type || 'Unknown'}`);
    set("downlink-speed", `Downlink Speed: ${connection.downlink} Mbps`);
    set("effective-connection-type", `Effective Connection Type: ${connection.effectiveType}`);
  } else {
    set("connection-type", "Connection Type: Not available");
    set("downlink-speed", "Downlink Speed: Not available");
    set("effective-connection-type", "Effective Connection Type: Not available");
  }
}

//------------------------------------------------Date
function clock() {
  const now = new Date();
  const date = now.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
  const time = now.toLocaleTimeString("en-GB", { hour12: false });
  document.getElementById("date-time").textContent = `${date} - ${time}`;
}

window.addEventListener("load", () => {
  checkNetworkInfo();
  measureLatency();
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
