/* jellywrap — renders the cards from /api/wrapped. No framework, no build step. */

const TOTAL = 16;

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const GENRE_COLOURS = ["#A78BFA", "#FF9BD2", "#8CA5F2", "#E5B45F", "#5FC9A9", "#A8D8EA"];

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pct = (n) => `${Math.round(n * 100)}%`;
const imgUrl = (id) => `/img/${encodeURIComponent(id)}.jpg`;
const img = (id, cls = "poster-s") => (id ? `<img class="${cls}" src="${imgUrl(id)}" alt="" loading="lazy">` : "");

const splitBlock = (film, total) => {
  const filmPct = total ? (film / total) * 100 : 50;
  const filmHours = Math.round(film);
  return `<div class="splitrow">
        <div class="split"><div style="width:${filmPct}%;background:#8CA5F2"></div><div style="width:${100 - filmPct}%;background:#C9A6FF"></div></div>
        <div class="legend"><div><span class="dot" style="background:#8CA5F2"></span>Film ${filmHours} h</div><div><span class="dot" style="background:#C9A6FF"></span>TV ${Math.round(total) - filmHours} h</div></div>
      </div>`;
};

const SKINS = "abcdefghijl".split("");
function frame(cardName, index, html) {
  return `<section class="frame" data-card="${cardName}"><div class="card ${SKINS[(index - 1) % SKINS.length]}">${html}<div class="foot"><div>jellywrap</div><div>${String(index).padStart(2, "0")} / ${TOTAL}</div></div></div></section>`;
}

function head(eyebrow, index) {
  return `<div class="top"><div class="eyebrow">${esc(eyebrow)}</div><div class="num">${String(index).padStart(2, "0")} / ${TOTAL}</div></div>`;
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
      <div class="kicker">You watched</div>
      <div>
        <div class="huge">${Math.round(d.hours)}</div>
        <div class="unit">hours</div>
      </div>
      <div class="sub">${d.showOthers
        ? `That is <b>${d.days} days</b> — <b>${(d.share * 100).toFixed(1)}%</b> of all content watched by everyone.`
        : `That is <b>${d.days} days</b> watched.`}</div>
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
  if (!d.showOthers) return frame("server", index, `${head("all users · " + d.periodLabel, index)}<div class="mid"><div class="empty">Other users are hidden.</div></div>`);
  const filmPct = d.hours ? (d.film_hours / d.hours) * 100 : 50;
  const all = d.leaders.concat(d.me ? [d.me] : []);
  const max = Math.max(...all.map((l) => l.value), 1);
  const row = (l) => `<div class="row${l.you ? " me" : ""}"><div class="lab"><div class="nm">${l.rank}. ${l.you ? '<span class="you">You</span>' : esc(l.name)}</div><div class="vl">${l.value.toLocaleString("en-GB")} h <span class="days">${Math.round(l.value / 24)} d</span></div></div><div class="bar dv"><i class="f" style="width:${pct((l.film || 0) / max)}"></i><i class="t" style="width:${pct((l.tv || 0) / max)}"></i></div></div>`;
  const gap = d.me && d.me.rank > 5 ? '<div class="gapdots">···</div>' : "";
  const rows = d.leaders.map(row).join("") + gap + (d.me ? row(d.me) : "");
  return frame("server", index, `
    ${head("All users · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Everyone watched</div>
      <div><div class="huge">${d.hours.toLocaleString("en-GB")}</div><div class="unit">hours <span class="quiet">(${Math.round(d.hours / 24)} days)</span></div></div>
      <div class="split"><div style="width:${filmPct}%;background:#8CA5F2"></div><div style="width:${100 - filmPct}%;background:#C9A6FF"></div></div>
      <div class="legend"><div><span class="dot" style="background:#8CA5F2"></span>Film ${d.film_hours.toLocaleString("en-GB")} h</div><div><span class="dot" style="background:#C9A6FF"></span>TV ${d.tv_hours.toLocaleString("en-GB")} h</div></div>
      <div class="rows" style="gap:14px">${rows}</div>
    </div>`);
}

/* ---------- 03 cast ---------- */
function castCard(d, index) {
  if (!d.name) return frame("cast", index, `${head("cast · " + d.periodLabel, index)}<div class="mid"><div class="empty">No cast metadata for this period — the items are no longer in the library.</div></div>`);
  const runners = d.runners.map((r) => `<div class="rrow"><span class="rn">${esc(r.name)}</span><span class="rt">${esc(r.in || `${r.titles} titles`)}</span></div>`).join("");
  const visual = `<img class="face" src="/face.jpg?name=${encodeURIComponent(d.name)}" alt="">`;
  return frame("cast", index, `
    ${head("cast · " + d.periodLabel, index)}
    <div class="rowmid">
      <div class="coll">
        <div class="kicker">On your screen more than anyone else</div>
        <div class="huge xs">${esc(d.name)}</div>
        <div class="sub">In <b>${esc(d.in || `${d.titles} titles`)}</b>${d.titles > 1 ? ` and ${d.titles - 1} more` : ""}.</div>
        <div class="list">${runners}</div>
      </div>
      ${visual}
    </div>`);
}

/* ---------- 04 genres ---------- */
function genresCard(d, index) {
  const bar = (list) =>
    list
      .map((g, i) => `<div style="width:${g.width}%;background:${GENRE_COLOURS[i] || "#2A2340"}"></div>`)
      .join("");
  const avgRow = d.showOthers
    ? `<div class="srow"><div class="slab"><div>Average</div></div><div class="sbar">${bar(d.all)}</div></div>`
    : "";
  const legend = d.mine
    .map((g, i) => {
      const all = d.all.find((x) => x.name === g.name);
      const compare = d.showOthers ? ` <span>/ ${all ? (all.hours || "<1") + " h" : "–"}</span>` : "";
      return `<div><span class="sw" style="background:${GENRE_COLOURS[i] || "#2A2340"}"></span>${esc(g.name)}<b>${g.hours || "<1"} h${compare}</b></div>`;
    })
    .join("");
  return frame("genres", index, `
    ${head("taste · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Genres, by watch time</div>
      <div style="display:flex;flex-direction:column;gap:26px">
        <div class="srow"><div class="slab"><div>You</div></div><div class="sbar">${bar(d.mine)}</div></div>
        ${avgRow}
      </div>
      <div class="lghead">${d.showOthers ? "You / average" : "Your watch time"}</div>
      <div class="lgen">${legend}</div>
    </div>`);
}

/* ---------- 02 films and tv ---------- */
function filmsCard(d, index) {
  return frame("films", index, `
    ${head("films and tv · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Your year, split</div>
      <div class="pair">
        <div><div class="huge sm">${d.started}</div><div class="unit">films</div></div>
        <div><div class="huge sm">${d.shows}</div><div class="unit">TV shows</div></div>
        <div><div class="huge sm">${d.episodes.toLocaleString("en-GB")}</div><div class="unit">episodes</div></div>
      </div>
      <div class="quietline">${d.unfinished} films left unfinished</div>
      ${splitBlock(d.film_hours, d.hours)}
    </div>`);
}

/* ---------- 03 your shows ---------- */
function showsCard(d, index) {
  const maxEp = Math.max(...d.top_shows.map((s) => s.episodes), 1);
  const rows = d.top_shows.map((s) => `<div class="sr">
      <div class="srp">${s.id ? `<img src="${imgUrl(s.id)}" alt="">` : ""}</div>
      <div class="src">
        <div class="srhd"><div class="srn">${esc(s.name)}</div><div class="sre">${s.episodes} ${s.episodes === 1 ? "episode" : "episodes"}</div></div>
        <div class="bar"><i style="width:${pct(s.episodes / maxEp)}"></i></div>
      </div>
    </div>`).join("");
  return frame("shows", index, `
    ${head("shows · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Your top shows</div>
      <div class="shelf">${rows}</div>
    </div>`);
}

/* ---------- 07 all films ---------- */
function allFilmsCard(d, index) {
  if (!d.showOthers) return frame("all-films", index, `${head("All users · films · " + d.periodLabel, index)}<div class="mid"><div class="empty">Other users are hidden.</div></div>`);
  const max = Math.max(...d.map((f) => f.people), 1);
  const rows = d.map((f) => `
    <div class="prow">${img(f.id)}<div class="pcol">
      <div class="nm">${esc(f.name)}</div>
      <div class="youline${f.you ? "" : " no"}">${f.you ? "You watched it" : "You did not watch this"}</div>
      <div class="mb"><div class="bar" style="flex:1"><i style="width:${pct(f.people / max)}"></i></div><div class="fv"><b>${f.people}</b>${f.people === 1 ? "person" : "people"}</div></div>
    </div></div>`).join("");
  return frame("all-films", index, `${head("All users · films · " + d.periodLabel, index)}<div class="mid"><div class="kicker">Most watched films</div><div class="rows">${rows || '<div class="empty">Nothing watched.</div>'}</div></div>`);
}

/* ---------- 08 all shows ---------- */
function allShowsCard(d, index) {
  if (!d.showOthers) return frame("all-shows", index, `${head("All users · shows · " + d.periodLabel, index)}<div class="mid"><div class="empty">Other users are hidden.</div></div>`);
  const maxPeople = Math.max(...d.map((s) => s.people), 1);
  const maxEpisodes = Math.max(...d.map((s) => s.plays), 1);
  const rows = d.map((s) => {
    return `<div class="prow"><div class="posterfill" style="background-image:url(${s.series_id ? imgUrl(s.series_id) : ""})"></div><div class="pcol">
      <div class="hd"><div class="nm">${esc(s.name)}</div>
      <div class="youline${s.you_episodes ? "" : " no"}">${s.you_episodes ? `You watched <b>${s.you_episodes} episodes</b>` : "You did not watch this"}</div></div>
      <div class="mb people"><div class="blab">Watchers: <b>${s.people} ${s.people === 1 ? "person" : "people"}</b></div><div class="track"><i style="width:${pct(s.people / maxPeople)}"></i></div></div>
      <div class="mb eps"><div class="blab">Watches: <b>${s.plays}</b></div><div class="track"><i style="width:${pct(s.plays / maxEpisodes)}"></i></div></div>
    </div></div>`;
  }).join("");
  return frame("all-shows", index, `${head("All users · shows · " + d.periodLabel, index)}<div class="mid"><div class="kicker">Most watched TV shows</div><div class="rows shows">${rows || '<div class="empty">Nothing watched.</div>'}</div></div>`);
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
      ${d.series_id ? `<img class="bingeposter" src="/img/${encodeURIComponent(d.series_id)}.jpg" alt="">` : ""}
    </div>`);
}

/* ---------- 12 clock ---------- */
function clockCard(d, index) {
  const maxAll = Math.max(...d.all, 1);
  const pts = d.all.map((v, i) => `${((i * 900) / 23).toFixed(1)},${(330 * (1 - v / maxAll)).toFixed(1)}`).join(" ");
  const maxMine = Math.max(...d.mine, 1);
  const bars = d.mine.map((v) => `<div class="hb" style="height:${Math.max(1, Math.round((v / maxMine) * 100))}%"></div>`).join("");
  const allLine = d.showOthers
    ? `<svg viewBox="0 0 900 330" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible"><polyline points="${pts}" fill="none" stroke="#A8D8EA" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round" stroke-opacity=".85"/></svg>`
    : "";
  const allPeak = d.showOthers ? `<div class="sub">All users peak at <b>${String(d.all_peak).padStart(2, "0")}:00</b>.</div>` : "";
  const chartkey = d.showOthers
    ? `<div class="chartkey"><span class="kbar"></span>You<span class="kline"></span>All users average</div>`
    : `<div class="chartkey"><span class="kbar"></span>You</div>`;
  return frame("clock", index, `
    ${head("clock · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Your peak hour</div>
      <div><div class="huge sm">${String(d.peak).padStart(2, "0")}:00</div><div class="unit">to ${String((d.peak + 1) % 24).padStart(2, "0")}:00</div></div>
      ${allPeak}
      <div class="hours">${allLine}${bars}</div>
      <div class="mlab"><div>00</div><div>06</div><div>12</div><div>18</div><div>23</div></div>
      ${chartkey}
    </div>`);
}

/* ---------- 13 streak ---------- */
function streakCard(d, index) {
  const year = /^\d{4}$/.test(d.periodLabel) ? Number(d.periodLabel) : null;
  let heat = "";
  if (year) {
    const watched = new Set(d.watched);
    const rows = MONTHS.map((label, m) => {
      const days = new Date(Date.UTC(year, m + 1, 0)).getUTCDate();
      const cells = [];
      for (let day = 1; day <= 31; day += 1) {
        if (day > days) {
          cells.push('<i class="d out"></i>');
          continue;
        }
        const iso = `${year}-${String(m + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
        cells.push(`<i class="d${watched.has(iso) ? " on" : ""}"></i>`);
      }
      return `<div class="hrow"><span class="hlab">${label}</span>${cells.join("")}</div>`;
    }).join("");
    heat = `<div class="heat">${rows}</div>`;
  }
  return frame("streak", index, `
    ${head("streak · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Days you watched something</div>
      <div><div class="huge">${d.days}</div><div class="unit">days ${year ? "this year" : "in all"}</div></div>
      <div class="sub">Your longest unbroken run was <b>${d.longest} days</b>.</div>
      ${heat}
    </div>`);
}

/* ---------- 14 twin ---------- */
function twinCard(d, index) {
  if (!d || !d.name) return frame("twin", index, `${head("twin · " + d.periodLabel, index)}<div class="mid"><div class="empty">${d && d.showOthers === false ? "Other users are hidden." : "Nobody else's year looks like yours."}</div></div>`);
  const list = d.examples.map((t) => `<li>${esc(t)}</li>`).join("");
  return frame("twin", index, `
    ${head("twin · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Your viewing twin</div>
      <div class="huge xs">${esc(d.name)}</div>
      <div class="sub">You have <b>${d.shared} titles in common</b>, out of the ${d.of} you watched.</div>
      <div class="both"><div class="bothlab">You both watched</div><ul>${list}</ul></div>
    </div>`);
}

/* ---------- 15 bookends ---------- */
function bookendsCard(d, index) {
  const end = (e, label) => e ? `
    <div class="endcol">
      <div class="tk">${label}</div>
      ${img(e.id, "endposter")}
      <div class="endname">${esc(e.name)}</div>
      <div class="enddate">${new Date(e.at + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long" })}</div>
    </div>` : "";
  return frame("bookends", index, `
    ${head("bookends · " + d.periodLabel, index)}
    <div class="mid">
      <div class="kicker">Where your year started</div>
      <div class="ends">${end(d.film, "First film")}${end(d.show, "First show")}</div>
      <div class="sub">The first film and the first TV show you watched this year.</div>
    </div>`);
}

/* ---------- 16 taste age ---------- */
function ageCard(d, index) {
  const label = d ? d.periodLabel : "";
  if (!d) return frame("age", index, `${head("era · " + label, index)}<div class="mid"><div class="empty">No release years for this period.</div></div>`);
  const who = d.character
    ? `<div class="kicker">Your viewing personality</div>
      <div class="persona">${esc(d.character.name)}</div>
      <div class="sub">From <b>${esc(d.character.show)}</b>.</div>`
    : `<div class="kicker">Your viewing personality</div>
      <div class="persona">${esc(d.label)}</div>
      <div class="sub">A bit of everything, and not much of any one thing.</div>`;
  return frame("age", index, `
    ${head("era · " + d.periodLabel, index)}
    <div class="mid">
      ${who}
      <div class="kicker" style="margin-top:48px">Viewing age</div>
      <div class="huge sm">${d.age}</div>
      <div class="unit">${d.age === 1 ? "year" : "years"}</div>
      <div class="sub">The average thing you watched came out in <b>${d.year}</b>.</div>
      <div class="kicker" style="margin-top:30px">Release years</div>
      <div class="agerange">${d.oldest} <span>to</span> ${d.newest}</div>
    </div>`);
}

/* ---------- 17 roundup ---------- */
function roundupCard(d, index) {
  const tiles = [
    ["Hours", `${Math.round(d.hours).toLocaleString("en-GB")} <span class="small">${d.days} days</span>`],
    ["Films", d.films],
    ["TV shows", d.shows],
    ["Episodes", d.episodes.toLocaleString("en-GB")],
    ["Days watched", `${d.days_watched} <span class="small">days</span>`],
    ["Longest streak", `${d.streak} <span class="small">days</span>`],
  ];
  const grid = tiles.map(([k, v]) => `<div class="tile"><div class="tk">${k}</div><div class="tv">${v}</div></div>`).join("");
  const top = d.top.map((s, i) => `<div class="sg">
      <div class="sgposter">${s.series_id ? `<img src="${imgUrl(s.series_id)}" alt="">` : ""}<div class="sgr">${i + 1}</div></div>
      <div class="sgn">${esc(s.name)}</div>
      <div class="sge">${s.episodes} ${s.episodes === 1 ? "episode" : "episodes"}</div>
    </div>`).join("");
  return frame("roundup", index, `
    ${head(`${d.name} · ${d.periodLabel}`, index)}
    <div class="mid" style="gap:26px">
      <div class="huge grad" style="font-size:104px;line-height:.95">${esc(d.name)} ${esc(d.periodLabel)}.</div>
      <div class="tiles">${grid}</div>
      ${splitBlock(d.film_hours, d.hours)}
      <div class="kicker">Your top 5 shows</div>
      <div class="showgrid">${top}</div>
    </div>`);
}

/* ---------- render ---------- */
let renderSeq = 0;

// Export must never run against a deck that is still the previous pick.
function setBusy(busy) {
  document.getElementById("export").disabled = busy;
  document.getElementById("deck").dataset.ready = busy ? "false" : "true";
}

async function render(params) {
  const status = document.getElementById("status");
  const seq = ++renderSeq;
  setBusy(true);
  status.textContent = "loading…";
  const qs = new URLSearchParams(params);
  const res = await fetch(`/api/wrapped?${qs}`);
  if (seq !== renderSeq) return;
  if (!res.ok) {
    const msg = await res.text();
    document.getElementById("deck").innerHTML = `<p class="status">${esc(msg)}</p>`;
    status.textContent = "";
    setBusy(false);
    return;
  }
  const payload = await res.json();
  if (seq !== renderSeq) return;
  const c = payload.cards;
  const name = payload.user.name;
  const periodLabel = payload.period === "all" ? "all time" : payload.period;
  const ctx = { periodLabel, owner: name, showOthers: payload.show_others !== false };

  const hero = { ...c.hero, ...ctx };
  // Never draw a partial current month: it reads as a collapse, not a trend.
  const now = new Date();
  if (payload.period === String(now.getFullYear())) hero.months = hero.months.slice(0, now.getMonth() || 1);
  const server = { ...c.server, ...ctx, owner: name };
  const genres = { ...c.genres, ...ctx, mineHours: c.hero.hours, allHours: c.server.hours };
  const films = { ...c.films, ...ctx, film_hours: c.hero.film_hours, hours: c.hero.hours };
  const allFilms = Object.assign([], c.all_films, { periodLabel, showOthers: ctx.showOthers });
  const allShows = Object.assign([], c.all_shows, { periodLabel, showOthers: ctx.showOthers, peopleTotal: c.server.people });
  const sitting = { ...c.sitting, ...ctx };
  const binge = { ...c.binge, ...ctx };
  const clock = { ...c.clock, ...ctx };
  const streak = { ...c.streak, ...ctx };
  const twin = { ...c.twin, ...ctx };
  const bookends = { ...c.bookends, ...ctx };
  const age = c.age ? { ...c.age, ...ctx, character: c.character } : null;
  const roundup = {
    ...ctx,
    name,
    hours: c.hero.hours,
    film_hours: c.hero.film_hours,
    days: c.roundup.days,
    films: c.roundup.films,
    shows: c.roundup.shows,
    episodes: c.roundup.episodes,
    days_watched: c.streak.days,
    streak: c.streak.longest,
    top: c.shows,
  };

  // The deck runs you -> your habits -> your taste -> everyone else -> the close.
  const html = [
    heroCard(hero, name, 1),
    filmsCard(films, 2),
    showsCard(films, 3),
    streakCard(streak, 4),
    clockCard(clock, 5),
    sittingCard(sitting, 6),
    bingeCard(binge, 7),
    genresCard(genres, 8),
    castCard({ ...c.cast, ...ctx }, 9),
    serverCard(server, 10),
    allFilmsCard(allFilms, 11),
    allShowsCard(allShows, 12),
    twinCard(twin, 13),
    bookendsCard(bookends, 14),
    ageCard(age, 15),
    roundupCard(roundup, 16),
  ].join("");

  const only = new URLSearchParams(location.search).get("only");
  const parts = html.split("</section>").filter(Boolean).map((p) => p + "</section>");
  document.getElementById("deck").innerHTML = only
    ? parts[Number(only) - 1] || parts[0]
    : html;
  scale();
  status.textContent = "";
  setBusy(false);
}

function scale() {
  document.querySelectorAll(".frame").forEach((f, i) => {
    f.style.setProperty("--i", i);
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
  if (document.getElementById("deck").dataset.ready !== "true") return;
  button.disabled = true;
  const name = document.getElementById("user").value || "pack";
  const period = document.getElementById("period").value || "";
  try {
    const zip = new JSZip();
    const frames = [...document.querySelectorAll(".frame")];
    for (let i = 0; i < frames.length; i++) {
      const card = frames[i].firstElementChild;
      const previous = card.style.transform;
      card.style.transform = "none";
      try {
        status.textContent = `rendering ${i + 1} / ${frames.length}`;
        const dataUrl = await htmlToImage.toPng(card, { width: 1080, height: 1350, pixelRatio: 2, cacheBust: false });
        zip.file(`jellywrap-${name}-${period}-${String(i + 1).padStart(2, "0")}.png`, dataUrl.split(",")[1], { base64: true });
      } finally {
        card.style.transform = previous;
      }
    }
    status.textContent = "zipping…";
    const blob = await zip.generateAsync({ type: "blob" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `jellywrap-${name}-${period}.zip`;
    a.click();
    URL.revokeObjectURL(url);
    status.textContent = "done";
  } catch (err) {
    status.textContent = "export failed";
  } finally {
    button.disabled = false;
  }
}

/* ---------- boot ---------- */
function canSeeAll(meta, name) {
  if (meta.can_see_others.includes("*")) return true;
  const allowed = meta.can_see_others.map((user) => user.toLowerCase());
  return allowed.includes(String(name).toLowerCase());
}

function fillUsers(meta, select, selected) {
  const visible = canSeeAll(meta, selected)
    ? meta.users
    : meta.users.filter((user) => user.name === selected);
  select.innerHTML = visible.map((u) => `<option value="${esc(u.name)}">${esc(u.name)}</option>`).join("");
  select.value = selected;
}

async function boot() {
  const params = new URLSearchParams(location.search);
  const meta = await (await fetch("/api/meta")).json();
  const userSelect = document.getElementById("user");
  const requested = params.get("user") || meta.default_user;
  const selected = meta.users.some((user) => user.name === requested) ? requested : meta.default_user;
  fillUsers(meta, userSelect, selected);

  const periodSelect = document.getElementById("period");
  periodSelect.innerHTML = meta.years.map((y) => `<option value="${y}">${y}</option>`).join("") + '<option value="all">All time</option>';

  if (params.get("period")) periodSelect.value = params.get("period");

  const run = () => {
    fillUsers(meta, userSelect, userSelect.value);
    render({ user: userSelect.value, period: periodSelect.value });
  };
  userSelect.addEventListener("change", run);
  periodSelect.addEventListener("change", run);
  document.getElementById("export").addEventListener("click", exportPack);
  addEventListener("resize", scale);
  await run();
}

boot();
