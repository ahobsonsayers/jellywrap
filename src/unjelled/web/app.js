/* unjelled — renders the 13 cards from /api/wrapped. No framework, no build step. */

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const GENRE_COLOURS = ["#A78BFA", "#FF9BD2", "#4C7DFF", "#FBBF24", "#34D399", "#2A2340"];

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pct = (n) => `${Math.round(n * 100)}%`;
const img = (id, cls = "poster-s") => (id ? `<img class="${cls}" src="/img/${encodeURIComponent(id)}.jpg" alt="" loading="lazy">` : "");

function frame(cardName, index, html) {
  return `<section class="frame" data-card="${cardName}"><div class="card">${html}<div class="foot"><div>unjelled</div><div>${String(index).padStart(2, "0")} / 13</div></div></div></section>`;
}

function head(eyebrow, index) {
  return `<div class="top"><div class="eyebrow">${esc(eyebrow)}</div><div class="num">${String(index).padStart(2, "0")} / 13</div></div>`;
}

/* ---------- 01 hero ---------- */
function heroCard(d, name, index) {
  let months = d.months.slice();
  while (months.length && months[months.length - 1] === 0) months.pop();
  if (months.length === 0) months = [0];
  const max = Math.max(...months, 1);
  const step = months.length > 1 ? 900 / (months.length - 1) : 900;
  const pts = months.map((v, i) => [i * step, 300 - (v / max) * 290]);
  const line = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const peakIndex = months.indexOf(Math.max(...months));
  const peak = pts[peakIndex] || [0, 0];
  const labels = ["Jan", "Mar", "May", "Jul", "Sep", "Nov"].map((m) => `<div>${m}</div>`).join("");
  return frame("hero", index, `
    ${head(`${name} · ${d.periodLabel}`, index)}
    <div class="mid">
      <div><div class="kicker">${esc(name)} watched</div><div class="huge">${Math.round(d.hours)}</div><div class="unit">hours</div></div>
      <div class="sub">That is <b>${d.days} days</b> — <b>${(d.share * 100).toFixed(1)}%</b> of everything all users watched.</div>
      <div>
        <svg class="chart" viewBox="0 0 900 300" preserveAspectRatio="none">
          <defs><linearGradient id="ag" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#FF9BD2" stop-opacity=".55"/><stop offset="100%" stop-color="#9F7BFF" stop-opacity=".02"/></linearGradient><linearGradient id="lg" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#9F7BFF"/><stop offset="100%" stop-color="#FF9BD2"/></linearGradient></defs>
          <g><line class="gl" x1="0" y1="75" x2="900" y2="75"/><line class="gl" x1="0" y1="150" x2="900" y2="150"/><line class="gl" x1="0" y1="225" x2="900" y2="225"/><line class="gl" x1="0" y1="299" x2="900" y2="299"/></g>
          <path d="${line} L900,300 L0,300 Z" fill="url(#ag)"/>
          <path d="${line}" fill="none" stroke="url(#lg)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="${peak[0]}" cy="${peak[1]}" r="11" fill="#FF9BD2"/>
        </svg>
        <div class="mlab">${labels}</div>
        ${d.peak_month ? `<div class="peak"><span class="dotm"></span><div>${esc(d.peak_month)} was the heaviest month — <b>${Math.round(d.peak_hours)} hours</b>.</div></div>` : ""}
      </div>
    </div>`);
}

/* ---------- 02 all users ---------- */
function serverCard(d, index) {
  const filmPct = d.hours ? (d.film_hours / d.hours) * 100 : 50;
  const max = Math.max(...d.leaders.map((l) => l.hours), 1);
  const rows = d.leaders
    .map((l) => {
      const mine = l.name === d.owner;
      return `<div class="row"><div class="lab"><div class="nm"${mine ? ' style="font-size:29px"' : ""}>${mine ? '<span class="you">You</span>' : esc(l.name)}</div><div class="vl">${l.hours} h</div></div><div class="bar"><i style="width:${pct(l.hours / max)}"></i></div></div>`;
    })
    .join("");
  return frame("server", index, `
    ${head("All users · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Everyone watched</div>
      <div><div class="huge">${d.hours.toLocaleString("en-GB")}</div><div class="unit">hours</div></div>
      <div class="split"><div style="width:${filmPct}%;background:#4C7DFF"></div><div style="width:${100 - filmPct}%;background:#C9A6FF"></div></div>
      <div class="legend"><div><span class="dot" style="background:#4C7DFF"></span>Film ${d.film_hours.toLocaleString("en-GB")} h</div><div><span class="dot" style="background:#C9A6FF"></span>TV ${d.tv_hours.toLocaleString("en-GB")} h</div></div>
      <div class="rows" style="gap:16px">${rows}</div>
    </div>`);
}

/* ---------- 03 cast ---------- */
function castCard(d, index) {
  if (!d.name) return frame("cast", index, `${head("cast · " + d.periodLabel, index)}<div class="mid"><div class="empty">No cast metadata for this period — the items are no longer in the library.</div></div>`);
  const posters = d.posters.map((p) => img(p)).join("");
  const runners = d.runners.map((r) => `<div class="rrow">${esc(r.name)} <span>· ${r.titles} titles</span></div>`).join("");
  return frame("cast", index, `
    ${head("cast · " + d.periodLabel, index)}
    <div class="rowmid">
      <div class="coll">
        <div class="kicker">On your screen more than anyone else</div>
        <div class="huge xs">${esc(d.name)}</div>
        <div class="sub" style="font-size:26px">In <b>${d.titles}</b> ${d.titles === 1 ? "title" : "titles"} this year.</div>
        <div class="fan">${posters}</div>
        <div class="list">${runners}</div>
      </div>
    </div>`);
}

/* ---------- 04 genres ---------- */
function genresCard(d, index) {
  const bar = (list) =>
    list
      .map((g, i) => `<div style="width:${g.pct}%;background:${GENRE_COLOURS[i] || "#2A2340"}"></div>`)
      .join("");
  const legend = d.mine
    .map((g, i) => {
      const all = d.all.find((x) => x.name === g.name);
      return `<div><span class="sw" style="background:${GENRE_COLOURS[i] || "#2A2340"}"></span>${esc(g.name)}<b>${g.pct} <span>/ ${all ? all.pct : 0}</span></b></div>`;
    })
    .join("");
  return frame("genres", index, `
    ${head("taste · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Genres, by watch time</div>
      <div style="display:flex;flex-direction:column;gap:26px">
        <div class="srow"><div class="slab"><div>You</div><b>${Math.round(d.mineHours)} h</b></div><div class="sbar">${bar(d.mine)}</div></div>
        <div class="srow"><div class="slab"><div>All users</div><b>${Math.round(d.allHours).toLocaleString("en-GB")} h</b></div><div class="sbar">${bar(d.all)}</div></div>
      </div>
      <div class="lghead">You / all users</div>
      <div class="lgen">${legend}</div>
    </div>`);
}

/* ---------- 05 your shows ---------- */
function myShowsCard(d, index) {
  const max = Math.max(...d.map((s) => s.episodes), 1);
  const rows = d.map((s) => {
    return `<div class="prow">${img(s.series_id)}<div class="pcol"><div class="hd"><div class="nm">${esc(s.name)}</div><div class="vl"><b>${s.episodes}</b> ${s.episodes === 1 ? "episode" : "episodes"}</div></div><div class="bar"><i style="width:${pct(s.episodes / max)}"></i></div></div></div>`;
  }).join("");
  return frame("shows", index, `${head("shows · " + d.periodLabel, index)}<div class="mid"><div class="kicker">Episodes watched</div><div class="rows">${rows || '<div class="empty">No series watched in this period.</div>'}</div></div>`);
}

/* ---------- 06 your films ---------- */
function myFilmsCard(d, index) {
  const posters = d.top.map((f) => img(f.id)).join("");
  return frame("films", index, `
    ${head("films · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">You finished</div>
      <div><div class="huge">${d.finished}</div><div class="unit">of ${d.started} films</div></div>
      <div class="sub">${d.unfinished === 1 ? "One you started and never finished." : `${d.unfinished} you started and never finished.`}</div>
      <div class="stripbox"><div class="striplab">The films you gave the most time to</div><div class="strip">${posters}</div></div>
    </div>`);
}

/* ---------- 07 all films ---------- */
function allFilmsCard(d, index) {
  const max = Math.max(...d.map((f) => f.viewings), 1);
  const rows = d.map((f) => `
    <div class="prow">${img(f.id)}<div class="pcol">
      <div class="nm">${esc(f.name)}</div>
      <div class="youline${f.you ? "" : " no"}">${f.you ? "You watched it" : "You did not watch this"}</div>
      <div class="mb"><div class="bar" style="flex:1"><i style="width:${pct(f.viewings / max)}"></i></div><div class="fv"><b>${f.viewings}</b>viewings</div></div>
    </div></div>`).join("");
  return frame("all-films", index, `${head("All users · films · " + d.periodLabel, index)}<div class="mid"><div class="kicker">Most watched films</div><div class="rows">${rows || '<div class="empty">Nothing watched.</div>'}</div></div>`);
}

/* ---------- 08 all shows ---------- */
function allShowsCard(d, index) {
  const maxPeople = Math.max(...d.map((s) => s.people), 1);
  const maxEpisodes = Math.max(...d.map((s) => s.episodes), 1);
  const rows = d.map((s) => {
    return `<div class="prow">${img(s.series_id)}<div class="pcol">
      <div class="nm">${esc(s.name)}</div>
      <div class="youline${s.you_episodes ? "" : " no"}">${s.you_episodes ? `You watched <b>${s.you_episodes} episodes</b>` : "You did not watch this"}</div>
      <div class="mb people"><div class="ml">People</div><div class="track"><i style="width:${pct(s.people / maxPeople)}"></i></div><div class="mv">${s.people}</div></div>
      <div class="mb eps"><div class="ml">Episodes</div><div class="track"><i style="width:${pct(s.episodes / maxEpisodes)}"></i></div><div class="mv">${s.episodes}</div></div>
    </div></div>`;
  }).join("");
  return frame("all-shows", index, `${head("All users · shows · " + d.periodLabel, index)}<div class="mid"><div class="kicker">Ordered by people watching</div><div class="rows">${rows || '<div class="empty">Nothing watched.</div>'}</div><div class="legendrow"><div><b>People</b> = how many watched any</div><div><b>Episodes</b> = how many were watched</div></div></div>`);
}

/* ---------- 09 leaders ---------- */
function leadersCard(d, index) {
  const max = Math.max(...d.map((l) => l.episodes), 1);
  const rows = d.map((l) => `
    <div class="prow${l.you ? " me" : ""}"><div class="av">${esc(l.name[0])}</div><div class="pcol">
      <div class="lab"><div class="nm"${l.you ? ' style="font-size:30px"' : ""}>${l.you ? '<span class="you">You</span>' : esc(l.name)}</div><div class="vl"><b>${l.episodes.toLocaleString("en-GB")}</b>${l.you ? " episodes" : ""}</div></div>
      <div class="bar"><i style="width:${pct(l.episodes / max)}"></i></div>
    </div></div>`).join("");
  const second = d[1] ? d[1].episodes : 0;
  const ratio = second ? d[0].episodes / second : 0;
  const note = ratio < 1.8 ? `${ratio.toFixed(1)}× the next person.` : "Nearly double the next person.";
  const noteLine = d.length > 1 ? `<div class="sub" style="font-size:27px;color:#A99CC4">${note}</div>` : "";
  return frame("leaders", index, `${head("All users · " + d.periodLabel, index)}<div class="mid"><div class="kicker" style="font-size:36px">Episodes watched,<br>by person</div><div class="rows" style="gap:44px">${rows}</div>${noteLine}</div>`);
}

/* ---------- 10 sitting ---------- */
function sittingCard(d, index) {
  const max = Math.max(...d.buckets.map((b) => b.count), 1);
  const bars = d.buckets.map((b) => `<div class="hcol"><div class="cnt">${b.count}</div><div class="bcol" style="height:${pct(b.count / max)}"></div><div class="lbl">${esc(b.label)}</div></div>`).join("");
  return frame("sitting", index, `
    ${head("sitting · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Your usual sitting</div>
      <div><div class="huge sm">${d.median}</div><div class="unit">minutes</div></div>
      <div class="sub">${d.under_hour} of <b>${d.count}</b> sittings ended inside an hour. Only <b>${d.over_four}</b> went past four.</div>
      <div class="hist">${bars}</div>
    </div>`);
}

/* ---------- 11 binge ---------- */
function bingeCard(d, index) {
  if (!d.episodes) return frame("binge", index, `${head("binge · " + d.periodLabel, index)}<div class="mid"><div class="empty">No back-to-back runs this year.</div></div>`);
  const date = new Date(d.day + "T12:00:00");
  const nice = date.toLocaleDateString("en-GB", { day: "numeric", month: "long" });
  return frame("binge", index, `
    ${head("binge · " + d.periodLabel, index)}
    <div class="rowmid">
      <div class="coll">
        <div class="kicker">Longest run in a day</div>
        <div><div class="huge">${d.episodes}</div><div class="unit">episodes</div></div>
        <div class="sub">${nice}, back to back, in one sitting${d.series ? ` — ${esc(d.series)}` : ""}.</div>
      </div>
    </div>`);
}

/* ---------- 12 clock ---------- */
function clockCard(d, index) {
  const maxAll = Math.max(...d.all, 1);
  const pts = d.all.map((v, i) => `${((i * 900) / 23).toFixed(1)},${(330 * (1 - v / maxAll)).toFixed(1)}`).join(" ");
  const maxMine = Math.max(...d.mine, 1);
  const bars = d.mine.map((v, i) => `<div class="hb${i === d.peak || i === (d.peak + 1) % 24 ? " on" : ""}" style="height:${Math.max(1, Math.round((v / maxMine) * 100))}%"></div>`).join("");
  return frame("clock", index, `
    ${head("clock · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Your peak hour</div>
      <div><div class="huge sm">${String(d.peak).padStart(2, "0")}:00</div><div class="unit">to ${String((d.peak + 1) % 24).padStart(2, "0")}:00</div></div>
      <div class="sub">All users peak at <b>${String(d.all_peak).padStart(2, "0")}:00</b>.</div>
      <div class="hours"><svg viewBox="0 0 900 330" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible"><polyline points="${pts}" fill="none" stroke="#7FE3FF" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round" stroke-opacity=".85"/></svg>${bars}</div>
      <div class="chartkey"><span class="kbar"></span>You<span class="kline"></span>All users average</div>
    </div>`);
}

/* ---------- 13 roundup ---------- */
function roundupCard(d, index) {
  const tiles = [
    ["Hours", Math.round(d.hours)],
    ["Viewings", d.viewings],
    ["On the server", d.rank ? `#${d.rank} <span class="small">of ${d.people}</span>` : "—"],
    ["Films unfinished", `${d.unfinished} <span class="small">of ${d.started}</span>`],
    ["Usual sitting", `${d.median} <span class="small">min</span>`],
    ["Peak hour", `${String(d.peak).padStart(2, "0")}:00`],
  ];
  const grid = tiles.map(([k, v]) => `<div class="tile"><div class="tk">${k}</div><div class="tv">${v}</div></div>`).join("");
  return frame("roundup", index, `
    ${head(`${d.name} · ${d.periodLabel}`, index)}
    <div class="mid" style="gap:26px">
      <div class="huge" style="font-size:124px;line-height:.95">${esc(d.name)}<br>${esc(d.periodLabel)}.</div>
      <div class="tiles">${grid}</div>
    </div>`);
}

/* ---------- render ---------- */
async function render(params) {
  const status = document.getElementById("status");
  status.textContent = "loading…";
  const qs = new URLSearchParams(params);
  const res = await fetch(`/api/wrapped?${qs}`);
  if (!res.ok) {
    const msg = await res.text();
    document.getElementById("deck").innerHTML = `<p class="status">${esc(msg)}</p>`;
    status.textContent = "";
    return;
  }
  const payload = await res.json();
  const c = payload.cards;
  const name = payload.user.name;
  const periodLabel = payload.period === "all" ? "all time" : payload.period;
  const ctx = { periodLabel, owner: name };

  const hero = { ...c.hero, ...ctx };
  // Never draw a partial current month: it reads as a collapse, not a trend.
  const now = new Date();
  if (payload.period === String(now.getFullYear())) hero.months = hero.months.slice(0, now.getMonth() || 1);
  const server = { ...c.server, ...ctx, owner: name };
  const genres = { ...c.genres, ...ctx, mineHours: c.hero.hours, allHours: c.server.hours };
  const films = { ...c.films, ...ctx };
  const shows = Object.assign([], c.shows, { periodLabel });
  const allFilms = Object.assign([], c.all_films, { periodLabel });
  const allShows = Object.assign([], c.all_shows, { periodLabel, peopleTotal: c.server.people });
  const leaders = Object.assign([], c.leaders, { periodLabel });
  const sitting = { ...c.sitting, ...ctx };
  const binge = { ...c.binge, ...ctx };
  const clock = { ...c.clock, ...ctx };
  const rank = c.server.leaders.findIndex((l) => l.name === name) + 1;
  const roundup = {
    ...ctx,
    name,
    hours: c.hero.hours,
    viewings: c.hero.viewings,
    rank,
    people: c.server.people,
    unfinished: c.films.unfinished,
    started: c.films.started,
    median: c.sitting.median,
    peak: c.clock.peak,
  };

  const html = [
    heroCard(hero, name, 1),
    serverCard(server, 2),
    castCard({ ...c.cast, ...ctx }, 3),
    genresCard(genres, 4),
    myShowsCard(shows, 5),
    myFilmsCard(films, 6),
    allFilmsCard(allFilms, 7),
    allShowsCard(allShows, 8),
    leadersCard(leaders, 9),
    sittingCard(sitting, 10),
    bingeCard(binge, 11),
    clockCard(clock, 12),
    roundupCard(roundup, 13),
  ].join("");

  const only = new URLSearchParams(location.search).get("only");
  const parts = html.split("</section>").filter(Boolean).map((p) => p + "</section>");
  document.getElementById("deck").innerHTML = only
    ? parts[Number(only) - 1] || parts[0]
    : html;
  scale();
  status.textContent = `${name}, ${periodLabel}`;
}

function scale() {
  document.querySelectorAll(".frame").forEach((f) => {
    const card = f.firstElementChild;
    const s = f.clientWidth / 1080;
    card.style.transform = `scale(${s})`;
    f.style.height = `${1350 * s}px`;
  });
}

/* ---------- export ---------- */
async function exportPack() {
  const button = document.getElementById("export");
  const status = document.getElementById("status");
  button.disabled = true;
  const name = document.getElementById("user").value || "pack";
  const period = document.getElementById("period").value || "";
  const zip = new JSZip();
  const frames = [...document.querySelectorAll(".frame")];
  for (let i = 0; i < frames.length; i++) {
    const card = frames[i].firstElementChild;
    const previous = card.style.transform;
    card.style.transform = "none";
    status.textContent = `rendering ${i + 1} / ${frames.length}`;
    const dataUrl = await htmlToImage.toPng(card, { width: 1080, height: 1350, pixelRatio: 2, cacheBust: false });
    card.style.transform = previous;
    zip.file(`unjelled-${name}-${period}-${String(i + 1).padStart(2, "0")}.png`, dataUrl.split(",")[1], { base64: true });
  }
  status.textContent = "zipping…";
  const blob = await zip.generateAsync({ type: "blob" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `unjelled-${name}-${period}.zip`;
  a.click();
  URL.revokeObjectURL(url);
  button.disabled = false;
  status.textContent = "done";
}

/* ---------- boot ---------- */
async function boot() {
  const meta = await (await fetch("/api/meta")).json();
  const userSelect = document.getElementById("user");
  userSelect.innerHTML = meta.users.map((u) => `<option value="${esc(u.name)}">${esc(u.name)}</option>`).join("");
  userSelect.value = meta.default_user;

  const periodSelect = document.getElementById("period");
  periodSelect.innerHTML = meta.years.map((y) => `<option value="${y}">${y}</option>`).join("") + '<option value="all">All time</option>';

  const run = () => render({ user: userSelect.value, period: periodSelect.value });
  userSelect.addEventListener("change", run);
  periodSelect.addEventListener("change", run);
  document.getElementById("export").addEventListener("click", exportPack);
  addEventListener("resize", scale);
  await run();
}

boot();
