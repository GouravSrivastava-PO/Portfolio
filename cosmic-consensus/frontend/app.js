"use strict";
// Cosmic Consensus frontend. No framework, no build step. All text is inserted with textContent.

const S = sessionStorage;
let CFG = null;
let CURRENT = null; // last opened reading

// ------------------------------------------------------------------ tiny DOM helper
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid == null || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
const view = () => document.getElementById("view");
function render(...nodes) { view().replaceChildren(...nodes); window.scrollTo(0, 0); }
function errBox(msg) { return h("div", { class: "err", role: "alert" }, msg); }

// ------------------------------------------------------------------ auth (Cognito managed login, PKCE)
function b64url(bytes) { return btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); }
async function signIn(opts = {}) {
  const verifier = b64url(crypto.getRandomValues(new Uint8Array(32)));
  const challenge = b64url(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  const state = b64url(crypto.getRandomValues(new Uint8Array(16)));
  S.setItem("pkce", JSON.stringify({ verifier, state, after: opts.after || location.hash || "#/predictions" }));
  const q = new URLSearchParams({ response_type: "code", client_id: CFG.clientId, redirect_uri: location.origin + "/",
    scope: "openid email", code_challenge: challenge, code_challenge_method: "S256", state });
  if (opts.reauth) q.set("prompt", "login");
  location.assign(`${CFG.authDomain}/oauth2/authorize?${q}`);
}
async function tokenRequest(params) {
  const r = await fetch(`${CFG.authDomain}/oauth2/token`, { method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" }, body: new URLSearchParams(params) });
  if (!r.ok) throw new Error("Sign-in failed. Please try again.");
  const t = await r.json();
  S.setItem("tok", JSON.stringify({ access: t.access_token, refresh: t.refresh_token || JSON.parse(S.getItem("tok") || "{}").refresh,
    exp: Date.now() + (t.expires_in - 60) * 1000 }));
}
async function handleCallback() {
  const q = new URLSearchParams(location.search);
  if (!q.has("code")) return null;
  const saved = JSON.parse(S.getItem("pkce") || "null");
  history.replaceState(null, "", "/");
  if (!saved || saved.state !== q.get("state")) throw new Error("Sign-in state did not match. Please sign in again.");
  S.removeItem("pkce");
  await tokenRequest({ grant_type: "authorization_code", client_id: CFG.clientId, code: q.get("code"),
    redirect_uri: location.origin + "/", code_verifier: saved.verifier });
  return saved.after;
}
async function accessToken() {
  const t = JSON.parse(S.getItem("tok") || "null");
  if (!t) return null;
  if (Date.now() < t.exp) return t.access;
  if (!t.refresh) return null;
  try { await tokenRequest({ grant_type: "refresh_token", client_id: CFG.clientId, refresh_token: t.refresh }); }
  catch { S.removeItem("tok"); return null; }
  return JSON.parse(S.getItem("tok")).access;
}
function signOut() {
  S.clear();
  const q = new URLSearchParams({ client_id: CFG.clientId, logout_uri: location.origin + "/" });
  location.assign(`${CFG.authDomain}/logout?${q}`);
}

// ------------------------------------------------------------------ API
async function api(method, path, body) {
  const tok = await accessToken();
  if (!tok) { await signIn(); throw new Error("Redirecting to sign-in…"); }
  const r = await fetch(path, { method, headers: { authorization: `Bearer ${tok}`, ...(body ? { "content-type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined });
  const data = await r.json().catch(() => ({}));
  if (r.status === 401 && !(data.detail && data.detail.reauth)) { S.removeItem("tok"); await signIn(); }
  if (!r.ok) {
    const e = new Error(data.error || `Request failed (${r.status})`);
    e.status = r.status; e.detail = data.detail; throw e;
  }
  return data;
}
function errorText(e) {
  if (Array.isArray(e.detail)) return e.message + ": " + e.detail.map(d => `${d.field}: ${d.message}`).join("; ");
  return e.message;
}

// ------------------------------------------------------------------ cities (offline GeoNames list)
let CITIES = null;
async function cities() {
  if (!CITIES) CITIES = (await (await fetch("/cities.json")).json()).rows;
  return CITIES;
}
function fold(s) { return s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }

function fmtOffset(min) {
  const s = min < 0 ? "-" : "+"; const a = Math.abs(min);
  return `UTC${s}${String(Math.floor(a / 60)).padStart(2, "0")}:${String(a % 60).padStart(2, "0")}`;
}

// ------------------------------------------------------------------ screens
async function profileScreen() {
  let p = null;
  try { p = await api("GET", "/api/profile"); } catch (e) { if (e.status !== 404) return render(errBox(errorText(e))); }
  const zones = (Intl.supportedValuesOf ? Intl.supportedValuesOf("timeZone") : []);
  const f = {
    date: h("input", { type: "date", required: true, min: "1800-01-01", max: new Date().toISOString().slice(0, 10), value: p?.birth_date || "" }),
    time: h("input", { type: "time", step: "60", required: true, value: (p?.birth_time || "").slice(0, 5) }),
    acc: h("select", {}, ...[["exact", "Exact (birth certificate)"], ["approx_15m", "Within 15 minutes"], ["approx_1h", "Within an hour"], ["unknown", "Unknown"]]
      .map(([v, t]) => h("option", { value: v, selected: p?.time_accuracy === v }, t))),
    search: h("input", { type: "search", placeholder: "Type a city name", autocomplete: "off", value: p?.place || "" }),
    lat: h("input", { type: "number", step: "0.0001", min: "-90", max: "90", required: true, value: p?.lat ?? "" }),
    lon: h("input", { type: "number", step: "0.0001", min: "-180", max: "180", required: true, value: p?.lon ?? "" }),
    zone: h("input", { list: "zones", required: true, value: p?.zone || "", autocomplete: "off" }),
    name: h("input", { type: "text", maxlength: "100", autocomplete: "name", value: p?.full_name || "" }),
  };
  let place = p?.place || "";
  const results = h("ul", { class: "results", hidden: true });
  const resolved = h("div", { class: "muted small" });
  const msg = h("div");
  const confirm = h("input", { type: "checkbox", id: "confirm", class: "check" });
  let offset = null;

  let timer = null;
  f.search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const q = fold(f.search.value.trim());
      if (q.length < 2) { results.hidden = true; return; }
      const rows = (await cities()).filter(r => fold(r[0]).startsWith(q)).slice(0, 12);
      results.replaceChildren(...rows.map(r => h("li", {}, h("button", { type: "button", onclick: () => {
        place = `${r[0]}, ${r[1]}`; f.search.value = place; f.lat.value = r[2]; f.lon.value = r[3]; f.zone.value = r[4];
        results.hidden = true; offset = null; confirm.checked = false; resolved.textContent = "";
      } }, `${r[0]}, ${r[1]} · ${r[4]}`))));
      results.hidden = rows.length === 0;
    }, 150);
  });
  for (const el of [f.date, f.time, f.zone]) el.addEventListener("change", () => { offset = null; confirm.checked = false; resolved.textContent = ""; });

  async function check() {
    msg.replaceChildren();
    if (!f.date.value || !f.time.value || !f.zone.value) { msg.append(errBox("Enter date, time and time zone first.")); return false; }
    try {
      const r = await api("POST", "/api/resolve-time", { birth_date: f.date.value, birth_time: f.time.value + ":00", zone: f.zone.value });
      offset = r.utc_offset_minutes;
      resolved.textContent = `${f.zone.value} (${r.zone_abbrev}) was ${fmtOffset(offset)} at that moment, so the birth time is ${r.utc.replace("T", " ").slice(0, 16)} UTC.`;
      return true;
    } catch (e) { msg.append(errBox(errorText(e))); return false; }
  }

  async function save(ev) {
    ev.preventDefault();
    msg.replaceChildren();
    if (offset === null && !(await check())) return;
    if (!confirm.checked) { msg.append(errBox("Please confirm the time zone and UTC offset shown above.")); return; }
    const btn = ev.submitter; btn.disabled = true;
    try {
      const body = { birth_date: f.date.value, birth_time: f.time.value + ":00", time_accuracy: f.acc.value,
        place: place || f.search.value.trim() || `${f.lat.value}, ${f.lon.value}`, lat: +f.lat.value, lon: +f.lon.value,
        zone: f.zone.value, full_name: f.name.value.trim() || null, confirmed_offset_minutes: offset };
      const r = await api("PUT", "/api/profile", body);
      msg.append(h("div", { class: "ok" }, `Saved as version ${r.version}.`), h("a", { href: "#/generate", class: "btn" }, "Generate a reading"));
    } catch (e) { msg.append(errBox(errorText(e))); }
    finally { btn.disabled = false; }
  }

  render(
    h("h1", {}, "My Birth Profile"),
    p ? h("p", { class: "muted small" }, `Version ${p.version}, last saved ${p.updated_at.slice(0, 10)}. Every edit creates a new version.`) : h("p", { class: "muted" }, "Enter your birth details. They are encrypted and only you can read them."),
    h("form", { class: "card", onsubmit: save },
      h("div", { class: "row" }, h("div", {}, h("label", {}, "Birth date"), f.date), h("div", {}, h("label", {}, "Birth time (local clock)"), f.time)),
      h("label", {}, "How accurate is the time?"), f.acc,
      h("label", {}, "Birth place"), f.search, results,
      h("p", { class: "muted small" }, "Pick a city, or type coordinates and a time zone below."),
      h("div", { class: "row" }, h("div", {}, h("label", {}, "Latitude"), f.lat), h("div", {}, h("label", {}, "Longitude"), f.lon)),
      h("label", {}, "Time zone (IANA)"), f.zone, h("datalist", { id: "zones" }, ...zones.map(z => h("option", { value: z }))),
      h("label", {}, "Full birth name (optional, for numerology)"), f.name,
      h("div", { class: "actions" }, h("button", { type: "button", class: "secondary", onclick: check }, "Check time zone")),
      resolved,
      h("label", { for: "confirm", class: "checkrow" }, confirm, "The time zone and offset above are correct"),
      h("div", { class: "actions" }, h("button", { type: "submit" }, "Save profile")),
      msg),
    dataCard());
}

function dataCard() {
  const msg = h("div");
  return h("section", { class: "card" }, h("h2", {}, "Your data"),
    h("p", { class: "small muted" }, "Download everything stored about you, or delete your account and all data permanently."),
    h("div", { class: "actions" },
      h("button", { class: "secondary", onclick: async () => {
        try {
          const data = await api("GET", "/api/export");
          const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
          h("a", { href: url, download: "cosmic-consensus-export.json" }).click();
          setTimeout(() => URL.revokeObjectURL(url), 5000);
        } catch (e) { msg.replaceChildren(errBox(errorText(e))); }
      } }, "Export my data (JSON)"),
      h("button", { class: "danger", onclick: () => deleteAccount(msg) }, "Delete account")),
    msg);
}

async function deleteAccount(msg) {
  if (!confirm("Delete your account, profile and every reading permanently? This cannot be undone.")) return;
  try {
    await api("DELETE", "/api/account");
    S.clear(); render(h("h1", {}, "Account deleted"), h("p", {}, "Your profile, readings and sign-in have been removed."));
  } catch (e) {
    if (e.detail && e.detail.reauth) { S.setItem("pendingDelete", "1"); await signIn({ reauth: true, after: "#/delete" }); }
    else msg.replaceChildren(errBox(errorText(e)));
  }
}

function generateScreen() {
  const mode = h("select", {}, h("option", { value: "strict" }, "Strict: every applicable system must agree"),
    h("option", { value: "majority" }, "Majority: all but one, at least three"));
  const months = h("select", {}, ...[12, 24, 36].map(m => h("option", { value: m, selected: m === 24 }, `${m} months`)));
  const msg = h("div");
  render(h("h1", {}, "Generate Reading"),
    h("div", { class: "card" },
      h("p", {}, "Vedic, KP, Western and Numerology are calculated independently from your saved profile. A prediction appears only where they agree on the same theme, direction and time window."),
      h("label", {}, "Agreement rule"), mode, h("label", {}, "Look ahead"), months,
      h("div", { class: "actions" }, h("button", { onclick: async (ev) => {
        ev.target.disabled = true; msg.replaceChildren(h("p", { class: "muted" }, "Calculating…"));
        try {
          const r = await api("POST", "/api/readings", { consensus_mode: mode.value, horizon_months: +months.value });
          CURRENT = { id: r.id, reading: r.reading, created_at: r.reading.calculated_at };
          location.hash = `#/predictions/${r.id}`;
        } catch (e) {
          msg.replaceChildren(errBox(errorText(e)));
          if (e.status === 409) msg.append(h("a", { href: "#/profile" }, "Go to your birth profile"));
        } finally { ev.target.disabled = false; }
      } }, "Generate reading")), msg));
}

async function predictionsScreen(id) {
  let r = CURRENT && (!id || CURRENT.id === id) ? CURRENT : null;
  try {
    if (!r) {
      if (!id) {
        const list = (await api("GET", "/api/readings")).readings;
        if (!list.length) return render(h("h1", {}, "Consensus Predictions"), h("div", { class: "card" }, h("p", {}, "No readings yet."),
          h("a", { href: "#/profile" }, "Set up your birth profile"), " then ", h("a", { href: "#/generate" }, "generate a reading"), "."));
        id = list[0].id;
      }
      r = await api("GET", `/api/readings/${id}`);
      CURRENT = r;
    }
  } catch (e) { return render(errBox(errorText(e))); }
  const rd = r.reading;
  const domains = rd.consensus.domains.map(d => h("section", { class: "card" },
    h("h2", {}, d.label),
    h("p", { class: "small muted" }, `Applicable: ${d.applicable_systems.map(sysName).join(", ")}` +
      (Object.keys(d.not_applicable).length ? ` · Not applicable: ${Object.keys(d.not_applicable).map(sysName).join(", ")}` : "")),
    d.predictions.length ? d.predictions.map(predView) :
      h("div", {}, h("p", {}, h("strong", {}, d.no_consensus)),
        h("details", {}, h("summary", {}, "Why no consensus"), h("ul", { class: "facts" }, ...(d.why || []).map(w => h("li", {}, w)))))));
  render(h("h1", {}, "Consensus Predictions"),
    h("p", { class: "muted small" }, `Calculated ${rd.calculated_at.replace("T", " ").slice(0, 16)} UTC for ${rd.window.start} to ${rd.window.end} · profile v${rd.profile_version} · engine ${rd.engine_version} · ${rd.consensus.mode} mode`),
    h("div", { class: "card small" }, rd.disclaimer),
    ...domains, chartDetails(rd));
}

function sysName(s) { return { vedic: "Vedic", kp: "KP", western: "Western", numerology: "Numerology" }[s] || s; }

function predView(p) {
  return h("div", { class: "pred" },
    h("span", { class: `badge ${p.direction}` }, p.direction), " ",
    h("strong", {}, `${p.window.start} to ${p.window.end}`),
    h("div", { class: "meta" }, h("span", {}, `Systems: ${p.systems.map(sysName).join(", ")}`),
      h("span", {}, `Agreement ${Math.round(p.agreement_score * 100)}%`), h("span", {}, `Mean strength ${p.mean_strength}/3`)),
    Object.keys(p.excluded_systems).length ? h("p", { class: "small muted" }, Object.entries(p.excluded_systems).map(([k, v]) => `${sysName(k)} excluded: ${v}`).join("; ")) : null,
    h("details", {}, h("summary", {}, "Reasoning"),
      h("ul", { class: "facts" }, ...p.evidence.map(e => h("li", {}, `${e.facts} [${e.rule_id}, ${e.start} to ${e.end}]`, e.source ? h("div", { class: "muted" }, `Source: ${e.source}`) : null)))));
}

function chartDetails(rd) {
  const s = rd.systems;
  const v = s.vedic.chart, k = s.kp.chart, w = s.western.chart, n = s.numerology.chart;
  const table = (head, rows) => h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ...head.map(x => h("th", {}, x)))),
    h("tbody", {}, ...rows.map(r => h("tr", {}, ...r.map(c => h("td", {}, c ?? "")))))));
  const dms = d => { const a = Math.floor(d), m = Math.floor((d - a) * 60), s2 = Math.round(((d - a) * 60 - m) * 60); return `${a}°${String(m).padStart(2, "0")}′${String(s2).padStart(2, "0")}″`; };
  return h("section", { class: "card" }, h("h2", {}, "Chart details"),
    h("details", {}, h("summary", {}, "Vedic"),
      h("p", {}, `Lagna ${v.lagna.sign} ${dms(v.lagna.deg)} · Rashi ${v.rashi} · Nakshatra ${v.nakshatra.name} pada ${v.nakshatra.pada} · Ayanamsa ${v.ayanamsa.name} ${v.ayanamsa.value.toFixed(4)}°`),
      h("p", {}, `Mahadasha ${v.dasha.mahadasha?.lord} (${v.dasha.mahadasha?.start} to ${v.dasha.mahadasha?.end}) · Antardasha ${v.dasha.antardasha?.lord} (to ${v.dasha.antardasha?.end})`),
      table(["Graha", "Sign", "Deg", "House", "Nakshatra", "Dignity", "D9", "D10"], Object.entries(v.planets).map(([g, p]) => [g + (p.retrograde ? " ℞" : ""), p.sign_name, dms(p.deg), p.house, `${p.nakshatra} ${p.pada}`, p.dignity, p.d9, p.d10])),
      h("p", {}, "Yogas: " + (v.yogas.length ? v.yogas.map(y => `${y.name} (${y.facts})`).join("; ") : "none from the documented set"))),
    h("details", {}, h("summary", {}, "KP"),
      table(["Cusp", "Sign", "Deg", "Star", "Sub", "Sub-sub"], k.cusps.map(c => [c.house + (c.borderline ? " ⚠" : ""), c.sign, dms(c.deg), c.star_lord, c.sub_lord, c.sub_sub_lord])),
      table(["Planet", "House", "Star", "Sub", "Signifies (A/B/C/D)"], Object.entries(k.planets).map(([g, p]) => [g, p.house, p.star_lord, p.sub_lord,
        Object.values(k.significators[g]).map(x => x.join(",") || "–").join(" / ")])),
      h("p", { class: "small" }, "Ruling planets now: " + Object.entries(k.ruling_planets).map(([a, b]) => `${a.replace(/_/g, " ")} ${b}`).join(", "))),
    h("details", {}, h("summary", {}, "Western"),
      table(["Point", "Sign", "Deg", "House"], Object.entries(w.points).map(([g, p]) => [g + (p.retrograde ? " ℞" : ""), p.sign, dms(p.deg), p.house])),
      h("p", { class: "small" }, "Aspects: " + w.aspects.map(a => `${a.a} ${a.aspect} ${a.b} (${a.orb}°)`).join("; "))),
    h("details", {}, h("summary", {}, "Numerology"),
      h("p", {}, `Life Path ${n.life_path} · Expression ${n.expression ?? "–"} · Soul Urge ${n.soul_urge ?? "–"} · Personal Years: ` +
        Object.entries(n.personal_years).map(([y, x]) => `${y}: ${x}`).join(", "))),
    h("p", { class: "small muted" }, `Ephemeris: ${v.ephemeris}. Rules: ` + Object.entries(rd.rules_versions).map(([a, b]) => `${sysName(a)} v${b}`).join(", ")));
}

async function historyScreen() {
  let list;
  try { list = (await api("GET", "/api/readings")).readings; } catch (e) { return render(errBox(errorText(e))); }
  render(h("h1", {}, "History"),
    h("div", { class: "card hist" }, list.length ? list.map(r => h("a", { href: `#/predictions/${r.id}` },
      h("strong", {}, r.created_at.replace("T", " ").slice(0, 16) + " UTC"),
      h("div", { class: "small muted" }, `Profile v${r.profile_version} · ` +
        Object.entries(r.summary).map(([d, c]) => `${d}: ${c}`).join(", ")))) : h("p", {}, "No readings yet.")));
}

// ------------------------------------------------------------------ router
async function route() {
  const [, name = "predictions", arg] = (location.hash || "#/predictions").split("/");
  document.querySelectorAll("#tabs a").forEach(a => a.classList.toggle("on", a.dataset.tab === name));
  if (!(await accessToken())) {
    return render(h("div", { class: "card" }, h("h1", {}, "Cosmic Consensus"),
      h("p", {}, "Vedic, KP, Western and Numerology readings, shown only where all the systems agree."),
      h("p", { class: "muted small" }, "Sign-in is by invitation."),
      h("button", { onclick: () => signIn() }, "Sign in")));
  }
  document.getElementById("tabs").hidden = false;
  document.getElementById("signout").hidden = false;
  if (name === "profile") return profileScreen();
  if (name === "generate") return generateScreen();
  if (name === "history") return historyScreen();
  if (name === "delete" && S.getItem("pendingDelete")) { S.removeItem("pendingDelete"); await profileScreen(); return deleteAccount(view().querySelector("section.card:last-child div:last-child") || h("div")); }
  return predictionsScreen(arg);
}

(async function main() {
  try {
    CFG = await (await fetch("/config.json")).json();
    document.getElementById("signout").addEventListener("click", signOut);
    const after = await handleCallback();
    if (after) location.hash = after;
    window.addEventListener("hashchange", route);
    await route();
  } catch (e) { render(errBox(e.message || String(e))); }
})();
