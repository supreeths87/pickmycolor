const API_URL = "http://127.0.0.1:8000";

const imageInput = document.getElementById("imageInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const statusEl = document.getElementById("status");
const metaEl = document.getElementById("meta");
const masksEl = document.getElementById("masks");
const apparelEl = document.getElementById("apparelPreviews");
const bgEl = document.getElementById("bgPreviews");
const recEl = document.getElementById("recommendations");

analyzeBtn.addEventListener("click", runAnalysis);

async function runAnalysis() {
  const file = imageInput.files?.[0];
  if (!file) {
    setStatus("Please select an image first.");
    return;
  }

  analyzeBtn.disabled = true;
  setStatus("Analyzing image...");

  try {
    const formData = new FormData();
    formData.append("image", file);

    const analyzeRes = await fetch(`${API_URL}/analyze`, {
      method: "POST",
      body: formData,
    });

    if (!analyzeRes.ok) {
      throw new Error(await readError(analyzeRes));
    }

    const analysis = await analyzeRes.json();
    const recRes = await fetch(`${API_URL}/recommendations/${analysis.analysis_id}`);
    if (!recRes.ok) {
      throw new Error(await readError(recRes));
    }

    const recs = await recRes.json();
    renderAnalysis(analysis, recs);
    setStatus("Analysis complete.");
  } catch (err) {
    setStatus(`Error: ${err.message}`);
  } finally {
    analyzeBtn.disabled = false;
  }
}

async function readError(response) {
  try {
    const payload = await response.json();
    return payload.detail || JSON.stringify(payload);
  } catch {
    return `HTTP ${response.status}`;
  }
}

function renderAnalysis(analysis, recs) {
  metaEl.classList.remove("hidden");
  masksEl.classList.remove("hidden");
  apparelEl.classList.remove("hidden");
  bgEl.classList.remove("hidden");
  recEl.classList.remove("hidden");

  metaEl.innerHTML = `
    <h2>Analysis</h2>
    <p><strong>ID:</strong> ${analysis.analysis_id}</p>
    <p><strong>File:</strong> ${analysis.filename}</p>
    <p><strong>Detected undertone:</strong> ${analysis.skin_undertone}</p>
  `;

  const masksGrid = document.getElementById("masksGrid");
  masksGrid.innerHTML = "";
  addImageCard(masksGrid, "Skin Mask", analysis.masks.skin);
  addImageCard(masksGrid, "Apparel Mask", analysis.masks.apparel || analysis.masks.shirt);
  addImageCard(masksGrid, "Background Mask", analysis.masks.background);

  const apparelGrid = document.getElementById("apparelGrid");
  apparelGrid.innerHTML = "";
  const apparelPreviews = analysis.apparel_previews || analysis.shirt_previews || [];
  apparelPreviews.forEach((item) => {
    addImageCard(apparelGrid, `${item.name} (${item.hex})`, item.preview, item.hex);
  });

  const bgGrid = document.getElementById("bgGrid");
  bgGrid.innerHTML = "";
  analysis.background_previews.forEach((item) => {
    addImageCard(bgGrid, `${item.name} (${item.hex})`, item.preview, item.hex);
  });

  const topGrid = document.getElementById("topGrid");
  topGrid.innerHTML = "";
  recs.recommendations.top.forEach((item) => addRecommendationCard(topGrid, item));

  const avoidGrid = document.getElementById("avoidGrid");
  avoidGrid.innerHTML = "";
  recs.recommendations.avoid.forEach((item) => addRecommendationCard(avoidGrid, item));
}

function addImageCard(parent, title, src, swatchHex = null) {
  const card = document.createElement("article");
  card.className = "card";

  const swatch = swatchHex
    ? `<span class="swatch" style="background:${swatchHex}"></span>`
    : "";

  card.innerHTML = `
    <img src="${src}" alt="${title}" />
    <div class="body">${swatch}<strong>${title}</strong></div>
  `;
  parent.appendChild(card);
}

function addRecommendationCard(parent, item) {
  const card = document.createElement("article");
  card.className = "card";
  card.innerHTML = `
    <img src="${item.preview}" alt="${item.variant_id}" />
    <div class="body">
      <p><strong>${item.variant_id}</strong></p>
      <p><span class="swatch" style="background:${(item.apparel || item.shirt).hex}"></span>Worn Color: ${(item.apparel || item.shirt).name} (${(item.apparel || item.shirt).hex})</p>
      <p><span class="swatch" style="background:${item.background.hex}"></span>Background: ${item.background.name} (${item.background.hex})</p>
      <p>Contrast: ${item.scores.contrast} | Harmony: ${item.scores.harmony} | Total: ${item.scores.total}</p>
      <p>${item.reason}</p>
    </div>
  `;
  parent.appendChild(card);
}

function setStatus(message) {
  statusEl.textContent = message;
}
