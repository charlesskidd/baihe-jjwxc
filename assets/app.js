(function(){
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

const S=window.SITE||{},R=S.root||"";
const $=id=>document.getElementById(id);
const fmt=n=>Number(n||0).toLocaleString("id-ID");
const norm=s=>String(s==null?"":s).normalize("NFKC").toLowerCase().trim();
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const cache=new Map();
function get(u){
 if(!cache.has(u)){
  const p=fetchJSONRetry(R+u+"?v="+encodeURIComponent(S.v||""),{cache:"no-cache"}).catch(e=>{if(cache.get(u)===p)cache.delete(u);throw e;});
  cache.set(u,p);
 }
 return cache.get(u);
}
async function loadFiles(files){
 const out=new Array(files.length);let next=0,done=0,failed=false;
 await Promise.all(Array.from({length:Math.min(6,files.length)},async()=>{
  while(!failed&&next<files.length){const i=next++;try{out[i]=await get(files[i]);}catch(e){failed=true;throw e;}done++;
   if(!failed&&$("info"))$("info").textContent="Memuat koleksi… "+done+"/"+files.length;}
 }));
 return out.flat();
}
let A=[],T=[],G=[],M=null;
function shuffleFallback(list){for(let i=list.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[list[i],list[j]]=[list[j],list[i]];}return list;}
const colors=[["#234f49","#dce8d6"],["#713e52","#f2dce0"],["#3e4c72","#e0e3f0"],["#855536","#f5e4ca"],["#5a456f","#e9dff0"],["#3d5c6b","#dce9ed"]];
function hash(s){let h=0;for(const c of String(s))h=(h*31+c.charCodeAt(0))>>>0;return h;}
const link=b=>"https://m.jjwxc.net/book2/"+encodeURIComponent(b[0]);
const authorURL=a=>R+"penulis.html?a="+encodeURIComponent(A[a][0]);
const words=n=>n>=1000000?(n/1000000).toLocaleString("id-ID",{maximumFractionDigits:1})+" juta":n>=1000?Math.round(n/1000).toLocaleString("id-ID")+" ribu":fmt(n);
function vip(b){return b[11]===1?"vip":b[11]===0?"free":"unknown";}
function vipBadge(b){const v=vip(b);return '<span class="badge '+v+'">'+(v==="vip"?"Ada bab VIP":v==="free"?"Semua gratis":"VIP belum diketahui")+'</span>';}
function shelfHits(list){return list.map(i=>[G[i],i]);}
function matchAlias(q,arr){
 q=norm(q);if(!q)return false;
 return arr.some(v=>{v=norm(v);if(v===q)return true;if(q.length<3)return false;
 return v.startsWith(q)||v.split(/[\s,&/()·-]+/).some(w=>w.startsWith(q));});
}
function tagLabel(i){const t=T[i];return t?(t[1]||(/[\u3400-\u9fff]/.test(t[0])?"Tag sedang diterjemahkan":t[0])):"";}
let visible=new Map();
function displayTitle(b){return b[2]&&!/[\u3400-\u9fff]/.test(b[2])?b[2]:"Judul sedang diterjemahkan";}
function pageCount(b){return b[22]!=null?Number(b[22])||0:(b[4]?Math.max(1,Math.round(b[4]/3000)):0);}

const twoStyle=document.createElement("style");
twoStyle.textContent=".two-actions.dm-actions{margin:0}.two-actions.buku-aksi{margin-top:6px}.two-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:10px;width:100%}.two-actions>.two-btn{display:flex;align-items:center;justify-content:center;box-sizing:border-box;min-width:0;min-height:40px;padding:7px 4px;border:1px solid #cfe2dd;border-radius:10px;background:#fff;color:#0f766e;font:inherit;font-size:14px;font-weight:700;line-height:1.3;text-align:center;text-decoration:none;cursor:pointer;white-space:nowrap}.two-actions>a.two-btn{background:#0f766e;border-color:#0f766e;color:#fff}.buku-aksi.two-actions>.two-btn{min-height:36px;font-size:12px;padding:5px 2px}@media(max-width:360px){.buku-aksi.two-actions>.two-btn{font-size:11px}}html[data-theme=dark] .two-actions>button.two-btn{background:#202b29;color:#e5f3ef;border-color:#49615b}.two-hint{display:block;margin-top:6px;font-size:13px;opacity:.72}";
document.head.appendChild(twoStyle);
function twoURL(u){
 u=String(u||"");
 try{const x=new URL(u,location.href);
 if(/(^|\.)jjwxc\.net$/i.test(x.hostname)){
  const m=x.pathname.match(/\/book2\/(\d+)/);const id=m?m[1]:x.searchParams.get("novelid");
  if(id)return "https://m.jjwxc.net/book2/"+id;
 }
 }catch(_){}
 return u;
}
function two(u,cls=""){
 u=twoURL(u);
 return '<div class="two-actions '+cls+'"><a class="two-btn" href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">'+(String(u).indexOf("52shuku.net")>=0?"Baca di 52shuku":"Baca di JJWXC")+'</a><button type="button" class="two-btn" data-two-copy="'+esc(u)+'">Salin Tautan</button></div>';
}
window.twoItemActions=two;
document.addEventListener("click",async e=>{
 const btn=e.target.closest("[data-two-copy]");if(!btn)return;
 e.preventDefault();e.stopPropagation();
 const url=btn.getAttribute("data-two-copy");let ok=false;
 try{await navigator.clipboard.writeText(url);ok=true;}
 catch(_){
  const area=document.createElement("textarea");area.value=url;area.style.cssText="position:fixed;opacity:0;top:0;left:0";
  (btn.closest("dialog[open]")||document.body).appendChild(area);area.select();
  try{ok=document.execCommand("copy");}catch(__){}area.remove();
 }
 const t=$("dlg")&&$("dlg").open?$("dlg"):document.body;
 let toast=$("two-toast");
 if(!toast){toast=document.createElement("div");toast.id="two-toast";toast.setAttribute("role","status");toast.setAttribute("aria-live","polite");}
 toast.style.cssText="position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:10000;background:#173f39;color:white;padding:9px 16px;border-radius:999px;font-size:14px;white-space:nowrap;pointer-events:none";
 t.appendChild(toast);toast.textContent=ok?"Tautan disalin":"Gagal menyalin tautan";toast.hidden=false;
 clearTimeout(toast._timer);toast._timer=setTimeout(()=>toast.hidden=true,2200);
});

function card(b,rank){
 visible.set(b[0],b);
 const a=A[b[3]],title=displayTitle(b);
 const cv=/^https?:\/\//i.test(b[21]||"")?b[21]:"";
 const chosen=CMP.some(c=>c.b[0]===b[0]);
 return '<article class="book buku" data-id="'+esc(b[0])+'">'+
 '<button class="sampul sampul-jj '+(cv?"sampul-jj-foto":"sampul-jj-teks")+'" type="button" data-open="'+esc(b[0])+'" aria-label="Buka sinopsis '+esc(title)+'">'+
 (cv?'<img src="'+esc(cv)+'" data-cover-id="'+esc(b[0])+'" alt="" loading="lazy" referrerpolicy="no-referrer">':'')+
 '<span class="kartu-teks"><span class="kartu-judul">'+esc(title)+'</span>'+
 '<span class="kartu-zh" lang="zh">'+esc(b[1])+'</span>'+
 '<span class="kartu-penulis">'+esc(a?a[1]:"Penulis tidak tercatat")+'</span>'+
 '<span class="kartu-meta">'+fmt(pageCount(b))+' hal. · '+esc(b[6]||"")+'</span></span></button>'+
 two(link(b),"buku-aksi")+'</article>';
}
function coverFailed(img){
 if(!(img instanceof HTMLImageElement))return;
 const el=img.closest(".sampul-jj");
 const id=img.getAttribute("data-cover-id")||"";
 if(!el&&!id)return;
 if(/^\d+$/.test(id)&&!img.dataset.coverFallback){
  img.dataset.coverFallback="1";
  const fallback="https://i9-static.jjwxc.net/novelimage.php?novelid="+id;
  if(img.getAttribute("src")!==fallback){img.src=fallback;return;}
 }
 if(!el){img.remove();return;}
 img.remove();el.classList.remove("sampul-jj-foto");el.classList.add("sampul-jj-teks");
}
document.addEventListener("error",e=>coverFailed(e.target),true);

let CMP=[];
try{const saved=JSON.parse(localStorage.getItem("jjwxc-gl-compare")||"[]");if(Array.isArray(saved))CMP=saved.filter(c=>c&&c.b&&/^\d+$/.test(c.b[0])&&pageCount(c.b)>=50).slice(0,2);}catch(e){}
const tray=document.createElement("aside");tray.id="compare-tray";tray.setAttribute("aria-label","Novel untuk dibandingkan");tray.hidden=true;
document.body.appendChild(tray);
const cmpDialog=document.createElement("dialog");cmpDialog.id="compare-dialog";cmpDialog.setAttribute("aria-labelledby","compare-title");
document.body.appendChild(cmpDialog);
const toast=document.createElement("div");toast.id="toast";toast.setAttribute("role","status");document.body.appendChild(toast);
let toastTimer;
function notify(msg){const host=$("dlg")&&$("dlg").open?$("dlg"):document.body;if(toast.parentNode!==host)host.appendChild(toast);toast.textContent=msg;toast.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>toast.classList.remove("show"),3000);}
function saveCompare(){try{localStorage.setItem("jjwxc-gl-compare",JSON.stringify(CMP));}catch(e){}drawCompare();}
function drawCompare(){
 CMP=[];
 document.querySelectorAll("[data-cmp]").forEach(btn=>{
  const on=CMP.some(c=>c.b[0]===btn.dataset.cmp);
  btn.classList.toggle("on",on);btn.setAttribute("aria-pressed",String(on));btn.textContent=btn.classList.contains("dm-compare")?(on?"✓ Dipilih untuk Bandingkan":"⇄ Bandingkan"):(on?"✓ Dipilih":"⇄ Banding");
 });
 tray.hidden=!CMP.length;document.body.classList.toggle("has-compare",!!CMP.length);
 tray.innerHTML='<div class="tray-books">'+CMP.map(c=>'<button type="button" class="tray-book" data-cmp-remove="'+esc(c.b[0])+'" aria-label="Hapus '+esc(c.b[1])+' dari perbandingan"><span>'+esc(displayTitle(c.b))+'</span>×</button>').join("")+'</div>'+
 '<div class="tray-actions"><span class="small">'+CMP.length+'/2 dipilih</span><button type="button" class="btn primary smallbtn" id="compare-open" '+(CMP.length===2?"":"disabled")+'>Bandingkan</button><button type="button" class="textbtn" id="compare-clear">Hapus</button></div>';
}
let compareSequence=0;
async function showCompare(){
 if(CMP.length!==2)return;
 const seq=++compareSequence, pair=CMP.slice();
 if($("dlg").open)$("dlg").close();
 cmpDialog.innerHTML='<button type="button" class="dlg-x" id="compare-close" aria-label="Tutup perbandingan">×</button><h2 id="compare-title">Bandingkan Novel</h2><div class="compare-grid">'+
 pair.map((c,i)=>{
  const b=c.b;
  const stats=[
   ["Favorit",fmt(b[8])],["Bab",b[5]?fmt(b[5]):"Belum diketahui"],
   ["Karakter",fmt(b[4])],["Perkiraan halaman",pageCount(b)?"~"+fmt(pageCount(b)):"—"],
   ["Status",b[6]||"—"],["Akses",b[11]===1?"Ada bab VIP ("+fmt(b[12])+")":b[11]===0?"Semua gratis":"VIP belum diketahui"],
   ["Latar",b[15]||"—"],["Rating kategori",b[16]||"—"]
  ];
  if(b[18])stats.push(["Tanggal terbit",b[18].slice(0,10)]);
  return '<section class="compare-col"><h3><span>'+esc(displayTitle(b))+'</span></h3>'+
   '<p class="translation" lang="zh">'+esc(b[1])+'</p>'+
   '<a class="byline" href="'+R+'penulis.html?a='+encodeURIComponent(c.ak)+'">'+esc(c.a)+'</a>'+
   '<dl>'+stats.map(([k,v])=>'<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>').join("")+'</dl>'+
   '<h4>Tag</h4><p class="small">'+(c.tags||[]).map(esc).join(" · ")+'</p>'+
   '<a class="btn primary" href="'+link(b)+'" target="_blank" rel="noopener noreferrer">Baca di JJWXC</a>'+
   '<h4>Sinopsis</h4><div class="syn compare-syn" id="compare-syn-'+i+'">Memuat…</div></section>';
 }).join("")+'</div>';
 if(!cmpDialog.open)cmpDialog.showModal();
 $("compare-close").onclick=()=>cmpDialog.close();
 await Promise.all(pair.map(async(c,i)=>{
  const target=$("compare-syn-"+i);
  async function loadCompareSyn(){
   let txt="Sinopsis tidak tersedia.";
   try{
    const d=(await get("data/detail/"+String(c.b[14]).padStart(4,"0")+".json"))[c.b[0]]||{};
    txt=d.i||(d.z?"Sinopsis sedang diterjemahkan":txt);
    if(seq===compareSequence&&target)target.textContent=txt;
   }catch(e){if(seq===compareSequence&&target)showLoadError(target,loadCompareSyn);}
  }
  await loadCompareSyn();
 }));
}
cmpDialog.addEventListener("click",e=>{if(e.target===cmpDialog)cmpDialog.close();});
document.addEventListener("click",e=>{
 const b=e.target.closest("[data-cmp]");
 if(b){
  const id=b.dataset.cmp,book=visible.get(id);if(!book)return;
  if(CMP.some(c=>c.b[0]===id))CMP=CMP.filter(c=>c.b[0]!==id);
  else if(CMP.length>=2){notify("Sudah ada 2 novel. Hapus salah satu untuk memilih novel lain.");return;}
  else CMP.push({b:book,a:A[book[3]][1],ak:A[book[3]][0],tags:book[7].map(t=>T[t][1]||T[t][0])});
  saveCompare();
  if(CMP.length===2)showCompare();
  return;
 }
 const rm=e.target.closest("[data-cmp-remove]");
 if(rm){CMP=CMP.filter(c=>c.b[0]!==rm.dataset.cmpRemove);saveCompare();}
 if(e.target.closest("#compare-open"))showCompare();
 if(e.target.closest("#compare-clear")){CMP=[];saveCompare();}
});
window.addEventListener("storage",e=>{
 if(e.key==="jjwxc-gl-compare"){try{CMP=JSON.parse(e.newValue||"[]").slice(0,2);drawCompare();}catch(_){}}
});
drawCompare();

let randomContext=null;
function pickRandom(books,previous){
 if(!books.length)return null;
 if(books.length>1&&previous){
  let b;do{b=books[Math.floor(Math.random()*books.length)];}while(b[0]===previous);return b;
 }
 return books[Math.floor(Math.random()*books.length)];
}
let shuffleBusy=false;
function randomOpen(books,previous,onComplete=null,chosen=null){
 if(shuffleBusy)return;
 if(!books.length){notify("Tidak ada judul untuk dikocok — hapus pencarian atau filter dulu");return;}
 const b=chosen||pickRandom(books,previous);if(!b)return;
 if(!onComplete)randomContext={books,id:b[0]};
 if(!onComplete)visible.set(b[0],b);
 if(books.length===1&&!onComplete){openDetail(b[0],true,b);return;}
 shuffleBusy=true;
 let overlay=$("kc-overlay");
 if(!overlay){
  overlay=document.createElement("dialog");overlay.id="kc-overlay";overlay.className="kc-ov";
  overlay.innerHTML='<div class="kc-box" role="status" aria-live="polite"><div class="kc-lab">🎲 Mengocok sampul…</div><div class="kc-stage" id="kcc"></div></div>';
  document.body.appendChild(overlay);
  overlay.addEventListener("cancel",e=>e.preventDefault());
 }
 const frames=[];let last=null,guard=0;
 while(books.length>1&&frames.length<7&&guard++<60){
  const x=books[Math.floor(Math.random()*books.length)];
  if(x===last||x===b||(books.length>8&&frames.includes(x)))continue;
  frames.push(x);last=x;
 }
 frames.push(b);
 overlay.classList.remove("kc-done");overlay.showModal();
 const stage=$("kcc");let i=0;
 function step(){
  const x=frames[i],c=colors[hash(String(x[0]))%colors.length];
  const cv=/^https?:\/\//i.test(x[21]||"")?x[21]:"";
  stage.innerHTML='<div class="kc-cv" style="--c1:'+c[0]+';--c2:'+c[0]+'">'+
   (cv?'<img src="'+esc(cv)+'" data-cover-id="'+esc(x[0])+'" alt="" referrerpolicy="no-referrer">':'')+
   '<span class="kc-t">'+esc(displayTitle(x))+'</span><span class="kc-a">'+esc(authorName(x[3]))+'</span><span class="kc-p">'+fmt(pageCount(x))+' halaman</span></div>';
  i++;
  if(i<frames.length){setTimeout(step,112);return;}
  overlay.classList.add("kc-done");
  setTimeout(()=>{
   overlay.close();overlay.classList.remove("kc-done");shuffleBusy=false;
   if(onComplete){onComplete(b);return;}
   document.querySelectorAll("#grid .book").forEach(el=>{
    if(el.dataset.id===String(b[0])){el.classList.add("bk-hl");setTimeout(()=>el.classList.remove("bk-hl"),1800);}
   });
   openDetail(b[0],true,b);
  },books.length===1?300:430);
 }
 step();
}
function authorName(i){
 const a=A[i];if(!a)return "Penulis tidak tercatat";
 if(a[5])return a[5];
 return a[1]||"Penulis tidak tercatat";
}
function synopsisHTML(d,b,failed=false){
 const zh=/[\u3400-\u9fff]/;
 const tr=String(d.i||"").trim();
 if(tr){
  return '<div class="syn">'+tr.replace(/\r/g,"").split(/\n+/).filter(x=>x.trim()).map(x=>'<p>'+esc(x)+'</p>').join("")+'</div>';
 }
 if(failed)return '<div class="syn" data-detail-load-error></div>';
 if(d.z&&!d.m){
  return '<div class="syn syn-pending"><div class="tags">'+b[7].map(t=>'<span class="badge">'+esc(tagLabel(t))+'</span>').join("")+'</div><p>Sinopsis sedang diterjemahkan</p></div>';
 }
 return '<div class="syn"><p>'+(d.m?"Penulis tidak mencantumkan sinopsis di JJWXC.":"Sinopsis belum tersedia.")+'</p></div>';
}

let detailSequence=0;
const headerInput=$("header-q");
if(headerInput){
 const wrap=document.createElement("span");wrap.className="clearwrap";
 headerInput.parentNode.insertBefore(wrap,headerInput);wrap.appendChild(headerInput);
 const clear=document.createElement("button");clear.type="button";clear.className="clear";clear.textContent="×";clear.setAttribute("aria-label","Hapus pencarian");
 wrap.appendChild(clear);
 const refresh=()=>{clear.hidden=!headerInput.value;};
 headerInput.addEventListener("input",refresh);
 clear.onclick=()=>{headerInput.value="";refresh();headerInput.focus();};
 refresh();
}
async function openDetail(id,isRandom=false,record=null){
 const b=record||visible.get(id)||(randomContext&&randomContext.books.find(x=>String(x[0])===String(id)));if(!b)return;
 const randomN=isRandom&&randomContext?randomContext.books.length:0;
 if(record)visible.set(id,record);
 const seq=++detailSequence,dlg=$("dlg"),body=$("dlg-body");
 body.innerHTML='<div class="dm-scroll"><h2 id="dlg-title">'+esc(displayTitle(b))+'</h2><p>Memuat sinopsis…</p></div>';
 if(!dlg.open)dlg.showModal();
 let d={},failed=false;
 try{d=(await get("data/detail/"+String(b[14]).padStart(4,"0")+".json"))[id]||{};}catch(e){failed=true;}
 if(seq!==detailSequence)return;
 const v=vip(b);
 const vt=v==="vip"?"VIP":v==="free"?"Gratis":"";
 const cv=/^https?:\/\//i.test(b[21]||"")?b[21]:"";
 const c=colors[hash(String(b[0]))%colors.length][0];
 const tagText=t=>tagLabel(t);
 const selected=CMP.some(x=>String(x.b[0])===String(b[0]));
 const author=d.a||authorName(b[3]);
 const mainTag=b[7].length?tagText(b[7][0]):b[16];
 body.innerHTML='<div class="dm-scroll">'+
 '<div class="dm-head"><div class="dm-cover" style="background:'+c+'"><span>'+esc(displayTitle(b).slice(0,2))+'</span>'+(cv?'<img src="'+esc(cv)+'" data-cover-id="'+esc(b[0])+'" alt="" referrerpolicy="no-referrer">':'')+'</div>'+
 '<div class="dm-heading"><h2 id="dlg-title">'+esc(displayTitle(b))+'</h2><p class="dm-original"><span lang="zh">'+esc(b[1])+'</span>'+(d.p&&d.p!==b[1]?' · '+esc(d.p):'')+'</p>'+
 '<p class="byline">Penulis: <span>'+esc(author)+'</span>'+'</p></div></div>'+
 '<div class="dm-chips">'+[b[6],mainTag].filter(Boolean).map(x=>'<span>'+esc(x)+'</span>').join("")+'</div>'+
 '<p class="dm-metric">'+fmt(pageCount(b))+' halaman <span>· ❤ '+fmt(b[8])+' suka</span></p>'+
 '<div class="tags detail-tags dm-tags">'+b[7].map(t=>'<span style="font-size:12px;border-radius:999px;background:#f0f5f4;color:#355b55;padding:4px 9px">#'+esc(tagText(t))+'</span>').join("")+'</div>'+
 '<p class="dm-compact">'+[b[5]?fmt(b[5])+' bab':"",b[15],d.v&&!/[\u3400-\u9fff]/.test(d.v)?d.v:"",vt].filter(Boolean).map(esc).join(" · ")+'</p>'+
 '<h3 class="syn-title">SINOPSIS</h3>'+
 (d.o?'<p class="oneline">'+esc(d.o)+'</p>':'')+
 synopsisHTML(d,b,failed)+
 (d.z?'<details class="translated"><summary>Baca sinopsis asli</summary><div class="syn" lang="zh">'+esc(d.z)+'</div></details>':'')+
 '</div>'+two(link(b),"detail-actions dm-actions");
 const loadError=body.querySelector("[data-detail-load-error]");
 if(loadError)showLoadError(loadError,()=>openDetail(id,isRandom,record));
 body.querySelector(".dm-scroll").scrollTop=0;
}
document.addEventListener("click",e=>{const el=e.target.closest("[data-open]");if(el)openDetail(el.dataset.open);});
$("dlg-x").addEventListener("click",()=>$("dlg").close());
$("dlg").addEventListener("click",e=>{if(e.target===$("dlg"))$("dlg").close();});

function inRange(v,spec){
 if(!spec)return true;
 if(spec==="unknown")return !v;
 if(!v)return false;
 const [a,b]=spec.split("-");
 return (!a||v>=+a)&&(!b||v<=+b);
}
let catalogStarted=false;
async function catalog(books){
 if(S.mode==="authors"){
  const params=new URLSearchParams(location.search);
  const ai=A.findIndex(x=>x[0]===params.get("a"));
  if(ai<0)throw new Error("Penulis tidak ditemukan");
  const a=A[ai];
  let h=2166136261;
  for(let i=0;i<String(a[0]).length;i++){h^=String(a[0]).charCodeAt(i);h=Math.imul(h,16777619)>>>0;}
  const shard=String((h>>>0)%64).padStart(2,"0");
  let data=(await get("data/compare/"+shard+".json"))[String(a[0])]||{both:[],only52:[]};
 catalogStarted=true;
  const current=new Map(books.map(b=>[String(b[0]),b]));
  {
   const both=[],only52=[...data.only52];
   for(const pair of data.both){
    const b=current.get(String(pair[0].id));
    const pages=b?pageCount(b):Number(pair[0].p)||0;
    if(pages>=50&&(!pair[2]||b))both.push(pair);else only52.push(pair[1]);
   }
   data={both,only52};
  }
  const paired=new Set(data.both.filter(x=>x[2]).map(x=>String(x[0].id)));
  const sorted=books.filter(b=>!paired.has(String(b[0]))).map((b,i)=>({b,i}))
   .sort((x,y)=>(y.b[8]-x.b[8])||(y.b[9]-x.b[9])||x.i-y.i).map(x=>x.b);
  visible=new Map();

  function left(b,existing){
   const cv=/^https?:\/\//i.test(b.cv||"")?b.cv:"";
   const title=b.t&&!/[\u3400-\u9fff]/.test(b.t)?b.t:(existing?"Judul sedang diterjemahkan":null);
   const fallback=title||"/";
   const image=(cv?'<img src="'+esc(cv)+'" alt="" loading="lazy" referrerpolicy="no-referrer">':'')+
    '<span class="cmp-cover-fallback">'+esc((title||a[5]||"JJWXC").slice(0,2))+'</span>';
   const action=existing?'<button type="button" class="cmp-cover" data-open="'+esc(b.id)+'" aria-label="Buka sinopsis '+esc(title||b.z)+'">'+image+'</button>':
    '<a class="cmp-cover" href="'+esc(link([b.id]))+'" target="_blank" rel="noopener noreferrer" aria-label="Buka novel di JJWXC">'+image+'</a>';
   const heading=title||((b.w||"")||"Novel di JJWXC");
   const meta=[b.p?fmt(b.p)+" hal.":"",b.s||"",b.f!=null?fmt(b.f)+" suka":""].filter(Boolean).join(" · ");
   return '<div class="cmp-side cmp-jj"><span class="cmp-source">JJWXC</span><div class="cmp-book">'+action+
    '<div class="cmp-text"><h3>'+(existing?'<button type="button" data-open="'+esc(b.id)+'">'+esc(heading)+'</button>':esc(heading))+'</h3>'+
    '<p class="cmp-zh" lang="zh">'+esc(b.z)+'</p>'+(meta?'<p class="cmp-meta">'+esc(meta)+'</p>':'')+
    two(link([b.id]),"cmp-links")+(b.in52?'<span class="cmp-in52">✓ Ada di 52shuku</span>':'')+'</div></div></div>';
  }
  function fromCurrent(b,w){
   visible.set(String(b[0]),b);
   const chosen=CMP.some(c=>String(c.b[0])===String(b[0]));
   return left({id:String(b[0]),z:b[1],t:displayTitle(b),cv:b[21],f:b[8],p:pageCount(b),s:b[6],in52:!!w,
    extra:'<button type="button" class="cmpbtn '+(chosen?"on":"")+'" data-cmp="'+esc(b[0])+'" aria-pressed="'+chosen+'" aria-label="Bandingkan '+esc(displayTitle(b))+'">'+(chosen?"✓ Dipilih":"⇄ Banding")+'</button>'},true);
  }
  function right(w){
   const url=/^https?:\/\//i.test(w[1])?w[1]:"https://www.52shuku.net/gl/"+String(w[1]).replace(/\.html$/,"_2.html");
   const title=w[2]&&!/[\u3400-\u9fff]/.test(w[2])?w[2]:"Judul 52shuku";
   return '<div class="cmp-side cmp-52"><span class="cmp-source">52shuku</span><div class="cmp-52-body s52-work"><h3>'+esc(title)+'</h3><p lang="zh">'+esc(w[0])+
    '</p>'+two(url)+'</div></div>';
  }
  const rows=[];
  for(const [j,w,isCurrent] of data.both){
   const b=isCurrent?current.get(String(j.id)):null;
   const l=b?fromCurrent(b,w):left(Object.assign({},j,{t:j.t||w[2]||"",extra:"",in52:true}),false);
   rows.push('<article class="cmp-row" data-kind="both"><div class="cmp-row-status"><span class="cmp-both">Ada di keduanya</span></div>'+l+right(w)+'</article>');
  }
  for(const b of sorted){
   rows.push('<article class="cmp-row" data-kind="jj"><div class="cmp-row-status"></div>'+fromCurrent(b,null)+
    '<div class="cmp-side cmp-52"><span class="cmp-source">52shuku</span><p class="cmp-missing">Belum ada di 52shuku</p></div></article>');
  }
  for(const w of data.only52){
   rows.push('<article class="cmp-row" data-kind="s52"><div class="cmp-row-status"></div><div class="cmp-side cmp-jj"><span class="cmp-source">JJWXC</span><p class="cmp-missing">Tidak ditemukan di data JJWXC</p></div>'+right(w)+'</article>');
  }
  $("grid").innerHTML=rows.join("")||'<div class="empty"><h2>Belum ada novel penulis ini</h2></div>';
  {
   // Counts come from the rows that are actually rendered.
   const rendered=[...$("grid").querySelectorAll(".cmp-row")];
   const nBoth=rendered.filter(r=>r.dataset.kind==="both").length;
   const nJJ=rendered.filter(r=>r.querySelector(".cmp-jj .cmp-book")).length;
   const n52=rendered.filter(r=>r.querySelector(".cmp-52 .cmp-52-body")).length;
   const pills=document.querySelectorAll(".author-source-summary .author-pill b");
   if(pills[0])pills[0].textContent="JJWXC: "+fmt(nJJ)+" judul";
   if(pills[1])pills[1].textContent="52shuku: "+fmt(n52)+" judul";
   const count=$("author-both-count");
   if(count)count.textContent="Ada di keduanya: "+fmt(nBoth);
  }
  $("more").innerHTML="";
  const p=new URLSearchParams();p.set("a",String(a[0]));
  history.replaceState(null,"",location.pathname+"?"+p.toString()+location.hash);
  document.body.dataset.ready="1";
  return;
 }
 catalogStarted=true;
 const params=new URLSearchParams(location.search);
 const fields={vip:"f-vip",chap:"f-chap",words:"f-words",pages:"f-pages",status:"f-status",genre:"f-genre",sort:"f-sort",source:"f-source",match:"f-match"};
 const counts=new Map();
 books.forEach(b=>b[7].forEach(t=>counts.set(t,(counts.get(t)||0)+1)));
 const tagNames=new Map(T.map((t,i)=>[t[0],i]));
 let selected=new Set(params.getAll("tag").map(t=>tagNames.get(t)).filter(t=>t!==undefined));
 let page=Math.max(1,parseInt(params.get("page")||"1",10)||1),timer;
 const PAGE=24;
 $("q").value=params.get("q")||"";
 if(S.mode==="shelf"||S.mode==="authors"){
  const lengths=books.map(pageCount);
  for(const o of $("f-pages").options){
   const n=o.value?lengths.filter(v=>inRange(v,o.value)).length:books.length;
   o.textContent=o.textContent.replace(/ \([0-9.]+\)$/,"")+" ("+fmt(n)+")";
  }
 }
 const legacyPages={"1-100":"1-99","101-200":"100-","201-300":"200-","301-":"300-"};
 for(const [k,id] of Object.entries(fields)){if(params.has(k))$(id).value=k==="pages"?(legacyPages[params.get(k)]||params.get(k)):params.get(k);}
 const prepared=books.map((b,i)=>({b,i,hay:norm([b[1],b[2],A[b[3]][1],b[15],b[16]].join(" ")),tags:b[7].map(t=>norm(T[t][0]+" "+T[t][1])).join(" | ")}));
 let current=[],quick=params.get("quick")||"";
 let excluded=params.getAll("ex").filter(Boolean);
 let randomValues=new Map();
 function reshuffle(){randomValues=new Map(books.map(b=>[b[0],Math.random()]));}
 reshuffle();
 const collator=new Intl.Collator("id",{sensitivity:"base",numeric:true});
 const QUICK=[
  ["popular","Terpopuler",b=>!!b[20],"150 novel dengan skor karya tertinggi"],
  ["liked","Terbanyak Disukai",b=>b[19]<150,"150 novel dengan jumlah favorit terbanyak"],
  ["thick","Tertebal",b=>b[6]==="Tamat"&&b[4]>=400000,"Novel tamat dengan 400 ribu karakter atau lebih"],
  ["short","Bacaan Ringkas",b=>b[6]==="Tamat"&&b[4]>0&&b[4]<150000,"Novel tamat dengan kurang dari 150 ribu karakter"]
 ];
 const quickPopularTags=[...counts.keys()].sort((a,b)=>counts.get(b)-counts.get(a)).slice(0,16);

 function renderTags(){
  const q=norm($("tag-search").value);
  let list=[...counts.keys()].sort((a,b)=>Number(selected.has(b))-Number(selected.has(a))||counts.get(b)-counts.get(a));
  if(q)list=list.filter(t=>selected.has(t)||matchAlias(q,[T[t][0],T[t][1],...T[t][2]])||norm(T[t][0]+" "+T[t][1]).includes(q));
  const limit=q?100:60;
  $("tag-chips").innerHTML=list.slice(0,limit).map(t=>'<label class="tagoption '+(selected.has(t)?"on":"")+'"><input type="checkbox" value="'+t+'" '+(selected.has(t)?"checked":"")+'><span>'+esc(tagLabel(t))+'</span><small>'+fmt(counts.get(t))+'</small></label>').join("")||'<p class="small">Tidak ada tag yang cocok.</p>';
  $("tag-more").textContent=list.length>limit?"Menampilkan "+limit+" dari "+fmt(list.length)+" tag. Gunakan pencarian untuk menemukan tag lainnya.":"";
  $("tag-count").textContent=selected.size?"("+selected.size+" dipilih)":"";
 }
 function filter(){
  const q=norm($("q").value);
  const f={};for(const [k,id] of Object.entries(fields))f[k]=$(id).value;
  const mt=new Set(),mg=[];
  if(q){
   T.forEach((t,i)=>{if(matchAlias(q,[t[0],t[1],...t[2]]))mt.add(i);});
   G.forEach((g,i)=>{if(matchAlias(q,[g.name,g.zh,...g.aliases]))mg.push(i);});
  }
  const gi=f.genre?G.findIndex(g=>g.slug===f.genre):-1;
  const selectedArr=[...selected];
  const tokens=q.split(/\s+/).filter(Boolean);
  function expansion(term){
   const ts=new Set(),gs=[];
   T.forEach((t,i)=>{if(norm(t[0])===term||norm(t[1])===term||t[2].some(a=>norm(a)===term))ts.add(i);});
   G.forEach((g,i)=>{if([g.name,g.zh,...g.aliases].some(a=>norm(a)===term))gs.push(i);});
   return {term,ts,gs};
  }
  const ex=excluded.map(expansion);
  const statusCounts={"":0,"Tamat":0,"Berlanjut":0,"Ditunda":0};
  const quickCounts=[0,0,0,0],genreCounts=new Array(G.length).fill(0),facetTags=new Map();
  let quickAll=0,genreAll=0;
  current=[];
  for(const item of prepared){
   const {b,hay,tags}=item;
   if(f.vip&&vip(b)!==f.vip)continue;
   if(!inRange(b[5],f.chap)||!inRange(b[4],f.words)||!inRange(pageCount(b),f.pages))continue;
   if(f.source==="new"&&!b[17]||f.source==="old"&&b[17])continue;
   if(selectedArr.length){
    const ok=f.match==="any"?selectedArr.some(t=>b[7].includes(t)):selectedArr.every(t=>b[7].includes(t));
    if(!ok)continue;
   }
   if(ex.some(e=>hay.includes(e.term)||tags.includes(e.term)||b[7].some(t=>e.ts.has(t))||e.gs.some(i=>b[10].includes(i))))continue;
   if(q){
    const ok=hay.includes(q)||tags.includes(q)||b[7].some(t=>mt.has(t))||mg.some(i=>b[10].includes(i))||
       (tokens.length>1&&tokens.every(t=>(hay+" "+tags).includes(t)));
    if(!ok)continue;
   }
   const okStatus=!f.status||b[6]===f.status;
   const qdef=QUICK.find(x=>x[0]===quick);
   const okQuick=!qdef||qdef[2](b);
   const okGenre=gi<0||b[10].includes(gi);
   if(okQuick&&okGenre){statusCounts[""]++;if(b[6] in statusCounts)statusCounts[b[6]]++;}
   if(okStatus&&okGenre){quickAll++;QUICK.forEach((x,i)=>{if(x[2](b))quickCounts[i]++;});}
   if(okStatus&&okQuick){genreAll++;for(const g of b[10])genreCounts[g]++;}
   if(okStatus&&okQuick&&okGenre)current.push(item);
  }
  {
   const pass=(b,hay,tags,skip)=>{
    if(skip!=="vip"&&f.vip&&vip(b)!==f.vip)return false;
    if(skip!=="chap"&&!inRange(b[5],f.chap))return false;
    if(skip!=="words"&&!inRange(b[4],f.words))return false;
    if(skip!=="pages"&&!inRange(pageCount(b),f.pages))return false;
    if(skip!=="source"&&(f.source==="new"&&!b[17]||f.source==="old"&&b[17]))return false;
    if(selectedArr.length){
     const ok=f.match==="any"?selectedArr.some(t=>b[7].includes(t)):selectedArr.every(t=>b[7].includes(t));
     if(!ok)return false;
    }
    if(ex.some(e=>hay.includes(e.term)||tags.includes(e.term)||b[7].some(t=>e.ts.has(t))||e.gs.some(i=>b[10].includes(i))))return false;
    if(q){
     const ok=hay.includes(q)||tags.includes(q)||b[7].some(t=>mt.has(t))||mg.some(i=>b[10].includes(i))||
        (tokens.length>1&&tokens.every(t=>(hay+" "+tags).includes(t)));
     if(!ok)return false;
    }
    if(skip!=="status"&&f.status&&b[6]!==f.status)return false;
    const qdef=QUICK.find(x=>x[0]===quick);
    if(skip!=="quick"&&qdef&&!qdef[2](b))return false;
    if(skip!=="genre"&&gi>=0&&!b[10].includes(gi))return false;
    return true;
   };
   const base=skip=>prepared.filter(x=>pass(x.b,x.hay,x.tags,skip));
   const relabel=(id,countFn)=>{
    const el=$(id);if(!el)return;
    for(const o of el.options){
     if(!o.hasAttribute("value"))o.setAttribute("value",o.value);
     const label=o.textContent.replace(/ \([0-9.]+\)$/,"");
     o.textContent=label+" ("+fmt(countFn(o.value))+")";
    }
   };
   const gbase=base("genre");
   relabel("f-genre",v=>{if(!v)return gbase.length;const i=G.findIndex(g=>g.slug===v);return i<0?0:gbase.filter(x=>x.b[10].includes(i)).length;});
   const pbase=base("pages");
   relabel("f-pages",v=>v?pbase.filter(x=>inRange(pageCount(x.b),v)).length:pbase.length);
   const vbase=base("vip");
   relabel("f-vip",v=>v?vbase.filter(x=>vip(x.b)===v).length:vbase.length);
   const sbase=base("status");
   relabel("f-status",v=>v?sbase.filter(x=>x.b[6]===v).length:sbase.length);
   for(const [id,key,val] of [["f-chap","chap",x=>x.b[5]],["f-words","words",x=>x.b[4]]]){
    const bb=base(key);
    relabel(id,v=>v?bb.filter(x=>inRange(val(x),v)).length:bb.length);
   }
  }
  const sorters={
   fav:(a,b)=>b[8]-a[8]||b[9]-a[9],
   new:(a,b)=>Number(b[0])-Number(a[0]),
   title:(a,b)=>collator.compare(a[2]||a[1],b[2]||b[1]),
   random:(a,b)=>randomValues.get(a[0])-randomValues.get(b[0]),
   score:(a,b)=>b[9]-a[9]||b[8]-a[8],
   words:(a,b)=>b[4]-a[4],
   chap:(a,b)=>b[5]-a[5],
   short:(a,b)=>(a[4]||Infinity)-(b[4]||Infinity)
  };
  const sorter=sorters[f.sort]||sorters.fav;
  current.sort((a,b)=>sorter(a.b,b.b)||a.i-b.i);

  function chips(id,list,active,countOf){
   const el=$(id),scroll=el.scrollLeft;
   el.innerHTML=list.map(([v,label,n,title])=>'<button type="button" class="chip '+(active===v?"on":"")+'" data-value="'+esc(v)+'" aria-pressed="'+(active===v)+'"'+(title?' title="'+esc(title)+'"':'')+'>'+esc(label)+(n!==null?' <small>'+fmt(n)+'</small>':'')+'</button>').join("");
   el.scrollLeft=scroll;
  }
  chips("quick-status",[["","Semua",statusCounts[""]],["Tamat","Tamat",statusCounts["Tamat"]],["Berlanjut","Berlanjut",statusCounts["Berlanjut"]],["Ditunda","Ditunda",statusCounts["Ditunda"]]],f.status);
  chips("sort-chips",[["fav","Terpopuler",null],["new","Terbaru",null,"Diurutkan berdasarkan ID novel JJWXC terbaru"],["title","Judul A–Z",null],["random","Acak",null]],f.sort);
  chips("quick-chips",[["","Semua",quickAll],...QUICK.map((x,i)=>[x[0],x[1],quickCounts[i],x[3]])],quick);
  chips("genre-chips",[["","Semua",genreAll],...G.map((g,i)=>[g.slug,g.name,genreCounts[i]]).filter(x=>x[2]>0||x[0]===f.genre)],f.genre);
  for(const item of current)for(const t of quickPopularTags)if(item.b[7].includes(t))facetTags.set(t,(facetTags.get(t)||0)+1);
  const pt=$("popular-tags"),ps=pt.scrollLeft;
  pt.innerHTML=quickPopularTags.map(t=>'<button type="button" class="chip '+(selected.has(t)?"on":"")+'" data-tag="'+t+'" aria-pressed="'+selected.has(t)+'">'+esc(T[t][1]||T[t][0])+' <small>'+fmt(selected.has(t)?facetTags.get(t)||0:facetTags.get(t)||0)+'</small></button>').join("");
  pt.scrollLeft=ps;
  $("q-clear").hidden=!$("q").value;
  $("shuffle").disabled=!current.length;
  $("shuffle-note").textContent=current.length?(current.length===1?"Hanya 1 judul cocok — langsung dibuka":"Pilih 1 buku acak dari "+fmt(current.length)+" judul yang tampil"):"Tidak ada judul untuk dikocok — hapus pencarian atau filter dulu";
  $("exclude-chips").innerHTML=excluded.map((e,i)=>'<button type="button" class="chip excluded" data-ex="'+i+'" aria-label="Hapus pengecualian '+esc(e)+'">− '+esc(e)+' ×</button>').join("");
  const pages=Math.max(1,Math.ceil(current.length/PAGE));
  page=Math.min(page,pages);
  const start=(page-1)*PAGE;
  visible=new Map();
  $("grid").innerHTML=current.slice(start,start+PAGE).map((x,i)=>card(x.b,start+i+1)).join("");
  if(!current.length)$("grid").innerHTML='<div class="empty"><h2>Belum ada novel yang cocok</h2><p>Coba kata kunci lain atau kurangi filter yang digunakan.</p><button type="button" class="btn" id="empty-reset">Reset filter</button></div>';
  if($("empty-reset"))$("empty-reset").onclick=reset;
  $("info").textContent=current.length?"Menampilkan "+fmt(start+1)+"–"+fmt(Math.min(start+PAGE,current.length))+" dari "+fmt(current.length)+" judul · total rak "+fmt(books.length)+" judul":"0 dari "+fmt(books.length)+" judul";
  const active=[];
  selected.forEach(t=>active.push('<button type="button" class="chip on" data-remove="'+t+'">'+esc(tagLabel(t))+' ×</button>'));
  $("selected").innerHTML=active.join("");
  const activeCount=Object.entries(f).filter(([k,v])=>v&&k!=="sort"&&k!=="match").length+selected.size;
  document.querySelector("#filter-details > summary").textContent="Filter lanjutan"+(activeCount?" ("+activeCount+" aktif)":"");
  $("tag-count").textContent=selected.size?"("+selected.size+" dipilih)":"";
  $("more").innerHTML=pages>1?'<button class="btn" type="button" id="prev" '+(page===1?"disabled":"")+'>← Sebelumnya</button><span>Halaman '+fmt(page)+' / '+fmt(pages)+'</span><button class="btn" type="button" id="next" '+(page===pages?"disabled":"")+'>Berikutnya →</button>':'';
  if(pages>1){ $("prev").onclick=()=>turn(-1);$("next").onclick=()=>turn(1); }
  sync();
 }
 function sync(){
  const p=new URLSearchParams();
  if(S.mode==="authors"&&params.get("a"))p.set("a",params.get("a"));
  if($("q").value.trim())p.set("q",$("q").value.trim());
  for(const [k,id] of Object.entries(fields)){const v=$(id).value;if(v&&!(k==="sort"&&v==="fav")&&!(k==="match"&&v==="all"))p.set(k,v);}
  selected.forEach(t=>p.append("tag",T[t][0]));
  if(quick)p.set("quick",quick);
  excluded.forEach(e=>p.append("ex",e));
  if(page>1)p.set("page",String(page));
  history.replaceState(null,"",location.pathname+(p.toString()?"?"+p.toString():"")+location.hash);
 }
 function turn(d){page+=d;filter();document.querySelector(".resultbar").scrollIntoView({block:"start"});}
 function update(){page=1;filter();}
 function reset(){
  $("q").value="";$("tag-search").value="";
  for(const [k,id] of Object.entries(fields))$(id).value=k==="sort"?"fav":k==="match"?"all":"";
  selected.clear();excluded=[];quick="";$("exclude-input").value="";renderTags();update();
 }
 $("q").addEventListener("input",()=>{
  const p52=parseS52($("q").value);
  if(p52&&p52.url){location.href=s52URL($("q").value.trim());return;}
  clearTimeout(timer);timer=setTimeout(update,150);
 });
 $("q").addEventListener("keydown",e=>{
  if(e.key!=="Enter")return;
  const p52=parseS52($("q").value);
  if(p52&&p52.url){e.preventDefault();location.href=s52URL($("q").value.trim());}
 });
 Object.values(fields).forEach(id=>$(id).addEventListener("change",update));
 $("tag-search").addEventListener("input",renderTags);
 $("tag-chips").addEventListener("change",e=>{
  if(!e.target.matches("input[type=checkbox]"))return;
  const t=+e.target.value;if(e.target.checked)selected.add(t);else selected.delete(t);
  e.target.closest(".tagoption").classList.toggle("on",e.target.checked);update();
 });
 $("selected").addEventListener("click",e=>{const b=e.target.closest("[data-remove]");if(b){selected.delete(+b.dataset.remove);renderTags();update();}});

 const bindChips=(id,fn)=>$(id).addEventListener("click",e=>{const b=e.target.closest("[data-value]");if(b)fn(b.dataset.value);});
 bindChips("quick-status",v=>{$("f-status").value=v;update();});
 bindChips("sort-chips",v=>{$("f-sort").value=v;if(v==="random")reshuffle();update();});
 bindChips("quick-chips",v=>{quick=quick===v?"":v;update();});
 bindChips("genre-chips",v=>{$("f-genre").value=$("f-genre").value===v?"":v;update();});
 $("popular-tags").addEventListener("click",e=>{
  const b=e.target.closest("[data-tag]");if(!b)return;
  const t=+b.dataset.tag;if(selected.has(t))selected.delete(t);else selected.add(t);
  renderTags();update();
 });
 $("q-clear").onclick=()=>{clearTimeout(timer);$("q").value="";update();$("q").focus();};
 function addExcluded(){
  clearTimeout(timer);
  for(const term of $("exclude-input").value.split(/[,，;]/).map(x=>x.trim()).filter(Boolean)){
   if(!excluded.some(e=>norm(e)===norm(term)))excluded.push(term);
  }
  $("exclude-input").value="";update();
 }
 $("exclude-add").onclick=addExcluded;
 $("exclude-input").addEventListener("keydown",e=>{
  if(e.key==="Enter"||e.key===","||e.key==="，"){e.preventDefault();addExcluded();}
 });
 $("exclude-input").addEventListener("input",e=>{if(/[,，;]/.test(e.target.value))addExcluded();});
 $("exclude-chips").addEventListener("click",e=>{
  const b=e.target.closest("[data-ex]");if(!b)return;
  excluded.splice(+b.dataset.ex,1);update();
 });
 $("shuffle").onclick=()=>randomOpen(current.map(x=>x.b));

 $("f-reset").onclick=reset;
 if(selected.size)$("tagbox").open=true;
 renderTags();filter();
 document.body.dataset.ready="1";
}
function parseS52(value){
 const raw=String(value||"").trim();
 const url=/52shuku/i.test(raw);
 let s="";
 if(url){
  const m=raw.match(/(?:https?:\/\/)?(?:[\w-]+\.)*52shuku\.[a-z]+[^\s<>"']*/i);
  if(!m)return {url:true,slug:""};
  try{s=new URL(/^https?:/i.test(m[0])?m[0]:"https://"+m[0]).pathname.split("/").filter(Boolean).pop()||"";}catch(e){return {url:true,slug:""};}
 }else{
  if(!/^[A-Za-z0-9]+(?:_\d+)?(?:\.html?)?$/.test(raw))return null;
  s=raw;
 }
 try{s=decodeURIComponent(s);}catch(e){}
 return {url,slug:s.replace(/\.html?$/i,"").replace(/_\d+$/,"")};
}
function findS52(data,slug){
 const n=data.n||{};
 if(Object.prototype.hasOwnProperty.call(n,slug))return n[slug];
 const hits=Object.keys(n).filter(k=>k.toLowerCase()===slug.toLowerCase());
 return hits.length===1?n[hits[0]]:null;
}
const s52URL=q=>R+"penulis.html?s52="+encodeURIComponent(q);
{
 const initial=new URLSearchParams(location.search).get("q")||"";
 const parsed=parseS52(initial);
 if((S.mode==="all"||S.mode==="shelf")&&parsed&&parsed.url)location.replace(s52URL(initial));
 if((S.mode==="all"||S.mode==="shelf")&&$("q")&&parseS52($("q").value)&&parseS52($("q").value).url)location.replace(s52URL($("q").value.trim()));
 if(headerInput&&headerInput.form){
  headerInput.form.addEventListener("submit",async e=>{
   const q=headerInput.value.trim(),p=parseS52(q);
   if(!p)return;
   e.preventDefault();
   let target=s52URL(q),resolve=p.url;
   if(!resolve){
    try{const d=await get("assets/s52.json");resolve=!!findS52(d,p.slug);}catch(err){}
   }
   if(resolve){
    if(S.mode==="authors"&&!new URLSearchParams(location.search).get("a")){
     $("aq").value=q;$("aq").dispatchEvent(new Event("input"));$("aq").scrollIntoView({block:"center"});
    }else location.href=target;
   }else headerInput.form.submit();
  });
 }
}
const s52Norm=s=>String(s||"").normalize("NFKC").replace(/\s+/g,"").toLowerCase();
const s52Loose=s=>s52Norm(s).replace(/[\s\p{P}\p{S}_]+/gu,"");

function s52Works(data,a){
 const names=a&&a[10]?a[10]:(a&&a[9]?[a[1]]:[]);
 return names.flatMap(n=>Object.prototype.hasOwnProperty.call(data,n)?data[n]:[]);
}
function s52Cards(works){
 if(!works.length)return '<p class="empty">Belum ada karya penulis ini dalam daftar GL 52shuku kami.</p>';
 return '<div class="s52-work-grid">'+works.map(w=>{
  const url=/^https?:\/\//i.test(w[1])?w[1]:"https://www.52shuku.net/gl/"+String(w[1]).replace(/\.html$/,"_2.html");
  const title=w[2]&&!/[\u3400-\u9fff]/.test(w[2])?w[2]:(!/[\u3400-\u9fff]/.test(w[0])?w[0]:"Judul sedang diterjemahkan");
  return '<article class="s52-work"><span class="s52-badge">52shuku</span><h3>'+esc(title)+'</h3><p lang="zh">'+esc(w[0])+'</p>'+two(url)+'</article>';
 }).join("")+'</div>';
}

// Shared author row: homepage and author directory.
function authorRow(a,rank,with52){
 const tags=(a[8]||[]).slice(0,3);
 const range=a[7]?(a[6]===a[7]?fmt(a[7]):fmt(a[6])+"–"+fmt(a[7]))+" hal.":"— hal.";
 const desc=tags.length?"Penulis kisah "+tags.slice(0,2).join(", "):"Penulis cerita GL";
 return '<a class="author author-row" href="'+esc(R+"penulis.html?a="+encodeURIComponent(a[0]))+'"><span class="author-rank">'+String(rank).padStart(2,"0")+'</span><span><b>'+esc(a[5]||a[1]||"Penulis tidak tercatat")+'</b><small>'+fmt(a[2])+' novel · '+(with52?'<span class="s52-count">52shuku: '+fmt(a[9])+'</span> · ':'')+fmt(a[3])+' suka · '+range+'</small><small class="author-row-desc" title="'+esc(desc)+'">'+esc(desc)+'</small>'+(tags.length?'<span class="author-row-tags">'+tags.map(t=>'<span>'+esc(t)+'</span>').join("")+'</span>':'')+'</span><span aria-hidden="true">↗</span></a>';
}

let authorTerms=null;
async function authorList(){
 try{authorTerms=await get("data/author_terms.json");}catch(e){authorTerms=[];}
 let page=1,order=2;
 const params=new URLSearchParams(location.search);
 if(params.get("urut")==="disukai")order=3;
 const result=document.createElement("section");
 result.id="s52-result";result.className="s52-result";result.hidden=true;result.setAttribute("aria-live","polite");
 $("authors").before(result);
 const initial=params.get("s52")||params.get("q");
 if(initial)$("aq").value=initial;
 let sequence=0,delay;
 function showResult(on){
  result.hidden=!on;
  for(const id of ["authors","author-info","author-more"])$(id).hidden=on;
 }
 async function lookup(parsed,seq){
  try{
   const data=await get("assets/s52.json");
   if(seq!==sequence)return;
   const entry=parsed.slug?findS52(data,parsed.slug):null;
   if(!entry){
    if(parsed.url){showResult(true);result.innerHTML='<div class="s52-card">Novel ini tidak ditemukan dalam daftar GL 52shuku. Periksa kembali tautannya atau coba cari nama penulisnya.</div>';}
    return;
   }
   showResult(true);
   const src=data.a[entry[0]]||["","",[]];
   const name=src[0]||"";
   let matches=A.map((a,i)=>({a,i})).filter(({a})=>String(a[1]||"")===name&&name);
   if(!matches.length)matches=A.map((a,i)=>({a,i})).filter(({a})=>name&&s52Norm(a[1])===s52Norm(name));
   if(!matches.length){const loose=s52Loose(name);matches=A.map((a,i)=>({a,i})).filter(({a})=>loose&&s52Loose(a[1])===loose);}
   const display=matches.length?(matches[0].a[5]||src[1]):src[1];
   const title=entry[2]?'<b>'+esc(entry[2])+'</b> / <span lang="zh">'+esc(entry[1])+'</span>':'<b lang="zh">'+esc(entry[1])+'</b>';
   result.innerHTML='<div class="s52-card"><p class="s52-title">Dari 52shuku: '+title+' oleh <b>'+esc(display)+'</b></p></div><div id="s52-books">Memuat novel penulis…</div>';
   const box=$("s52-books");
       let sourceWorks=[];
    try{
      const index=await get("assets/s52_authors.json");
      sourceWorks=matches.length?[...new Set(matches.flatMap(({a})=>s52Works(index,a)))]:(Object.prototype.hasOwnProperty.call(index,name)?index[name]:[]);
    }catch(err){console.error(err);}
    if(seq!==sequence)return;
    const searchCount=matches.length?matches.reduce((n,{a})=>n+Number(a[9]||0),0):sourceWorks.length;
    const search52='<section class="s52-search-section"><h2 class="s52-heading">Di 52shuku ('+fmt(searchCount)+')</h2>'+s52Cards(sourceWorks)+'</section>';
    if(!matches.length){box.innerHTML='<p class="empty">JJWXC: 0 novel · 52shuku: '+fmt(searchCount)+'. Belum ada karya GL dari penulis ini dalam koleksi JJWXC kami.</p>'+search52;return;}
   const [manifest,tags]=await Promise.all([get("data/manifest.json"),get("data/tags.json")]);
   const wanted=(src[2]||[]).map(i=>manifest.chunks[i]).filter(Boolean);
   const all=(await Promise.all(wanted.map(get))).flat();
   if(seq!==sequence)return;
   M=manifest;T=tags;G=manifest.shelves;
   const ids=new Set(matches.map(x=>x.i));
   const books=all.filter(b=>ids.has(b[3]));
       if(!books.length){box.innerHTML='<p class="empty">JJWXC: 0 novel · 52shuku: '+fmt(searchCount)+'. Belum ada karya GL dari penulis ini dalam koleksi JJWXC kami.</p>'+search52;return;}
   const ordered=A.map((a,i)=>({a,i})).filter(x=>books.some(b=>b[3]===x.i)&&x.a[2]>0);
   ordered.sort((x,y)=>y.a[order]-x.a[order]||y.a[3]-x.a[3]||x.i-y.i);
   const ranking=A.map((a,i)=>({a,i})).filter(({a})=>a[2]>0).sort((x,y)=>y.a[order]-x.a[order]||y.a[3]-x.a[3]||x.i-y.i);
   const rows=ordered.map(({a,i})=>'<li>'+authorRow(a,ranking.findIndex(x=>x.i===i)+1,true)+'</li>').join("");
   box.innerHTML='<ol class="author-directory">'+rows+'</ol><div class="s52-search-compare"><section><h2 class="s52-heading">'+fmt(books.length)+' novel di JJWXC <small class="s52-count">· 52shuku: '+fmt(searchCount)+'</small></h2><div id="s52-grid" class="grid">'+books.map((b,i)=>card(b,i+1)).join("")+'</div></section>'+search52+'</div>';
  }catch(e){
   if(seq!==sequence)return;
   if(parsed.url||!result.hidden){showResult(true);const box=document.createElement("div");box.className="s52-card";result.replaceChildren(box);showLoadError(box,()=>lookup(parsed,seq));}
  }
 }
 function draw(scroll=false){
  const seq=++sequence;clearTimeout(delay);showResult(false);
  const q=norm($("aq").value);
  const terms=authorTerms||[];
  const filtered=A.map((a,i)=>({a,i})).filter(({a,i})=>a[2]>=2&&(!q||norm([a[5]||"",a[1],...(a[8]||[])].join(" | ")).includes(q)||norm(terms[i]||"").includes(q)));
  filtered.sort((x,y)=>y.a[order]-x.a[order]||y.a[3]-x.a[3]||x.i-y.i);
  const pages=Math.max(1,Math.ceil(filtered.length/24));page=Math.min(page,pages);
  const start=(page-1)*24,slice=filtered.slice(start,start+24);
  const ranks=new Map();
  if(q)A.map((a,i)=>({a,i})).filter(({a})=>a[2]>=2).sort((x,y)=>y.a[order]-x.a[order]||y.a[3]-x.a[3]||x.i-y.i).forEach(({i},k)=>ranks.set(i,k+1));
  $("authors").innerHTML=slice.map(({a,i},j)=>'<li>'+authorRow(a,q?ranks.get(i):start+j+1,true)+'</li>').join("")||'<li class="empty">Tidak ada penulis yang cocok.</li>';
  $("author-info").textContent=filtered.length?"Menampilkan "+fmt(start+1)+"–"+fmt(start+slice.length)+" dari "+fmt(filtered.length)+" penulis":"0 penulis cocok";
  $("author-more").innerHTML=pages>1?'<button type="button" class="btn" data-ap="-1" '+(page===1?"disabled":"")+'>← Sebelumnya</button><span>Halaman '+fmt(page)+' / '+fmt(pages)+'</span><button type="button" class="btn" data-ap="1" '+(page===pages?"disabled":"")+'>Berikutnya →</button>':"";
  document.querySelectorAll("[data-asort]").forEach(btn=>{const on=+btn.dataset.asort===order;btn.classList.toggle("on",on);btn.setAttribute("aria-pressed",String(on));});
  const parsed=parseS52($("aq").value);
  if(parsed){
   if(parsed.url){
    showResult(true);result.innerHTML='<div class="s52-card">Mencari novel dari 52shuku…</div>';
    lookup(parsed,seq);
   }else{
    // Avoid loading the lookup for ordinary one- or two-character searches.
    const bare=$("aq").value.trim();
    if(/[0-9]/.test(bare)||(/[a-z]/.test(bare)&&/[A-Z]/.test(bare))||/^[A-Z]/.test(bare)&&/[A-Z]/.test(bare.slice(1))||/\.html?$/i.test(bare)||bare===bare.toLowerCase()&&bare.length>=3&&bare.length<=6){
     if(cache.has("assets/s52.json"))lookup(parsed,seq);
     else delay=setTimeout(()=>lookup(parsed,seq),350);
    }
   }
  }
  if(scroll)$("author-info").scrollIntoView({block:"start"});
 }
 $("aq").addEventListener("input",()=>{page=1;draw();});
 $("aq-clear").onclick=()=>{$("aq").value="";page=1;draw();$("aq").focus();};
 document.querySelectorAll("[data-asort]").forEach(btn=>btn.onclick=()=>{order=+btn.dataset.asort;page=1;draw();});
 $("author-more").onclick=e=>{const b=e.target.closest("[data-ap]");if(b&&!b.disabled){page+=+b.dataset.ap;draw(true);}};
 draw();document.body.dataset.ready="1";
}
const openInitialNovel=async()=>{
 const id=new URLSearchParams(location.search).get("id");
 if(!id)return;
 try{
  const [m,index,tags,authors]=await Promise.all([get("data/manifest.json"),get("data/book-index.json"),get("data/tags.json"),get("data/authors.json")]);
  const chunk=index[id];
  if(chunk===undefined){notify("Novel tidak ditemukan dalam koleksi.");return;}
  const books=await get(m.chunks[chunk]);
  const b=books.find(x=>String(x[0])===id);
  if(!b)throw new Error("Novel tidak ditemukan");
  A=authors;T=tags;G=m.shelves;M=m;
  await openDetail(id,false,b);
  $("dlg").addEventListener("close",()=>{
   const u=new URL(location.href);u.searchParams.delete("id");history.replaceState(null,"",u.pathname+u.search+u.hash);
  },{once:true});
 }catch(e){
   let el=$("initial-novel-load-error");
   if(!el){el=document.createElement("p");el.id="initial-novel-load-error";(document.querySelector("main")||document.body).prepend(el);}
   showLoadError(el,()=>{el.remove();openInitialNovel();});
  }
};
openInitialNovel();

// JJWXC URL and novel ID search.
function parseJJ(value){
 const raw=String(value||"").trim();
 if(!raw)return null;
 if(/^\d+$/.test(raw))return raw.replace(/^0+(?=\d)/,"");
 const m=raw.match(/(?:^|[^\w.-])(?:https?:\/\/)?(?:[\w-]+\.)*jjwxc\.net\/([^\s<>"']*)/i);
 if(!m)return null;
 try{
  const u=new URL("https://www.jjwxc.net/"+m[1].replace(/&amp;/g,"&"));
  const p=u.pathname.match(/^\/book2?\/(\d+)(?:\/|$)/i);
  if(p)return p[1].replace(/^0+(?=\d)/,"");
  const q=u.searchParams.get("novelid")||u.searchParams.get("novelID");
  if(q&&/^\d+$/.test(q))return q.replace(/^0+(?=\d)/,"");
 }catch(e){}
 return null;
}
const jjShard=id=>String(Number(id)%64).padStart(2,"0");
async function jjLookup(id){
 const first=(await get("data/jjlookup/"+jjShard(id)+".json"))[id];
 if(first&&first.alias){
  const target=(await get("data/jjlookup/"+jjShard(first.alias)+".json"))[first.alias];
  return {id:first.alias,entry:target||first};
 }
 return {id,entry:first||null};
}
function jjRoute(id,context){
 const page=context==="authors"?"penulis.html":context==="all"||context==="shelf"?"semua.html":"genre.html";
 return R+page+"?jj="+encodeURIComponent(id);
}
let jjNav=0;
async function jjGo(value){
 const id=parseJJ(value);
 if(!id)return false;
 const token=++jjNav;
 if(S.mode==="authors"){
  try{
   const found=await jjLookup(id);
   if(token!==jjNav)return true;
   if(found.entry&&found.entry.ok){
    location.href=R+"penulis.html?a="+encodeURIComponent(found.entry.a);
    return true;
   }
  }catch(e){}
 }
 location.href=jjRoute(id,S.mode);
 return true;
}
{
 const searchable=el=>el&&el.matches&&el.matches("#header-q,#q,#aq,#shelf-search");
 const context=(el)=>el.id==="header-q"?S.mode:el.id==="aq"?"authors":el.id==="shelf-search"?"genres":S.mode;
 function dispatchJJ(el){
  const id=parseJJ(el.value);
  if(!id)return false;
  // All supported search inputs are on their corresponding pages, except the header.
  return jjGo(el.value);
 }
 document.addEventListener("submit",e=>{
  const el=e.target.querySelector&&e.target.querySelector("#header-q");
  if(el&&parseJJ(el.value)){
   e.preventDefault();e.stopImmediatePropagation();dispatchJJ(el);
  }
 },true);
 document.addEventListener("keydown",e=>{
  if(e.key==="Enter"&&searchable(e.target)&&parseJJ(e.target.value)){
   e.preventDefault();e.stopImmediatePropagation();dispatchJJ(e.target);
  }
 },true);
 document.addEventListener("input",e=>{
  const el=e.target;
  if(!searchable(el)||el.id==="header-q"||!parseJJ(el.value))return;
  e.stopImmediatePropagation();
  const value=el.value.trim();
  if(!/^\d+$/.test(value)||e.inputType==="insertFromPaste"||e.inputType==="insertFromDrop"||!e.inputType){
   clearTimeout(el._jjTimer);
   el._jjTimer=setTimeout(()=>{if(el.value.trim()===value)dispatchJJ(el);},250);
  }
 },true);
 document.addEventListener("paste",e=>{
  const el=e.target;
  if(!searchable(el))return;
  const pasted=(e.clipboardData||window.clipboardData)?.getData("text")||"";
  if(parseJJ(pasted)){
   e.preventDefault();e.stopImmediatePropagation();
   el.value=pasted.trim();
   el.dispatchEvent(new Event("input",{bubbles:true}));
   if(el.id==="header-q")dispatchJJ(el);
  }
 },true);
}

async function jjShow(id){
 const main=document.querySelector("main");
 for(const el of [...main.children])el.hidden=true;
 const panel=document.createElement("section");
 panel.id="jj-result";panel.className="genre-similar";panel.setAttribute("aria-live","polite");
 main.prepend(panel);
 const reset=S.mode==="authors"?"penulis.html":S.mode==="genres"?"genre.html":"semua.html";
 const back='<p><a href="'+R+reset+'">← Kembali ke '+(S.mode==="authors"?"Penulis Favorit":S.mode==="genres"?"Rak Genre":"Semua Novel")+'</a></p>';
 panel.innerHTML=back+'<p class="small">Mencari novel JJWXC…</p>';
 try{
  const found=await jjLookup(id),entry=found.entry;
  if(!entry||!entry.ok){
   const message=entry&&entry.missing?entry.missing:"Novel JJWXC dengan ID "+id+" tidak ditemukan dalam data kami.";
   let extra="";
   if(entry&&entry.url&&/^https?:\/\//i.test(entry.url))extra="";
   panel.innerHTML=back+'<p class="empty">'+esc(message)+'</p>'+extra+
    two(link([id]));
  }else if(S.mode==="authors"){
   location.replace(R+"penulis.html?a="+encodeURIComponent(entry.a));return;
  }else{
   const [manifest,tags]=await Promise.all([get("data/manifest.json"),get("data/tags.json")]);
   M=manifest;T=tags;G=manifest.shelves;
   const chunk=await get(manifest.chunks[entry.c]);
   const book=chunk.find(b=>String(b[0])===found.id);
   if(!book||pageCount(book)<50)throw new Error("Novel tidak ditemukan");
   A=await get("data/authors.json");
   let similar=[];
   if(S.mode==="genres"){
    const ids=(await get("data/jjsim/"+jjShard(found.id)+".json"))[found.id]||[];
    const buckets=[...new Set(ids.map(x=>Number(x)%32))];
    const loaded=await Promise.all(buckets.map(b=>get("data/simcards/"+String(b).padStart(3,"0")+".json")));
    const cards=new Map();
    for(const sh of loaded)for(const [k,b] of Object.entries(sh.b))cards.set(k,b);
    similar=ids.map(x=>cards.get(String(x))).filter(b=>b&&pageCount(b)>=50&&String(b[0])!==found.id);
   }
   visible=new Map();
   const heading=S.mode==="genres"?"Novel yang dicari":"Hasil pencarian JJWXC";
   panel.innerHTML=back+'<h1>'+heading+'</h1><div class="grid jj-source">'+card(book)+'</div>'+
    '<p><a href="'+esc(authorURL(book[3]))+'">Lihat karya penulis</a>'+
    (S.mode==="genres"?"":' · <a href="'+R+'genre.html?jj='+encodeURIComponent(found.id)+'">Lihat novel serupa</a>')+'</p>'+
    (S.mode==="genres"?'<h2>Novel serupa</h2><div class="grid jj-similar">'+similar.map((b,i)=>card(b,i+1)).join("")+'</div>':"");
  }
 }catch(e){
  panel.innerHTML=back+'<p class="empty"></p>';
  showLoadError(panel.querySelector(".empty"),()=>{panel.remove();jjShow(id);});
 }
 document.body.dataset.ready="1";
}
const jjInitial=(()=>{
 const p=new URLSearchParams(location.search);
 return parseJJ(p.get("jj")||"")||parseJJ(p.get("q")||"");
})();

let homeShuffleInitialized=false; const initPage=async()=>{
 try{
  document.querySelectorAll(".author-source-summary").forEach(x=>x.remove());
  if($("info")&&$("info").textContent!=="Memuat novel…")$("info").textContent="Memuat novel…";
  if(jjInitial&&S.mode!=="cek52"){await jjShow(jjInitial);return;}
  if(S.mode==="home"){
   if(!homeShuffleInitialized){initFilteredShuffle();homeShuffleInitialized=true;}
   A=S.authors;T=S.tags;G=S.shelves;
   $("grid").innerHTML='<p class="empty" role="status">Memuat novel…</p>';
   $("home-shuffle").onclick=async()=>{
    const btn=$("home-shuffle");btn.disabled=true;btn.textContent="Memuat koleksi…";
    try{
     const maps=await Promise.all([get("data/manifest.json"),get("data/tags.json"),get("data/authors.json")]);
     M=maps[0];
     const all=await loadFiles(M.chunks);
     T=maps[1];A=maps[2];G=M.shelves;
     randomOpen(all);
    }catch(e){
     let el=$("home-shuffle-load-error");
     if(!el){el=document.createElement("p");el.id="home-shuffle-load-error";btn.parentNode.insertBefore(el,btn.nextSibling);}
     el.hidden=false;
     showLoadError(el,()=>{el.hidden=true;btn.disabled=false;btn.click();});
    }
    finally{btn.disabled=false;btn.textContent="🎲 Kocok Sampul";}
   };
   let selected=S.books;
   let homeFailed=false;
   try{
    const counts=S.homeCounts||[];
    if(!counts.length)throw new Error("Koleksi beranda kosong");
    const count=S.books.length;
    // Load a few shards to keep mobile data usage low, choosing shards by catalog size.
    const groups=[];
    const shardsLeft=counts.map((n,i)=>i).filter(i=>counts[i]>0);
    while(groups.length<Math.min(3,shardsLeft.length)){
     const weight=shardsLeft.reduce((a,i)=>a+counts[i],0);
     let draw=Math.random()*weight,j=0;
     while(j<shardsLeft.length-1&&draw>=counts[shardsLeft[j]]){draw-=counts[shardsLeft[j]];j++;}
     groups.push(shardsLeft.splice(j,1)[0]);
    }
    const loaded=await Promise.all(groups.map(i=>get("data/home/"+String(i).padStart(3,"0")+".json")));
    const shuffle=list=>{
     for(let i=list.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[list[i],list[j]]=[list[j],list[i]];}
     return list;
    };
    const parts=loaded.map(d=>shuffle(d.books.filter(b=>pageCount(b)>=50)));
    selected=[];
    for(let j=0;selected.length<count&&parts.some(part=>part.length>j);j++){
     for(const part of parts)if(j<part.length&&selected.length<count)selected.push(part[j]);
    }
    shuffle(selected);
    for(const d of loaded){
     for(const [k,v] of Object.entries(d.authors))A[k]=v;
     for(const [k,v] of Object.entries(d.tags))T[k]=v;
    }
    if(selected.length<count)throw new Error("Koleksi beranda tidak lengkap");
   }catch(e){
    homeFailed=true;
    selected=shuffleFallback(S.books.filter(b=>pageCount(b)>=50));
    for(const [k,v] of Object.entries(S.authors))A[k]=v;
    for(const [k,v] of Object.entries(S.tags))T[k]=v;
   }
   $("grid").innerHTML=selected.map((b,i)=>card(b,i+1)).join("");
   let homeError=$("home-load-error");
   if(homeFailed){
    if(!homeError){homeError=document.createElement("p");homeError.id="home-load-error";$("grid").before(homeError);}
    showLoadError(homeError,()=>{homeError.remove();initPage();});
   }else if(homeError)homeError.remove();
   document.body.dataset.ready="1";
   return;
  }
  if(S.mode==="genres"){
   const input=$("shelf-search"),clear=$("shelf-clear");
   const result=document.createElement("section");
   result.id="genre-similar";result.className="genre-similar";result.hidden=true;
   result.setAttribute("aria-live","polite");
   document.querySelector(".directory-search").after(result);
   let seq=0,timer=null;
   function drawShelves(){
    const q=norm(input.value),tokens=q.split(/\s+/).filter(Boolean);
    let n=0;
    document.querySelectorAll(".directory-section").forEach(sec=>{
     let visibleN=0;
     sec.querySelectorAll("[data-shelf-search]").forEach(card=>{
      const ok=tokens.every(t=>norm(card.dataset.shelfSearch).includes(t));
      card.hidden=!ok;if(ok){visibleN++;n++;}
     });
     sec.hidden=!visibleN;
    });
    clear.hidden=!input.value;
    $("shelf-info").hidden=false;
    $("shelf-info").textContent=fmt(n)+" rak"+(q?" ditemukan":" dalam "+document.querySelectorAll(".directory-section").length+" bagian");
    $("shelf-empty").hidden=!!n;
   }
   function hideDirectory(){
    document.querySelectorAll(".directory-section").forEach(sec=>sec.hidden=true);
    $("shelf-info").hidden=true;$("shelf-empty").hidden=true;
   }
   async function similar(parsed,token){
    try{
     const s=parsed.slug;
     let first=(s[0]||"").toLowerCase();
     if(!/^[a-z0-9]$/.test(first))first="other";
     let data={},shelfNames=[];
     let known=true;
     if(s&&!parsed.url){
      try{const keys=await get("assets/s52sim/keys.json");known=keys.some(k=>k.toLowerCase()===s.toLowerCase());}catch(e){known=false;}
     }
     if(s&&known){
      try{const packed=await get("assets/s52sim/"+first+".json");data=packed.items;shelfNames=packed.shelves;}
      catch(e){
       // A nonexistent shard is only an unmatched lookup.
       if(e.status!==404)throw e;
      }
     }
     if(token!==seq)return;
     let key=Object.prototype.hasOwnProperty.call(data,s)?s:null;
     if(!key){
      const hits=Object.keys(data).filter(k=>k.toLowerCase()===s.toLowerCase());
      if(hits.length===1)key=hits[0];
     }
     if(!key){
      if(!parsed.url){result.hidden=true;drawShelves();return;}
      hideDirectory();result.hidden=false;
      result.innerHTML='<p class="empty">Novel ini tidak ditemukan dalam daftar GL 52shuku kami. Periksa tautan atau kode novelnya.</p>';
      return;
     }
     const item=data[key];item.g=item.g.map(g=>Array.isArray(g)?g:shelfNames[g]);
     hideDirectory();result.hidden=false;
     const heading='<h2>Mirip dengan '+esc(item.t)+' (52shuku)</h2>';
     const chips='<div class="genre-similar-shelves" aria-label="Rak yang sesuai">'+item.g.map(g=>'<a class="chip" href="'+esc(R+"rak/"+g[0]+".html")+'">'+esc(g[1])+'</a>').join("")+'</div>';
     result.innerHTML=heading+chips+'<p class="small">Memuat novel serupa…</p>';
     const buckets=[...new Set(item.ids.map(id=>Number(id)%32))];
     const loaded=await Promise.all([
      T.length?Promise.resolve(T):get("data/tags.json"),
      ...buckets.map(b=>get("data/simcards/"+String(b).padStart(3,"0")+".json"))
     ]);
     if(token!==seq)return;
     T=loaded[0];
     const books=new Map();
     if(!A.length)A=[];
     for(const shard of loaded.slice(1)){
      for(const [ai,a] of Object.entries(shard.a))A[Number(ai)]=a;
      for(const [id,b] of Object.entries(shard.b))books.set(id,b);
     }
     visible=new Map();
     const cards=item.ids.map(id=>books.get(String(id))).filter(b=>b&&pageCount(b)>=50);
     result.innerHTML=heading+chips+'<div class="grid" id="grid">'+cards.map((b,i)=>card(b,i+1)).join("")+'</div>';
    }catch(e){
     if(token!==seq)return;
     hideDirectory();result.hidden=false;
     result.innerHTML='<p class="empty"></p>';
     showLoadError(result.querySelector(".empty"),()=>similar(parsed,token));
    }
   }
   function search(immediate){
    clearTimeout(timer);
    const token=++seq;
    result.hidden=true;
    const value=input.value.trim();
    // Accept copied text containing a URL and path-only 52shuku slugs.
    const path=value.match(/^(?:\/?gl\/)?(?:[^\/\s]+\/)?([A-Za-z0-9]+(?:_\d+)?)(?:\.html?)?$/i);
    const parsed=parseS52(path&&value.includes("/")?path[1]:value);
    clear.hidden=!input.value;
    if(value&&parsed){
     if(parsed.url){
      hideDirectory();result.hidden=false;
      result.innerHTML='<p class="small">Mencari novel serupa…</p>';
     }else drawShelves();
     if(immediate)similar(parsed,token);
     else timer=setTimeout(()=>similar(parsed,token),250);
    }else drawShelves();
   }
   input.addEventListener("input",()=>search(false));
   input.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();search(true);}});
   clear.onclick=()=>{input.value="";search(true);input.focus();};
   document.body.dataset.ready="1";return;
  }
  if(S.mode==="authors"){
   A=await get("data/authors.json");
   const key=new URLSearchParams(location.search).get("a");
   if(!key){await authorList();return;}
   const ai=A.findIndex(a=>a[0]===key);
   $("author-list-section").hidden=true;$("author-books").hidden=false;
   $("author-back").innerHTML='<a href="penulis.html">← Semua penulis</a>';
   if(ai<0){$("author-title").textContent="Penulis tidak ditemukan";$("author-books").hidden=true;$("author-lead").textContent="";document.body.dataset.ready="1";return;}
   const a=A[ai];
   $("author-title").textContent=authorName(ai);document.title=authorName(ai)+" · Rak JJWXC GL";$("author-stats").hidden=true;
       $("author-lead").textContent=fmt(a[2])+" novel · "+fmt(a[3])+" total favorit";
    const summary=document.createElement("div");
    summary.className="author-source-summary";
    summary.innerHTML='<div class="author-pill"><b>JJWXC: '+fmt(a[2])+' judul</b></div><div class="author-pill secondary"><b>52shuku: '+fmt(a[9])+' judul</b></div><div class="author-pill cmp-count"><b id="author-both-count">Ada di keduanya: …</b></div>';
    $("author-lead").after(summary);
   const maps=await Promise.all([get("data/manifest.json"),get("data/tags.json")]);
   M=maps[0];T=maps[1];G=M.shelves;
   const books=await loadFiles(M.chunks);
   await catalog(books.filter(b=>b[3]===ai));return;
  }
  if(S.mode==="cek52"){document.body.dataset.ready="1";return;}
  const maps=await Promise.all([get("data/manifest.json"),get("data/tags.json"),get("data/authors.json")]);
  M=maps[0];T=maps[1];A=maps[2];G=M.shelves;
  await catalog(await loadFiles(S.mode==="shelf"?G[S.shelf].files:M.chunks));
 }catch(e){
  let el=$("info")||$("grid")||$("author-info");
 if(S.mode==="authors"){
  if(new URLSearchParams(location.search).get("a")){
   el=$("author-page-load-error");
   if(!el){el=document.createElement("p");el.id="author-page-load-error";($("author-lead")||document.querySelector("main")).after(el);}
  }else el=$("author-info");
 }
 if(!el){el=document.createElement("p");(document.querySelector("main")||document.body).prepend(el);}
 showLoadError(el,()=>catalogStarted?location.reload():initPage());
 }
};
initPage();
const KSP_ANIMATIONS=[["classic","Klasik"],["slot","Rol Slot"],["shelf","Tarik Rak"],["gacha","Gacha"]];
const KSP_ANIM_KEY="baihe-jjwxc-ksp-animation";

function playKspAnimation(style,books,winner,done){
 if(!KSP_ANIMATIONS.some(x=>x[0]===style))style="classic";
 if(style==="classic"&&!window.matchMedia("(prefers-reduced-motion: reduce)").matches){
  randomOpen(books,null,done,winner);return;
 }
 const reduce=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
 let overlay=$("ksp-anim-overlay");
 if(!overlay){
  overlay=document.createElement("dialog");
  overlay.id="ksp-anim-overlay";
  overlay.className="kc-ov ka-overlay";
  overlay.setAttribute("aria-label","Mengocok sampul");
  overlay.addEventListener("cancel",e=>e.preventDefault());
  document.body.appendChild(overlay);
 }
 shuffleBusy=true;
 const animations=[];
 let timer=null,finished=false;
 function cleanup(){
  clearTimeout(timer);
  for(const a of animations){try{a.cancel();}catch(e){}}
  animations.length=0;
  if(overlay.open)overlay.close();
  overlay.classList.remove("ka-landed");
  overlay.innerHTML="";
  shuffleBusy=false;
 }
 function finish(){
  if(finished)return;
  finished=true;cleanup();done(winner);
 }
 function anim(node,frames,options={}){
  const a=node.animate(frames,{duration:1300,easing:"cubic-bezier(.16,.65,.25,1)",fill:"both",...options});
  animations.push(a);return a;
 }
 function cover(b,extra=""){
  const c=colors[hash(String(b[0]))%colors.length][0];
  const cv=/^https?:\/\//i.test(b[21]||"")?b[21]:"";
  return '<div class="ka-cover '+extra+'" data-book="'+esc(b[0])+'" style="--c:'+c+'"><span>'+esc(displayTitle(b))+'</span>'+(cv?'<img src="'+esc(cv)+'" data-cover-id="'+esc(b[0])+'" alt="" decoding="async" referrerpolicy="no-referrer">':'')+'</div>';
 }
 function spine(b){
  const c=colors[hash(String(b[0]))%colors.length][0];
  const cv=/^https?:\/\//i.test(b[21]||"")?b[21]:"";
  return '<div class="ka-spine" data-book="'+esc(b[0])+'" style="--c:'+c+'">'+(cv?'<img src="'+esc(cv)+'" data-cover-id="'+esc(b[0])+'" alt="" decoding="async" referrerpolicy="no-referrer">':'')+'<span>'+esc(displayTitle(b))+'</span></div>';
 }
 const poolSample=[];
 const sampleSize=Math.min(books.length,14);
 const used=new Set([String(winner[0])]);
 while(poolSample.length<sampleSize-1){
  const x=books[Math.floor(Math.random()*books.length)];
  if(!used.has(String(x[0]))){used.add(String(x[0]));poolSample.push(x);}
 }
 if(poolSample.length===0)poolSample.push(winner);
 const other=i=>poolSample[i%poolSample.length];
 // Shuffle fallback: with only two books, the sole sample is the other book.
 const labels={classic:"🎲 Mengocok sampul…",slot:"Rol Slot",shelf:"Tarik Rak",gacha:"Kapsul Gacha"};
 try{
  overlay.dataset.animation=style;
  overlay.classList.remove("ka-landed");
  overlay.innerHTML='<div class="ka-box '+(style==="shelf"?'ka-wide':'')+'"><div class="ka-label" role="status">'+esc(labels[style]||labels.classic)+'</div><div class="ka-stage"></div><div class="ka-caption"></div></div>';
  const stage=overlay.querySelector(".ka-stage");
  const label=overlay.querySelector(".ka-label");
  const caption=overlay.querySelector(".ka-caption");
  caption.textContent=displayTitle(winner);

  if(reduce){
   stage.innerHTML='<div class="ka-static">'+cover(winner,"ka-winner")+'</div>';
   label.textContent="Pilihan untukmu ✓";
   overlay.classList.add("ka-landed");
   overlay.showModal();
   timer=setTimeout(finish,350);
   return;
  }

  if(style==="slot"){
   const horizontal=style==="roulette";
   const target=horizontal?18:11;
   const total=target+(horizontal?4:2);
   let items="";
   let k=0;
   for(let i=0;i<total;i++){
    const b=i===target?winner:other(k++);
    items+='<div class="ka-reel-item">'+cover(b,i===target?"ka-winner":"")+'</div>';
   }
   stage.className="ka-stage "+(horizontal?"ka-roulette":"ka-slot");
   stage.innerHTML='<div class="ka-window"><div class="ka-track">'+items+'</div></div>'+
    (horizontal?'<div class="ka-pointer ka-pointer-top" aria-hidden="true"></div><div class="ka-center" aria-hidden="true"></div><div class="ka-pointer ka-pointer-bottom" aria-hidden="true"></div>':'<div class="ka-slot-frame" aria-hidden="true"></div>');
   overlay.showModal();
   const win=stage.querySelector(".ka-window"),track=stage.querySelector(".ka-track");
   const item=track.children[target];
   const distance=horizontal?item.offsetLeft+item.offsetWidth/2-win.clientWidth/2:item.offsetTop+item.offsetHeight/2-win.clientHeight/2;
   const first=track.children[0];
   const start=horizontal?first.offsetLeft+first.offsetWidth/2-win.clientWidth/2:first.offsetTop+first.offsetHeight/2-win.clientHeight/2;
   const tr=v=>horizontal?'translate3d('+(-v)+'px,0,0)':'translate3d(0,'+(-v)+'px,0)';
   anim(track,[{transform:tr(start)},{transform:tr(distance)}],{duration:1320,easing:"cubic-bezier(.12,.55,.18,1)"});
  }else if(style==="gacha"){
   stage.className="ka-stage ka-gacha";
   let sparks="";
   for(let i=0;i<12;i++)sparks+='<span class="ka-gacha-spark" aria-hidden="true"></span>';
   stage.innerHTML='<div class="ka-gacha-glow"></div><div class="ka-gacha-shadow"></div>'+
    '<div class="ka-gacha-prize">'+cover(winner,"ka-winner")+'</div>'+
    '<div class="ka-gacha-half ka-gacha-top"><span class="ka-gacha-shine"></span></div>'+
    '<div class="ka-gacha-half ka-gacha-bottom"><span class="ka-gacha-face"><i></i><i></i><b></b></span></div>'+sparks;
   overlay.showModal();
   const top=stage.querySelector(".ka-gacha-top"),bottom=stage.querySelector(".ka-gacha-bottom");
   const prize=stage.querySelector(".ka-gacha-prize");
   const shake=[
    [0,0,8,0,.88,.88],
    [.07,0,-12,0,.96,1.04],
    [.13,0,2,0,1.08,.91],
    [.19,-5,-3,-12,1,1],
    [.25,5,-5,12,1,1],
    [.31,-5,-8,-14,1,1],
    [.36,3,3,4,1.13,.87]
   ];
   function half(el,base,dir){
    const frames=shake.map(([offset,x,y,r,sx,sy])=>({
     transform:'translate(-50%,'+base+'%) translate('+x+'px,'+y+'px) rotate('+r+'deg) scale('+sx+','+sy+')',
     opacity:1,offset,easing:"ease-in-out"
    }));
    const dx=dir<0?-58:62;
    const dy=dir<0?-104:112;
    frames.push(
     {transform:'translate(-50%,'+base+'%) translate('+dx+'px,'+dy+'px) rotate('+(dir<0?-38:25)+'deg) scale(1)',opacity:1,offset:.57,easing:"ease-out"},
     {transform:'translate(-50%,'+base+'%) translate('+(dx*1.65)+'px,'+(dy*1.1)+'px) rotate('+(dir<0?-65:45)+'deg) scale(.8)',opacity:.65,offset:.78,easing:"ease-in"},
     {transform:'translate(-50%,'+base+'%) translate('+(dx*1.8)+'px,'+(dy*1.25)+'px) rotate('+(dir<0?-75:55)+'deg) scale(.7)',opacity:0,offset:.96},
     {transform:'translate(-50%,'+base+'%) translate('+(dx*1.8)+'px,'+(dy*1.25)+'px) rotate('+(dir<0?-75:55)+'deg) scale(.7)',opacity:0,offset:1}
    );
    anim(el,frames,{duration:1320,easing:"linear"});
   }
   half(top,-100,-1);
   half(bottom,0,1);
   // Keep the emerging cover behind the lower half, then bring it fully forward.
   anim(prize,[
    {transform:"translate(-50%,-50%) translateY(65px) scale(.25,.25)",opacity:0,offset:0},
    {transform:"translate(-50%,-50%) translateY(65px) scale(.25,.25)",opacity:0,offset:.36,easing:"ease-out"},
    {transform:"translate(-50%,-50%) translateY(30px) scale(.55,.65)",opacity:1,offset:.50,easing:"cubic-bezier(.2,.7,.3,1)"},
    {transform:"translate(-50%,-50%) translateY(-8px) scale(1.03,1.03)",opacity:1,offset:.82,easing:"ease-in-out"},
    {transform:"translate(-50%,-50%) translateY(0) scale(1,1)",opacity:1,offset:1}
   ],{duration:1320,easing:"linear"});
   anim(stage.querySelector(".ka-gacha-glow"),[
    {transform:"translate(-50%,-50%) scale(.3)",opacity:0,offset:0},
    {transform:"translate(-50%,-50%) scale(.3)",opacity:0,offset:.35},
    {transform:"translate(-50%,-50%) scale(1)",opacity:1,offset:.5},
    {transform:"translate(-50%,-50%) scale(1.08)",opacity:.75,offset:1}
   ],{duration:1320,easing:"linear"});
   anim(stage.querySelector(".ka-gacha-shadow"),[
    {transform:"translateX(-50%) scaleX(1)",opacity:.7,offset:0},
    {transform:"translateX(-50%) scaleX(.8)",opacity:.45,offset:.07},
    {transform:"translateX(-50%) scaleX(1.1)",opacity:.8,offset:.13},
    {transform:"translateX(-50%) scaleX(.95)",opacity:.7,offset:.36},
    {transform:"translateX(-50%) scaleX(.6)",opacity:0,offset:.7},
    {transform:"translateX(-50%) scaleX(.6)",opacity:0,offset:1}
   ],{duration:1320,easing:"linear"});
   const radius=Math.min(stage.clientWidth*.43,145);
   [...stage.querySelectorAll(".ka-gacha-spark")].forEach((sp,i)=>{
    const angle=(i/12)*Math.PI*2-.4;
    const x=Math.cos(angle)*radius,y=Math.sin(angle)*Math.min(stage.clientHeight*.42,135);
    anim(sp,[
     {transform:"translate(-50%,-50%) scale(0) rotate(0deg)",opacity:0,offset:0},
     {transform:"translate(-50%,-50%) scale(0) rotate(0deg)",opacity:0,offset:.36,easing:"cubic-bezier(.15,.7,.35,1)"},
     {transform:'translate(-50%,-50%) translate('+(x*.65)+'px,'+(y*.65)+'px) scale(1.15) rotate(70deg)',opacity:1,offset:.56,easing:"ease-out"},
     {transform:'translate(-50%,-50%) translate('+x+'px,'+y+'px) scale(.85) rotate(140deg)',opacity:.9,offset:.82,easing:"ease-in"},
     {transform:'translate(-50%,-50%) translate('+(x*1.05)+'px,'+(y*1.05)+'px) scale(.45) rotate(180deg)',opacity:.35,offset:1}
    ],{duration:1320,easing:"linear"});
   });
  }else if(style==="shelf"){
   stage.className="ka-stage ka-shelf";
   const n=window.innerWidth<500?7:9;
   const chosen=Math.floor(n/2)+(books.length>1?(Math.random()<.5?-1:1):0);
   let row="";
   for(let i=0;i<n;i++)row+='<div class="ka-shelf-book'+(i===chosen?' ka-chosen-spine':'')+'" style="height:'+(i===chosen?190:180+(hash(String(other(i)[0])+i)%23))+'px">'+spine(i===chosen?winner:other(i))+'</div>';
   stage.innerHTML='<div class="ka-shelf-row">'+row+'</div><div class="ka-shelf-board"></div>'+
    '<div class="ka-extract"><div class="ka-flip"><div class="ka-face ka-front">'+cover(winner,"ka-winner")+'</div><div class="ka-face ka-side">'+spine(winner)+'</div></div></div>';
   overlay.showModal();
   const rowEl=stage.querySelector(".ka-shelf-row");
   const selected=stage.querySelector(".ka-chosen-spine");
   const extract=stage.querySelector(".ka-extract"),flip=extract.querySelector(".ka-flip");
   const sr=selected.getBoundingClientRect(),er=extract.getBoundingClientRect();
   const dx=sr.left+sr.width/2-(er.left+er.width/2);
   const dy=sr.top+sr.height/2-(er.top+er.height/2);
   anim(selected,[
    {transform:"translateY(0)",opacity:1,offset:0,easing:"ease-out"},
    {transform:"translateY(-20px)",opacity:1,offset:.18},
    {transform:"translateY(-20px)",opacity:0,offset:.181},
    {transform:"translateY(-20px)",opacity:0,offset:1}
   ],{duration:1320,easing:"linear"});
   const start='translate(-50%,-50%) translate(' + dx + 'px,' + (dy-20) + 'px) scale(.92,.82)';
   anim(extract,[
    {transform:'translate(-50%,-50%) translate(' + dx + 'px,' + dy + 'px) scale(.92,.82)',opacity:0,offset:0},
    {transform:start,opacity:0,offset:.179},
    {transform:start,opacity:1,offset:.18,easing:"ease-in-out"},
    {transform:"translate(-50%,-50%) translate(0,0) scale(.97)",opacity:1,offset:.60,easing:"ease-out"},
    {transform:"translate(-50%,-50%) scale(1)",opacity:1,offset:1}
   ],{duration:1320,easing:"linear"});
   anim(flip,[
    {transform:"rotateY(-90deg)",offset:0},
    {transform:"rotateY(-90deg)",offset:.30,easing:"ease-in-out"},
    {transform:"rotateY(8deg)",offset:.82,easing:"ease-out"},
    {transform:"rotateY(0deg)",offset:1}
   ],{duration:1320,easing:"linear"});
   anim(rowEl,[{opacity:1},{opacity:1,offset:.3},{opacity:.22,offset:.7},{opacity:.16}],{duration:1320,easing:"ease-out"});
  }
  timer=setTimeout(()=>{
   overlay.classList.add("ka-landed");
   label.textContent=(labels[style]||labels.classic)+" ✓";
   timer=setTimeout(finish,150);
  },1320);
 }catch(e){
  finished=true;
  cleanup();
  throw e;
 }
}

function initFilteredShuffle(){
 const root=$("ksp");
 if(!root||S.mode!=="home")return;
 const el=id=>$( "ksp-"+id);
 const pagesOpts=[["","Semua ketebalan"],["1-99","< 100 halaman"],["100-","100+ halaman"],["200-","200+ halaman"],["300-","300+ halaman"],["500-","500+ halaman"]];
 const statusOpts=[["","Semua"],["Tamat","Tamat"],["Berlanjut","Berlanjut"],["Ditunda","Ditunda"]];
 const vipOpts=[["","Semua"],["free","Gratis"],["vip","VIP"]];
 const state={status:"",vip:"",tags:new Set(),excluded:[]};
 let openedOnce=false;
 let shufflePending=false;
 let data=null,loading=null,pool=[],prepared=[],genres=[],tags=[],authors=[],popular=[],picked=null,previous=null,resultSeq=0,lastTagCounts=new Map(),searchOpen=false,excludeTimer=null;

 function retainRender(container,html){
  const active=document.activeElement;
  const focus=active&&container.contains(active)?active.getAttribute("data-focus"):null;
  container.innerHTML=html;
  if(focus!==null){
   const next=Array.from(container.querySelectorAll("[data-focus]")).find(x=>x.getAttribute("data-focus")===focus);
   if(next)next.focus({preventScroll:true});
  }
 }
 function labelTag(i){
  const t=tags[i];
  return t?(t[1]||(/[\u3400-\u9fff]/.test(t[0])?"Tag sedang diterjemahkan":t[0])):"";
 }
 function ensure(){
  if(!openedOnce)return Promise.resolve(null);
  if(data)return Promise.resolve(data);
  if(loading)return loading;
  el("retry").hidden=true;
  el("count").textContent="Memuat koleksi…";
  loading=(async()=>{
   const [m,tt,aa]=await Promise.all([get("data/manifest.json"),get("data/tags.json"),get("data/authors.json")]);
   const files=m.chunks,out=new Array(files.length);let next=0;
   await Promise.all(Array.from({length:Math.min(4,files.length)},async()=>{
    while(next<files.length){const i=next++;out[i]=await get(files[i]);}
   }));
   tags=tt;authors=aa;genres=m.shelves;
   data=out.flat().filter(b=>pageCount(b)>=50);
   M=m;A=aa;T=tt;G=genres;
   const counts=new Map();
   prepared=data.map(b=>{
    b[7].forEach(t=>counts.set(t,(counts.get(t)||0)+1));
    return {b,hay:null,tagText:null,pages:pageCount(b)};
   });
   popular=[...counts.keys()].sort((a,b)=>counts.get(b)-counts.get(a)).slice(0,12);
   el("genre").disabled=false;
   el("tag-search").disabled=false;
   el("match").disabled=false;
   el("exclude").disabled=false;
   el("exclude-add").disabled=false;
   update();
   return data;
  })().catch(()=>{
   loading=null;
   showLoadError(el("count"),()=>ensure());
   el("retry").hidden=true;
   return null;
  });
  return loading;
 }

 function splitExclude(v){return v.split(/[,，;]/).map(x=>x.trim()).filter(Boolean);}
 function expansion(value){
  const term=norm(value),ts=new Set(),gs=[];
  tags.forEach((t,i)=>{if(norm(t[0])===term||norm(t[1])===term||(t[2]||[]).some(a=>norm(a)===term))ts.add(i);});
  genres.forEach((g,i)=>{if([g.name,g.zh,...(g.aliases||[])].some(a=>norm(a)===term))gs.push(i);});
  return {term,ts,gs};
 }

 function pills(id,options,active,counts,kind){
  retainRender(el(id),options.map(([v,label])=>
   '<button type="button" class="ksp-chip'+(active===v?' on':'')+'" data-'+kind+'="'+esc(v)+'" data-focus="'+esc(kind+'-'+v)+'" aria-pressed="'+(active===v)+'">'+esc(label)+(counts?' <small>'+fmt(counts[v]||0)+'</small>':'')+'</button>'
  ).join(""));
 }

 function update(){
  if(!data)return;
  clearTimeout(excludeTimer);
  const fPages=el("pages").value,fGenre=el("genre").value;
  const gi=fGenre===""?-1:Number(fGenre);
  const selected=[...state.tags],any=el("match").value==="any";
  const ex=[...state.excluded,...splitExclude(el("exclude").value)].map(expansion);
  const pc=pagesOpts.map(()=>0),sc={"":0,Tamat:0,Berlanjut:0,Ditunda:0},vc={"":0,free:0,vip:0};
  const gc=new Array(genres.length).fill(0);let gall=0;
  const baseTags=new Map(),currentTags=new Map();
  pool=[];
  for(const item of prepared){
   const b=item.b;
   if(ex.length){
    if(item.hay===null){
     item.hay=norm([b[1],b[2],authors[b[3]]?authors[b[3]][1]:"",b[15],b[16]].join(" "));
     item.tagText=b[7].map(t=>norm(tags[t][0]+" "+tags[t][1])).join(" | ");
    }
    if(ex.some(e=>item.hay.includes(e.term)||item.tagText.includes(e.term)||b[7].some(t=>e.ts.has(t))||e.gs.some(i=>b[10].includes(i))))continue;
   }
   const okP=inRange(item.pages,fPages);
   const okG=gi<0||b[10].includes(gi);
   const okS=!state.status||b[6]===state.status;
   const v=vip(b),okV=!state.vip||v===state.vip;
   const okT=!selected.length||(any?selected.some(t=>b[7].includes(t)):selected.every(t=>b[7].includes(t)));
   if(okG&&okS&&okV&&okT){
    pagesOpts.forEach(([spec],i)=>{if(inRange(item.pages,spec))pc[i]++;});
   }
   if(okP&&okS&&okV&&okT){gall++;for(const g of b[10])gc[g]++;}
   if(okP&&okG&&okV&&okT){sc[""]++;if(b[6] in sc)sc[b[6]]++;}
   if(okP&&okG&&okS&&okT){vc[""]++;if(v in vc)vc[v]++;}
   if(okP&&okG&&okS&&okV){
    for(const t of b[7]){
     baseTags.set(t,(baseTags.get(t)||0)+1);
     if(okT)currentTags.set(t,(currentTags.get(t)||0)+1);
    }
    if(okT)pool.push(b);
   }
  }
  lastTagCounts=new Map();
  for(const [t,n] of baseTags){
   lastTagCounts.set(t,!selected.length||any?n:(currentTags.get(t)||0));
  }
  pagesOpts.forEach(([v,label],i)=>{el("pages").options[i].textContent=label+" ("+fmt(pc[i])+")";});
  el("genre").options[0].textContent="Semua genre ("+fmt(gall)+")";
  for(let i=0;i<genres.length;i++){
   const o=el("genre").options[i+1];
   if(o)o.textContent=genres[i].name+" ("+fmt(gc[i])+")";
  }
  pills("status",statusOpts,state.status,sc,"ksp-status");
  pills("vip",vipOpts,state.vip,vc,"ksp-vip");
  const shown=[...popular,...selected.filter(t=>!popular.includes(t))];
  retainRender(el("tags"),shown.map(t=>'<button type="button" class="ksp-chip'+(state.tags.has(t)?' on':'')+'" data-ksp-tag="'+t+'" data-focus="tag-'+t+'" aria-pressed="'+state.tags.has(t)+'">'+esc(labelTag(t))+' <small>'+fmt(lastTagCounts.get(t)||0)+'</small>'+(state.tags.has(t)?'<span aria-hidden="true">×</span>':'')+'</button>').join(""));
  retainRender(el("excluded"),state.excluded.map((x,i)=>'<button type="button" class="ksp-chip excluded" data-ksp-ex="'+i+'" data-focus="ex-'+i+'" aria-label="Hapus pengecualian '+esc(x)+'">− '+esc(x)+' ×</button>').join(""));
  el("count").textContent=fmt(pool.length)+" novel cocok";
  el("empty").hidden=pool.length>0;
  el("go").disabled=shufflePending||!pool.length;
  if(el("again"))el("again").disabled=shufflePending||pool.length<2;
  el("reset").disabled=false;
  if(picked&&!pool.some(b=>b[0]===picked[0]))clearResult();
  if(searchOpen)renderTagSearch();
 }

 function renderTagSearch(){
  const list=el("tag-results");
  if(!data||!searchOpen){list.hidden=true;return;}
  const q=norm(el("tag-search").value);
  let found=allTagIds.filter(t=>!q||norm(labelTag(t)).includes(q)||norm(tags[t][0]).includes(q)||(tags[t][2]||[]).some(a=>norm(a).includes(q)));
  if(q)found.sort((a,b)=>Number(norm(labelTag(b))===q)-Number(norm(labelTag(a))===q)||Number(norm(labelTag(b)).startsWith(q))-Number(norm(labelTag(a)).startsWith(q))||(tagFrequency.get(b)-tagFrequency.get(a)));
  const limit=q?40:20;
  retainRender(list,found.slice(0,limit).map(t=>'<button type="button" class="ksp-tag-option'+(state.tags.has(t)?' on':'')+'" data-ksp-search-tag="'+t+'" data-focus="search-'+t+'" aria-pressed="'+state.tags.has(t)+'"><span>'+(state.tags.has(t)?'✓ ':'')+esc(labelTag(t))+'</span><small>'+fmt(lastTagCounts.get(t)||0)+'</small></button>').join("")+(found.length?'':'<p>Tidak ada tag yang cocok.</p>')+(found.length>limit?'<p>Ketik untuk mencari tag lainnya.</p>':''));
  list.hidden=false;
  el("tag-search").setAttribute("aria-expanded","true");
 }
 let allTagIds=[],tagFrequency=new Map();
 function prepareTagSearch(){
  if(allTagIds.length||!data)return;
  prepared.forEach(({b})=>b[7].forEach(t=>tagFrequency.set(t,(tagFrequency.get(t)||0)+1)));
  allTagIds=[...tagFrequency.keys()].sort((a,b)=>tagFrequency.get(b)-tagFrequency.get(a));
 }
 function closeSearch(){
  searchOpen=false;el("tag-results").hidden=true;el("tag-search").setAttribute("aria-expanded","false");
 }
 function openSearch(){
  ensure().then(d=>{if(!d)return;if(document.activeElement!==el("tag-search")&&!el("tag-results").contains(document.activeElement))return;prepareTagSearch();searchOpen=true;renderTagSearch();});
 }
 function toggleTag(t){
  if(state.tags.has(t))state.tags.delete(t);else state.tags.add(t);
  update();
 }
 function addExclude(){
  for(const x of splitExclude(el("exclude").value)){
   if(!state.excluded.some(e=>norm(e)===norm(x)))state.excluded.push(x);
  }
  el("exclude").value="";
  update();
 }
 function clearResult(){
  resultSeq++;picked=null;el("result").hidden=true;el("result").innerHTML="";
 }
 function excerpt(text){
  const s=String(text||"").replace(/\s+/g," ").trim();
  if(s.length<=320)return s;
  const cut=s.slice(0,320),space=cut.lastIndexOf(" ");
  return cut.slice(0,space>220?space:320).replace(/[\s,;:.]+$/,"")+"…";
 }
 let animationStyle="classic";
 function syncAnimationStyle(){
  try{
   const saved=localStorage.getItem(KSP_ANIM_KEY);
   if(saved!==null){
    if(KSP_ANIMATIONS.some(x=>x[0]===saved))animationStyle=saved;
    else{
     animationStyle="classic";
     localStorage.setItem(KSP_ANIM_KEY,"classic");
    }
   }
  }catch(e){}
  el("animation").querySelectorAll('input[name="ksp-animation"]').forEach(input=>{
   input.checked=input.value===animationStyle;
  });
 }
 el("animation").querySelectorAll('input[name="ksp-animation"]').forEach(input=>{
  const select=()=>{
   if(!input.checked)return;
   animationStyle=input.value;
   try{localStorage.setItem(KSP_ANIM_KEY,animationStyle);}catch(e){}
  };
  input.addEventListener("change",select);
  input.addEventListener("click",select);
 });
 syncAnimationStyle();
 window.addEventListener("load",syncAnimationStyle);
 window.addEventListener("pageshow",()=>setTimeout(syncAnimationStyle,0));
 window.addEventListener("storage",e=>{if(e.key===KSP_ANIM_KEY)syncAnimationStyle();});

 function setShufflePending(on){
  shufflePending=on;
  el("go").disabled=on||(!!data&&!pool.length);
  if(el("again"))el("again").disabled=on||pool.length<2;
  root.setAttribute("aria-busy",String(on));
 }
 async function shuffle(fromResult=false){
  if(shufflePending||shuffleBusy)return;
  if(!data){
   setShufflePending(true);
   await ensure();
   setShufflePending(false);
  }
  if(!data||shufflePending||shuffleBusy)return;
  // Apply any pending typed exclusion before choosing.
  if(excludeTimer){excludeTimer=null;update();}
  if(!pool.length)return;
  const candidates=pool.slice();
  const b=pickRandom(candidates,previous);
  if(!b)return;
  closeSearch();
  syncAnimationStyle();
  setShufflePending(true);
  const detailURL="data/detail/"+String(b[14]).padStart(4,"0")+".json";
  get(detailURL).catch(()=>{});
  return new Promise(resolve=>{
   try{
    playKspAnimation(animationStyle,candidates,b,()=>{
     setShufflePending(false);
     if(!expanded||!pool.some(x=>x[0]===b[0])){resolve();return;}
     resolve(reveal(b,fromResult));
    });
   }catch(e){
    const overlay=$("kc-overlay");
    if(overlay){if(overlay.open)overlay.close();overlay.classList.remove("kc-done");}
    shuffleBusy=false;
    setShufflePending(false);
    console.error(e);
    notify("Gagal mengocok sampul. Coba lagi.");
    resolve();
   }
  });
 }
 async function reveal(b,fromResult=false){
  picked=b;previous=b[0];
  const seq=++resultSeq;
  const cv=/^https?:\/\//i.test(b[21]||"")?b[21]:"";
  const c=colors[hash(String(b[0]))%colors.length][0];
  const a=authors[b[3]];
  const author=a?(a[5]||a[1]||"Penulis tidak tercatat"):"Penulis tidak tercatat";
  const title=displayTitle(b);
  const shownTags=b[7].slice(0,10);
  el("result").innerHTML=
   '<div class="ksp-book" data-result-id="'+esc(b[0])+'">'+
   '<div class="ksp-cover" style="background:'+c+'"><span>'+esc(title)+'</span>'+(cv?'<img src="'+esc(cv)+'" data-cover-id="'+esc(b[0])+'" alt="Sampul '+esc(title)+'" referrerpolicy="no-referrer">':'')+'</div>'+
   '<div class="ksp-book-info"><p class="kicker">HASIL KOCOKAN</p><h3 id="ksp-result-title" tabindex="-1">'+esc(title)+'</h3>'+
   '<p class="ksp-zh" lang="zh">'+esc(b[1])+'</p><p class="ksp-author">Penulis: '+esc(author)+'</p>'+
   '<p class="ksp-meta">'+fmt(pageCount(b))+' halaman · '+esc(b[6]||"")+(vip(b)==="vip"?' · VIP':vip(b)==="free"?' · Gratis':'')+'</p>'+
   '<div class="ksp-result-tags">'+shownTags.map(t=>'<span>#'+esc(labelTag(t))+'</span>').join("")+(b[7].length>shownTags.length?'<span>+'+(b[7].length-shownTags.length)+'</span>':'')+'</div></div>'+
   '<p class="ksp-synopsis" id="ksp-synopsis">Memuat sinopsis…</p>'+
   two(link(b),"ksp-result-actions")+
   '</div></div>';
  el("result").hidden=false;
  const resultCard=el("result").querySelector(".ksp-book");
  if(resultCard&&resultCard.animate&&!window.matchMedia("(prefers-reduced-motion: reduce)").matches){
   resultCard.animate([{opacity:0,transform:"translateY(8px) scale(.985)"},{opacity:1,transform:"none"}],{duration:320,easing:"ease-out"});
  }
  const openResult=()=>{A=authors;T=tags;G=genres;openDetail(b[0],false,b);};
  el("result-title").style.cursor="pointer";
  el("result-title").onclick=openResult;
  el("result-title").onkeydown=e=>{if(e.key==="Enter")openResult();};
  const behavior=window.matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth";
  if(fromResult){
   el("go").focus({preventScroll:true});
  }else{
   el("result").scrollIntoView({behavior,block:"nearest"});
   el("result-title").focus({preventScroll:true});
  }
  async function loadResultSynopsis(){
  let text="",d={},loadFailed=false;
  try{
   d=(await get("data/detail/"+String(b[14]).padStart(4,"0")+".json"))[b[0]]||{};
   text=d.i?excerpt(d.i):d.z?"Sinopsis sedang diterjemahkan":d.m?"Penulis tidak mencantumkan sinopsis di JJWXC.":"Sinopsis belum tersedia.";
  }catch(e){loadFailed=true;}
  if(seq===resultSeq&&el("synopsis")){
   const syn=el("synopsis");
   syn.textContent=text;
   if(loadFailed){showLoadError(syn,loadResultSynopsis);return;}
   if(typeof d!=="undefined"&&d&&d.i&&String(d.i).replace(/\s+/g," ").trim().length>320){
    let expanded=false;
    const show=()=>{
     syn.textContent=expanded?d.i.trim():text;
     const hint=document.createElement("span");hint.className="two-hint";
     hint.textContent=expanded?"Ketuk untuk meringkas":"Ketuk untuk baca lengkap";
     syn.appendChild(hint);syn.style.whiteSpace=expanded?"pre-line":"";
    };
    const toggle=()=>{expanded=!expanded;show();};
    syn.style.cursor="pointer";syn.tabIndex=0;syn.onclick=toggle;
    syn.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();toggle();}};
    show();
   }
  }
  }
  await loadResultSynopsis();
 }

 function reset(){
  clearTimeout(excludeTimer);
  el("pages").value="";el("genre").value="";el("match").value="all";
  el("tag-search").value="";el("exclude").value="";
  state.status="";state.vip="";state.tags.clear();state.excluded=[];
  closeSearch();clearResult();
  if(data)update();else ensure();
 }

 const cardEl=root.querySelector(".ksp-card"),panel=el("panel"),toggle=el("toggle");
 let expanded=false,collapseAnim=null;
 toggle.addEventListener("click",()=>{
  const fromHeight=panel.hidden?0:panel.getBoundingClientRect().height;
  const fromOpacity=panel.hidden?0:Number(getComputedStyle(panel).opacity);
  if(collapseAnim){collapseAnim.onfinish=null;collapseAnim.cancel();collapseAnim=null;}
  expanded=!expanded;
  cardEl.classList.toggle("is-collapsed",!expanded);
  cardEl.classList.toggle("is-expanded",expanded);
  toggle.setAttribute("aria-expanded",String(expanded));
  if(expanded){
   openedOnce=true;
   panel.hidden=false;
   ensure();
  }else{
   closeSearch();
   const top=cardEl.getBoundingClientRect().top;
   if(top<0)cardEl.scrollIntoView({behavior:"instant",block:"start"});
  }
  const reduce=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if(reduce||!panel.animate){
   panel.hidden=!expanded;
   return;
  }
  const toHeight=expanded?panel.scrollHeight:0;
  panel.style.overflow="hidden";
  collapseAnim=panel.animate([
   {height:fromHeight+"px",opacity:fromOpacity},
   {height:toHeight+"px",opacity:expanded?1:0}
  ],{duration:260,easing:"ease-in-out"});
  collapseAnim.onfinish=()=>{
   panel.style.overflow="";
   panel.hidden=!expanded;
   collapseAnim=null;
  };
 });
 el("retry").onclick=()=>ensure();
 ["pages","genre","match"].forEach(id=>el(id).addEventListener("change",()=>{if(data)update();else ensure();}));
 root.addEventListener("click",e=>{
  if(!data)return;
  const s=e.target.closest("[data-ksp-status]"),v=e.target.closest("[data-ksp-vip]");
  const t=e.target.closest("[data-ksp-tag]"),st=e.target.closest("[data-ksp-search-tag]"),x=e.target.closest("[data-ksp-ex]");
  if(s){state.status=s.getAttribute("data-ksp-status");update();}
  else if(v){state.vip=v.getAttribute("data-ksp-vip");update();}
  else if(t)toggleTag(Number(t.getAttribute("data-ksp-tag")));
  else if(st){
   const id=Number(st.getAttribute("data-ksp-search-tag"));
   el("tag-search").focus({preventScroll:true});
   el("tag-search").value="";
   closeSearch();
   toggleTag(id);
  }
  else if(x){state.excluded.splice(Number(x.getAttribute("data-ksp-ex")),1);update();}
  else if(e.target.closest("#ksp-tag-search"))openSearch();
 });
 el("tag-search").addEventListener("focus",openSearch);
 el("tag-search").addEventListener("input",openSearch);
 el("tag-search").addEventListener("keydown",e=>{
  if(e.key==="Escape"){closeSearch();}
  else if(e.key==="Enter"){
   e.preventDefault();
   const first=el("tag-results").querySelector("[data-ksp-search-tag]");
   if(searchOpen&&first&&el("tag-search").value.trim())first.click();
  }else if(e.key==="ArrowDown"){
   const first=el("tag-results").querySelector("button");
   if(first&&searchOpen){e.preventDefault();first.focus();}
  }
 });
 el("tag-results").addEventListener("keydown",e=>{
  const buttons=[...el("tag-results").querySelectorAll("button")],i=buttons.indexOf(document.activeElement);
  if(e.key==="ArrowDown"&&i<buttons.length-1){e.preventDefault();buttons[i+1].focus();}
  else if(e.key==="ArrowUp"){e.preventDefault();if(i>0)buttons[i-1].focus();else el("tag-search").focus();}
  else if(e.key==="Escape"){el("tag-search").focus();closeSearch();}
 });
 document.addEventListener("click",e=>{if(!e.target.closest("#ksp-search-wrap"))closeSearch();});
 el("search-wrap").addEventListener("focusout",e=>{if(e.relatedTarget&&!el("search-wrap").contains(e.relatedTarget))closeSearch();});
 el("exclude-add").onclick=()=>{addExclude();el("exclude").focus({preventScroll:true});};
 el("exclude").addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();addExclude();}});
 el("exclude").addEventListener("input",()=>{
  if(!data)return;
  clearTimeout(excludeTimer);
  if(/[,，;]/.test(el("exclude").value)){
   const parts=el("exclude").value.split(/[,，;]/);
   const rest=parts.pop();
   for(const x of parts.map(x=>x.trim()).filter(Boolean))if(!state.excluded.some(e=>norm(e)===norm(x)))state.excluded.push(x);
   el("exclude").value=rest;
  }
  excludeTimer=setTimeout(()=>{excludeTimer=null;update();},150);
 });
 el("reset").onclick=reset;
 el("go").onclick=()=>shuffle(false);

}

})();
