(() => {
"use strict";
async function fetchJSONRetry(url, options) {
  const delays = [1000, 3000];
  let status = 0;
  for (let attempt = 0; attempt <= delays.length; attempt++) {
    const controller = new AbortController();
    let timer;
    status = 0;
    try {
      const timeout = new Promise((_, reject) => {
        timer = setTimeout(() => { controller.abort(); reject(new Error("timeout")); }, 20000);
      });
      const load = (async () => {
        const r = await fetch(url, Object.assign({}, options || {}, { signal: controller.signal }));
        status = r.status;
        if (!r.ok) throw new Error("HTTP " + r.status);
        return await r.json();
      })();
      return await Promise.race([load, timeout]);
    } catch (err) {
      if (status === 404 || attempt === delays.length) break;
    } finally {
      clearTimeout(timer);
    }
    await new Promise(resolve => setTimeout(resolve, delays[attempt]));
  }
  const error = new Error("Gagal memuat. Periksa koneksi.");
  error.status = status;
  throw error;
}
function showLoadError(el, retry) {
  if (!el) return;
  const wrap = document.createElement("span");
  wrap.className = "data-load-error";
  wrap.setAttribute("role", "alert");
  wrap.appendChild(document.createTextNode("Gagal memuat. Periksa koneksi. "));
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "data-load-retry";
  btn.textContent = "Coba lagi";
  btn.style.cssText = "display:inline-flex;align-items:center;justify-content:center;min-height:32px;padding:4px 10px;margin:2px 4px;border:1px solid currentColor;border-radius:8px;background:transparent;color:inherit;font:inherit;font-size:13px;font-weight:600;line-height:1.4;cursor:pointer;vertical-align:middle;";
  btn.addEventListener("click", function (e) {
    e.preventDefault();
    e.stopPropagation();
    if (btn.disabled) return;
    btn.disabled = true;
    el.textContent = "Memuat…";
    retry();
  });
  btn.addEventListener("keydown", function (e) { e.stopPropagation(); });
  wrap.appendChild(btn);
  el.replaceChildren(wrap);
}

const S = window.SITE || {}, R = S.root || "";
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = n => Number(n || 0).toLocaleString("id-ID");
const cache = new Map();
function get(u) {
  if (!cache.has(u)) {
    const p = fetchJSONRetry(R + u + "?v=" + encodeURIComponent(S.v || ""), {cache: "no-cache"}).catch(e => { if (cache.get(u) === p) cache.delete(u); throw e; });
    cache.set(u, p);
  }
  return cache.get(u);
}

const STOP_NAME = new Set("Setelah Sebelum Ketika Karena Namun Tetapi Tapi Dan Yang Dia Aku Saya Mereka Kita Ini Itu Jika Kalau Untuk Dengan Dari Pada Dalam Sebagai Alpha Omega Beta Modern Sinopsis Cerita Novel Bab Tamat Penulis Judul Bos Tuan Nyonya Nona Kakak Adik Ibu Ayah Paman Bibi Putri Pangeran Kemudian Lalu Akhirnya Bahkan Meskipun Walaupun Sehingga Agar Supaya Apakah Mengapa Kenapa Bagaimana Siapa Saat Hari Malam Shura Field Sistem Transmigrasi Quick Wear CEO VIP GL ABO The And For With From This That When After Before Satu Dua Tiga Semua Setiap Banyak Sangat Lebih Paling Tidak Bukan Belum Sudah Akan Bisa Dapat Harus Masih Juga Hanya Orang Wanita Pria Gadis Anak Keluarga Rumah Dunia Hidup Cinta Pertama Kedua Ketiga Lain Lainnya Sendiri Bersama Antara".split(" "));
const ID_STOP = new Set("yang dan di ke dari untuk dengan pada adalah itu ini atau juga tidak akan sudah karena dalam sebagai oleh ada saya kamu dia mereka kita kami aku para saat setelah sebelum lebih sangat bisa dapat hanya masih telah belum seperti agar supaya kalau jika maka tetapi tapi namun bahwa tentang antara sampai hingga ketika waktu hari orang seorang sebuah jadi lagi pun lah kah si sang serta maupun ataupun bagi terhadap mengenai secara".split(" "));

function fold(s) {
  return String(s || "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
}
function idTokens(text) {
  return (fold(text).match(/[a-z]+/g) || []).filter(w => w.length > 3 && !ID_STOP.has(w));
}
function extractNames(text) {
  const out = [], seen = new Set();
  const re = /\b[A-Z][A-Za-z'\u2019-]{1,20}(?:\s+[A-Z][A-Za-z'\u2019-]{1,20}){1,2}\b/g;
  let m;
  while ((m = re.exec(String(text || "")))) {
    let parts = m[0].split(/\s+/);
    while (parts.length && STOP_NAME.has(parts[0])) parts.shift();
    while (parts.length && STOP_NAME.has(parts[parts.length - 1])) parts.pop();
    if (parts.length < 2 || parts.some(p => STOP_NAME.has(p))) continue;
    const name = parts.join(" ");
    const key = fold(name);
    if (!seen.has(key)) { seen.add(key); out.push(name); }
  }
  return out;
}
function han(s) { return (String(s || "").match(/[\u3400-\u9fff]/g) || []).join(""); }
function authorMatch(a, b) {
  if (!a || !b) return false;
  const ha = han(a), hb = han(b);
  if (ha && hb && ha === hb) return true;
  const la = fold(a).replace(/\([^)]*\)/g, " ").replace(/[^a-z]+/g, "");
  const lb = fold(b).replace(/\([^)]*\)/g, " ").replace(/[^a-z]+/g, "");
  return !!(la && lb && la.length >= 3 && la === lb);
}
function cjkRatio(text) {
  const c = (String(text).match(/[\u3400-\u9fff]/g) || []).length;
  const l = (String(text).match(/[A-Za-z]/g) || []).length;
  return c > 8 && c >= l;
}
function parseJJ(value) {
  const raw = String(value || "").trim();
  if (!raw) return null;
  if (/^\d{4,}$/.test(raw)) return raw.replace(/^0+(?=\d)/, "");
  const m = raw.match(/(?:https?:\/\/)?(?:[\w-]+\.)*jjwxc\.net\/([^\s<>"']*)/i);
  if (!m) return null;
  try {
    const u = new URL("https://www.jjwxc.net/" + m[1].replace(/&amp;/g, "&"));
    const p = u.pathname.match(/^\/book2?\/(\d+)(?:\/|$)/i);
    if (p) return p[1].replace(/^0+(?=\d)/, "");
    const q = u.searchParams.get("novelid") || u.searchParams.get("novelID");
    if (q && /^\d+$/.test(q)) return q.replace(/^0+(?=\d)/, "");
  } catch (e) {}
  return null;
}
function looksLikeLink(text) {
  const t = String(text || "").trim();
  if (/^\d{4,}$/.test(t)) return true;
  if (/jjwxc\.net/i.test(t) && t.length < 400) return true;
  return false;
}

let INDEX = null;
async function loadIndex() {
  if (INDEX) return INDEX;
  const [meta, terms] = await Promise.all([get("data/cek52/meta.json"), get("data/cek52/terms.json")]);
  const post = new Map();
  for (let i = 0; i < terms.v.length; i++) {
    const deltas = terms.p[i] || [];
    const ids = new Array(deltas.length);
    let prev = 0;
    for (let k = 0; k < deltas.length; k++) { prev += deltas[k]; ids[k] = prev; }
    post.set(terms.v[i], ids);
  }
  const nameIndex = new Map();
  meta.nm.forEach((arr, i) => {
    for (const n of arr || []) {
      const key = fold(n);
      if (!nameIndex.has(key)) nameIndex.set(key, []);
      nameIndex.get(key).push(i);
    }
  });
  INDEX = {meta, post, nameIndex, n: meta.n};
  return INDEX;
}

async function loadJJ(id) {
  const [manifest, index, authors] = await Promise.all([get("data/manifest.json"), get("data/book-index.json"), get("data/authors.json")]);
  const chunk = index[id];
  if (chunk === undefined) return null;
  const books = await get(manifest.chunks[chunk]);
  const b = books.find(x => String(x[0]) === String(id));
  if (!b) return null;
  let d = {};
  d = (await get("data/detail/" + String(b[14]).padStart(4, "0") + ".json"))[id] || {};
  const author = d.a || (authors[b[3]] ? (authors[b[3]][5] || authors[b[3]][1]) : "");
  const titleId = b[2] && !/[\u3400-\u9fff]/.test(b[2]) ? b[2] : "";
  return {id, titleId, titleZh: b[1] || "", author, synId: d.i || "", synZh: d.z || ""};
}

const synCache = new Map();
async function snippet(i) {
  const shard = Math.floor(i / 400);
  const key = String(shard).padStart(2, "0");
  if (!synCache.has(key)) {
    const p = get("data/cek52/syn/" + key + ".json").catch(e => { if (synCache.get(key) === p) synCache.delete(key); throw e; });
    synCache.set(key, p);
  }
  const data = await synCache.get(key);
  return (data.t && data.t[i - data.s]) || "";
}

function highlight(text, terms) {
  let html = esc(text);
  const uniq = [...new Set(terms.filter(t => t && String(t).length >= 3))].sort((a, b) => b.length - a.length).slice(0, 16);
  for (const t of uniq) {
    const safe = String(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    try { html = html.replace(new RegExp(safe, "gi"), m => "<mark>" + m + "</mark>"); } catch (e) {}
  }
  return html;
}

function bigrams(s) {
  const out = [];
  for (let i = 0; i < s.length - 1; i++) out.push(s.slice(i, i + 2));
  return out;
}

async function search(query, authorOpt) {
  const idx = await loadIndex();
  const n = idx.n;
  const scores = new Float64Array(n);
  const nameHits = Array.from({length: n}, () => []);
  const authorHits = new Uint8Array(n);
  const qNames = extractNames(query);
  const tokens = [...new Set(idTokens(query))];
  const mandarin = cjkRatio(query);

  for (const tok of tokens) {
    const ids = idx.post.get(tok);
    if (!ids || !ids.length) continue;
    const idf = Math.log((n + 1) / (ids.length + 1)) + 1;
    const w = ids.length > 900 ? idf * 0.2 : idf;
    for (const i of ids) scores[i] += w;
  }

  for (const name of qNames) {
    const key = fold(name);
    const ids = idx.nameIndex.get(key) || [];
    const boost = ids.length <= 2 ? 16 : ids.length <= 6 ? 10 : 4;
    for (const i of ids) {
      scores[i] += boost;
      if (!nameHits[i].includes(name)) nameHits[i].push(name);
    }
    const parts = key.split(" ");
    if (parts.length >= 2) {
      const lists = parts.map(p => idx.post.get(p)).filter(Boolean);
      if (lists.length === parts.length) {
        const sets = lists.map(a => new Set(a));
        for (const i of lists[0]) {
          if (sets.every(s => s.has(i)) && !nameHits[i].includes(name)) {
            scores[i] += boost * 0.65;
            nameHits[i].push(name);
          }
        }
      }
    }
  }

  if (authorOpt) {
    for (let i = 0; i < n; i++) {
      if (authorMatch(authorOpt, idx.meta.b[i][2])) {
        scores[i] += 7;
        authorHits[i] = 1;
      }
    }
  }

  if (mandarin) {
    let zh = [];
    try { zh = await get("data/cek52/zh.json"); } catch (e) { zh = []; }
    const qh = han(query);
    const qb = [...new Set(bigrams(qh))];
    const tris = new Set();
    for (let i = 0; i < qh.length - 2; i++) tris.add(qh.slice(i, i + 3));
    for (let i = 0; i < n; i++) {
      const title = han(idx.meta.b[i][1]);
      const hay = title + (zh[i] || "") + han(idx.meta.b[i][2]);
      if (!hay) continue;
      let hit = 0, tri = 0;
      for (const bg of qb) if (hay.includes(bg)) hit++;
      for (const tg of tris) if (hay.includes(tg)) tri++;
      if (hit) scores[i] += Math.min(hit, 40) * 0.28 + Math.min(tri, 30) * 0.7;
      if (title.length >= 2 && qh.includes(title)) scores[i] += 12;
    }
  } else {
    const qt = fold(query).replace(/[^a-z0-9]+/g, " ").trim();
    if (qt.length >= 6 && qt.length <= 90 && !query.includes("\n")) {
      for (let i = 0; i < n; i++) {
        const t = fold(idx.meta.b[i][0]).replace(/[^a-z0-9]+/g, " ").trim();
        if (t && (t === qt || (qt.length > 12 && (t.includes(qt) || qt.includes(t))))) scores[i] += 12;
      }
    }
  }

  const ranked = [];
  for (let i = 0; i < n; i++) if (scores[i] > 0) ranked.push(i);
  ranked.sort((a, b) => scores[b] - scores[a]);
  const top = ranked.slice(0, 8);
  const best = top.length ? scores[top[0]] : 0;
  const second = top.length > 1 ? scores[top[1]] : 0;
  const bestNames = top.length ? nameHits[top[0]] : [];
  const bestAuthor = top.length ? !!authorHits[top[0]] : false;

  const ratio = second > 0 ? best / second : (best > 0 ? 99 : 0);
  let level = "none";
  if (bestNames.length >= 2 && ratio >= 1.12) level = "high";
  else if (bestNames.length >= 1 && ratio >= 1.35) level = "high";
  else if (bestAuthor && bestNames.length >= 1 && ratio >= 1.15) level = "high";
  else if (ratio >= 1.8 && best >= 24 && bestNames.length >= 1) level = "high";
  else if (ratio >= 2.2 && best >= 40) level = "high";
  else if (bestNames.length >= 1 || ratio >= 1.45) level = "maybe";

  const cards = [];
  for (const i of top) {
    if (scores[i] < Math.max(5, best * 0.32)) continue;
    const b = idx.meta.b[i];
    const syn = await snippet(i);
    const synFold = fold(syn + " " + b[0] + " " + b[1]);
    const matchedTokens = tokens.filter(t => synFold.includes(t)).slice(0, 12);
    cards.push({
      i, score: scores[i], title: b[0], zh: b[1], author: b[2],
      url: /^https?:/i.test(b[3]) ? b[3] : "https://www.52shuku.net/gl/" + String(b[3]).replace(/\.html$/, "_2.html"),
      pages: b[4], syn, names: nameHits[i], authorSame: !!authorHits[i],
      tokens: matchedTokens
    });
  }
  if (!cards.length) level = "none";
  return {level, cards, qNames, best};
}

function verdictHTML(level) {
  if (level === "high") return '<div class="cek-verdict high"><b>Kemungkinan besar sudah ada di 52shuku</b><span>Ada kandidat dengan nama tokoh, penulis, atau sinopsis yang sangat mirip.</span></div>';
  if (level === "maybe") return '<div class="cek-verdict maybe"><b>Ada beberapa kandidat mirip — cek sinopsisnya</b><span>Kemiripannya belum cukup kuat untuk dipastikan. Bandingkan nama tokoh dan alur ceritanya.</span></div>';
  return '<div class="cek-verdict none"><b>Belum ditemukan cerita yang cocok di 52shuku</b><span>Tidak ada kandidat yang cukup mirip berdasarkan sinopsis, nama tokoh, dan penulis.</span></div>';
}

function cardHTML(c) {
  const badges = [];
  if (c.authorSame) badges.push('<span class="cek-badge author">Penulis sama</span>');
  if (c.names.length) badges.push('<span class="cek-badge name">Nama tokoh cocok: ' + esc(c.names.slice(0, 3).join(", ")) + '</span>');
  if (c.tokens.length >= 3 || c.score >= 18) badges.push('<span class="cek-badge syn">Sinopsis mirip</span>');
  const terms = [...c.names, ...c.tokens];
  return '<article class="cek-card">' +
    '<div class="cek-badges">' + badges.join("") + '</div>' +
    '<h3>' + esc(c.title) + '</h3>' +
    '<p class="cek-zh" lang="zh">' + esc(c.zh) + '</p>' +
    '<p class="cek-meta">Penulis: ' + esc(c.author) + (c.pages ? ' · ' + fmt(c.pages) + ' halaman' : '') + '</p>' +
    (c.syn ? '<p class="cek-syn">' + highlight(c.syn, terms) + '</p>' : '') +
    window.twoItemActions(c.url) +
    '</article>';
}

async function run() {
  const textEl = $("cek-text"), authorEl = $("cek-author"), status = $("cek-status"), out = $("cek-results");
  const raw = textEl.value.trim();
  if (!raw) { status.textContent = "Tempel sinopsis, tautan JJWXC, atau ID novel dulu."; out.innerHTML = ""; return; }
  status.textContent = "Mencari di 52shuku…";
  out.innerHTML = "";
  const t0 = performance.now();
  try {
    let query = raw;
    let author = authorEl.value.trim();
    let source = "";
    const jj = looksLikeLink(raw) ? parseJJ(raw) : null;
    if (jj) {
      const novel = await loadJJ(jj);
      if (!novel) {
        status.textContent = "Novel JJWXC " + jj + " tidak ada di katalog rak ini. Tempel sinopsisnya langsung.";
        return;
      }
      query = [novel.titleId, novel.titleZh, novel.synId || novel.synZh].filter(Boolean).join("\n");
      if (!author) author = novel.author || "";
      if (author && !authorEl.value.trim()) authorEl.value = author;
      source = '<div class="cek-source"><b>' + esc(novel.titleId || novel.titleZh) + '</b>' +
        (novel.titleZh ? ' <span lang="zh">' + esc(novel.titleZh) + '</span>' : '') +
        '<span> · ' + esc(novel.author || "Penulis tidak tercatat") + ' · ID ' + esc(jj) + '</span></div>';
      if (novel.synId) source += '<details class="cek-loaded"><summary>Sinopsis yang dipakai</summary><p>' + esc(novel.synId.slice(0, 900)) + '</p></details>';
    }
    const res = await search(query, author);
    const ms = Math.round(performance.now() - t0);
    status.textContent = "Selesai dalam " + fmt(ms) + " md · " + fmt((await loadIndex()).n) + " novel 52shuku diperiksa.";
    out.innerHTML = source + verdictHTML(res.level) + (res.level !== 'none' && res.cards.length ? '<div class="cek-list">' + res.cards.map(cardHTML).join("") + '</div>' : "");
    out.dataset.level = res.level;
  } catch (e) {
    showLoadError(status, run);
  }
}

function clearAll() {
  $("cek-text").value = "";
  $("cek-author").value = "";
  $("cek-status").textContent = "";
  $("cek-results").innerHTML = "";
  $("cek-text").focus();
}

$("cek-go").addEventListener("click", run);
$("cek-clear").addEventListener("click", clearAll);

(async () => {
  const p = new URLSearchParams(location.search);
  const jj = p.get("jj") || p.get("n") || "";
  if (/^\d+$/.test(jj)) {
    $("cek-text").value = "https://www.jjwxc.net/onebook.php?novelid=" + jj;
    await run();
  } else {
    loadIndex().catch(() => showLoadError($("cek-status"), () => {
      loadIndex().then(() => { $("cek-status").textContent = ""; }).catch(() => showLoadError($("cek-status"), run));
    }));
  }
  document.body.dataset.ready = "1";
})();
})();
