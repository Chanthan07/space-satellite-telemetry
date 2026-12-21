let angle = 0;

function drawOrbit(orbit, health) {
  const c = document.getElementById("orbitCanvas");
  const ctx = c.getContext("2d");
  const w = c.width, h = c.height;
  ctx.fillStyle = "#02050c";
  ctx.fillRect(0, 0, w, h);

  // Earth
  const cx = w / 2, cy = h / 2;
  ctx.beginPath();
  ctx.arc(cx, cy, 34, 0, Math.PI * 2);
  ctx.fillStyle = "#0284c7";
  ctx.fill();

  // Eclipse shadow half
  ctx.fillStyle = "rgba(2, 6, 23, 0.55)";
  ctx.fillRect(cx, 0, w / 2, h);

  // Orbit ring
  ctx.strokeStyle = "#334155";
  ctx.setLineDash([6, 6]);
  ctx.beginPath();
  ctx.ellipse(cx, cy, 240, 62, 0, 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]);

  const sx = cx + Math.cos(angle) * 240;
  const sy = cy + Math.sin(angle) * 62;
  ctx.fillStyle = health === "FAULT" ? "#ef4444" : "#38bdf8";
  ctx.fillRect(sx - 10, sy - 6, 20, 12);
  ctx.fillStyle = "#fbbf24";
  ctx.fillRect(sx - 24, sy - 3, 12, 6);
  ctx.fillRect(sx + 12, sy - 3, 12, 6);

  ctx.fillStyle = "#94a3b8";
  ctx.font = "11px monospace";
  ctx.fillText(`ORBIT PHASE: ${orbit}`, 16, 24);
  angle += 0.04;
}

async function refresh() {
  const res = await fetch("/api/dashboard");
  const d = await res.json();
  const l = d.latest;
  document.getElementById("battVal").textContent = `${l.battery_v} V`;
  document.getElementById("socVal").textContent = `SOC ${l.battery_soc}%`;
  document.getElementById("solarVal").textContent = `${l.solar_w} W`;
  document.getElementById("orbitVal").textContent = `Orbit: ${l.orbit}`;
  document.getElementById("tempVal").textContent = `${l.temp_c} °C`;
  document.getElementById("modeVal").textContent = l.subsystem_mode;
  document.getElementById("rssiVal").textContent = `${l.rssi_dbm} dBm`;
  document.getElementById("seqVal").textContent = `PKT #${l.seq}`;

  const hb = document.getElementById("healthBadge");
  hb.textContent = l.health;
  hb.className = "badge " + (l.health === "FAULT" ? "crit" : l.health === "WARNING" ? "warn" : "ok");

  document.getElementById("faultList").innerHTML = d.faults.map(f =>
    `<div class="fault"><strong>[${f.health}] PKT #${f.seq}</strong>: ${f.message}</div>`
  ).join("") || `<div class="sub">All satellite subsystems nominal.</div>`;

  document.getElementById("pktBody").innerHTML = d.packets.map(p =>
    `<tr><td>#${p.seq}</td><td>${p.orbit}</td><td>${p.battery_v}V</td><td>${p.solar_w}W</td><td>${p.temp_c}°C</td><td><code>${p.raw_hex}</code></td></tr>`
  ).join("");
  drawOrbit(l.orbit, l.health);
}

async function sim(mode) {
  await fetch("/api/simulate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode }) });
  await refresh();
}

setInterval(() => drawOrbit(document.getElementById("orbitVal").textContent.replace("Orbit: ", ""), document.getElementById("healthBadge").textContent), 90);
refresh();
