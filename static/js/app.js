/* Dashboard controller: polls /api/state and updates the UI. */
(() => {
  const $ = (id) => document.getElementById(id);
  const CIRC = 2 * Math.PI * 58;            // gauge circumference (r = 58)
  const POLL_MS = 400;
  let lastEventKey = "";

  const fmtTime = (s) => [s / 3600, (s % 3600) / 60, s % 60].map((n) => String(Math.floor(n)).padStart(2, "0")).join(":");
  const setText = (id, v) => { const el = $(id); if (el.textContent !== String(v)) el.textContent = v; };
  const tone = (id, text, cls) => { const el = $(id); el.textContent = text; el.className = cls || ""; };

  function renderEvents(events) {
    const key = events.map((e) => e.time + e.message).join("|");
    if (key === lastEventKey) return;
    const ul = $("events");
    const prevFirst = lastEventKey;
    lastEventKey = key;
    if (!events.length) { ul.innerHTML = '<li class="empty">No events yet. The log fills as the system detects behaviour.</li>'; return; }
    ul.innerHTML = events.map((e, i) =>
      `<li class="${e.level}${i === 0 && prevFirst ? " fresh" : ""}"><time>${e.time}</time><i class="dot"></i><span>${e.message}</span><span class="sev">${e.level}</span></li>`).join("");
  }

  function render(s) {
    const live = $("pillLive");
    live.className = "pill " + (s.camera.ok ? "live" : "off");
    setText("pillText", s.camera.ok ? "Live" : "Camera offline");

    setText("cardCamera", s.camera.label);
    setText("cardAI", s.ai);
    setText("cardScore", s.score);
    setText("cardState", s.driver_status);

    // gauge
    $("gaugeFg").style.strokeDashoffset = CIRC * (1 - s.score / 100);
    setText("scoreBand", { green: "Safe", yellow: "Caution", red: "At risk" }[s.score_band]);
    setText("gaugeValue", s.score);
    document.body.classList.remove("score-yellow", "score-red", "level-1", "level-2");
    if (s.score_band !== "green") document.body.classList.add("score-" + s.score_band);
    if (s.alert_level) document.body.classList.add("level-" + s.alert_level);

    // chips + health
    setText("chipFps", s.fps + " FPS");
    const chip = $("chipAlert"); chip.textContent = s.alert_label; chip.className = "chip " + s.alert_label;
    $("barFps").style.width = Math.min(100, (s.fps / 30) * 100) + "%";
    $("barLat").style.width = Math.min(100, (s.latency_ms / 100) * 100) + "%";
    setText("txtFps", s.fps + " fps"); setText("txtLat", s.latency_ms + " ms");

    // status list
    tone("stFace", s.face ? "Yes" : "No", s.face ? "ok" : "bad");
    tone("stHead", s.head, ["Left", "Right", "Down", "Up", "No face"].includes(s.head) ? "warn" : "");
    tone("stEyes", s.eyes, s.eyes === "Closed" ? "bad" : "");
    tone("stMouth", s.mouth, s.mouth === "Yawning" ? "warn" : "");
    tone("stAlert", s.alert_label, s.alert_level === 2 ? "bad" : s.alert_level === 1 ? "warn" : "ok");
    setText("stBlinks", s.blinks); setText("stYawns", s.yawns);

    // stats
    setText("sBlinks", s.blinks); setText("sYawns", s.yawns);
    setText("sWarnings", s.warnings); setText("sAlerts", s.alerts);
    setText("sTime", fmtTime(s.session_seconds)); setText("sAvg", s.avg_score + "%");

    // banner
    const banner = $("alertBanner");
    banner.classList.toggle("show", s.alert_level > 0);
    banner.classList.toggle("warn", s.alert_level === 1);
    if (s.alert_message) setText("alertText", s.alert_message);

    $("btnMute").classList.toggle("active", s.muted);
    $("btnMute").innerHTML = `<i class="bi bi-volume-${s.muted ? "mute" : "up"}-fill"></i>`;
    renderEvents(s.events);
  }

  async function poll() {
    try {
      const res = await fetch("/api/state", { cache: "no-store" });
      render(await res.json());
    } catch {
      $("pillLive").className = "pill off";
      setText("pillText", "Server offline");
    } finally {
      setTimeout(poll, POLL_MS);
    }
  }

  $("btnReset").addEventListener("click", () => { lastEventKey = ""; fetch("/api/reset", { method: "POST" }); });
  $("btnMute").addEventListener("click", () => fetch("/api/mute", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }));
  poll();
})();
