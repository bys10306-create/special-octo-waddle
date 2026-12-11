const API = "http://127.0.0.1:8756";

const statusEl = document.getElementById("status");
const pathEl = document.getElementById("path");
const outEl = document.getElementById("outpath");
const outputEl = document.getElementById("output");

async function post(path, body) {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

async function health() {
  try {
    const res = await fetch(`${API}/api/health`);
    const data = await res.json();
    statusEl.textContent = `${data.backend} (${data.device})`;
    statusEl.className = "badge ok";
  } catch {
    statusEl.textContent = "engine offline";
    statusEl.className = "badge off";
  }
}

document.querySelectorAll("button[data-action]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const path = pathEl.value.trim();
    if (!path) {
      outputEl.textContent = "Enter a media file path first.";
      return;
    }
    const needsOutput = ["srt", "cut"].includes(btn.dataset.action);
    const outputPath = outEl.value.trim();
    if (needsOutput && !outputPath) {
      outputEl.textContent = "Enter an output path first.";
      return;
    }

    outputEl.textContent = "Working…";
    try {
      let result;
      switch (btn.dataset.action) {
        case "info":
          result = await post("/api/media/info", { path });
          break;
        case "captions":
          result = await post("/api/captions", { path, model_size: "base" });
          break;
        case "silence":
          result = await post("/api/silence", { path });
          break;
        case "scenes":
          result = await post("/api/scenes", { path });
          break;
        case "proxy":
          result = await post("/api/proxy", outputPath ? { path, output: outputPath } : { path });
          break;
        case "srt":
          result = await post("/api/captions/srt", { path, output: outputPath, model_size: "base" });
          break;
        case "cut":
          result = await post("/api/silence/cut", { path, output: outputPath });
          break;
      }
      outputEl.textContent = JSON.stringify(result, null, 2);
    } catch (err) {
      outputEl.textContent = String(err);
    }
  });
});

health();
