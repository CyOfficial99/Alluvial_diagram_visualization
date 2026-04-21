import pandas as pd
import json

df = pd.read_csv("consolidated_diagnosis_data_2019_2024.csv")
data_json = df.to_dict(orient="records")

html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>NHS Diagnosis Alluvial Diagram 2019–2024</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: 'Segoe UI', sans-serif;
  background: #0e1015;
  color: #ddd;
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
}
#header { padding: 10px 16px 3px; flex-shrink: 0; }
#header h1 { font-size: 14px; font-weight: 600; color: #fff; }
#header p  { font-size: 10px; color: #444; margin-top: 2px; }
#controls {
  display: flex; flex-wrap: wrap; gap: 5px;
  padding: 5px 16px 6px; flex-shrink: 0; align-items: center;
}
.lbl { font-size: 10px; color: #555; margin-right: 2px; }
.chip {
  cursor: pointer; padding: 3px 10px; border-radius: 20px;
  font-size: 10px; font-weight: 700; border: 1.5px solid;
  transition: opacity .15s; user-select: none; letter-spacing:.3px;
}
.chip.off { opacity: 0.2; }
#reset {
  margin-left: auto; padding: 3px 11px; border-radius: 12px;
  font-size: 10px; background: #18191f; border: 1px solid #333;
  color: #777; cursor: pointer;
}
#reset:hover { color: #fff; border-color: #666; }
#wrap { flex: 1; min-height: 0; position: relative; }
canvas { position: absolute; top: 0; left: 0; }
#tip {
  position: fixed; display: none; pointer-events: none; z-index: 99;
  background: rgba(6,7,12,.97); border: 1px solid #252535;
  border-radius: 6px; padding: 8px 13px;
  font-size: 12px; color: #e8e8e8; max-width: 320px; line-height: 1.75;
}
#tip b { color: #fff; }
.dot { display:inline-block; width:9px; height:9px; border-radius:50%;
       margin-right:5px; vertical-align:middle; }
</style>
</head>
<body>
<div id="header">
  <h1>NHS Finished Admission Episodes — Year → Diagnosis → Admission Type &nbsp;2019–2024</h1>
  <p>Hover flows for values · Click a node to highlight its connections · Click chip to filter by year or type</p>
</div>
<div id="controls"></div>
<div id="wrap"><canvas id="bg"></canvas><canvas id="fg"></canvas></div>
<div id="tip"></div>
<script>
// ── DATA ──────────────────────────────────────────────────────────────────
const RAW = """ + json.dumps(data_json) + r""";

const YEARS = [2019,2020,2021,2022,2023,2024];
const DIAGS = [...new Set(RAW.map(d => d["Diagnosis code and description"]))];
const TYPES = ["Emergency","Waiting","Planned","Others"];
const TKEYS = ["emergency","waiting","planned","others"];

// ── COLORS ────────────────────────────────────────────────────────────────
const YEAR_COL = [
  "#f28482",  // 2019 – Soft Coral (Red)
  "#f6bd60",  // 2020 – Muted Sandy Orange
  "#fff9c4",  // 2021 – Soft Champagne (Pale Yellow)
  "#84a59d",  // 2022 – Sage Green
  "#a2d2ff",  // 2023 – Sky Blue
  "#bdb2ff"   // 2024 – Soft Lavender (Violet)
];

const NODE_YEAR = Array(6).fill("#ffffff");
const NODE_DIAG = Array(22).fill("#ffffff");
const NODE_TYPE = Array(4).fill("#ffffff");

function fmt(n) {
  if (n >= 1e6) return (n/1e6).toFixed(2)+"M";
  if (n >= 1e3) return (n/1e3).toFixed(1)+"K";
  return Math.round(n).toLocaleString();
}

// ── STATE ─────────────────────────────────────────────────────────────────
let activeYears = new Set(YEARS);
let activeTypes = new Set(TYPES);
let activeDiags = new Set(DIAGS); 
let highlightKey = null;
let hoverLink    = null;

// ── CHIPS ─────────────────────────────────────────────────────────────────
const ctrl = document.getElementById("controls");

function addChips(label, items, colors, isOn, toggle) {
  const container = document.createElement("div");
  container.style.display = "contents";
  
  const sp = document.createElement("span");
  sp.className = "lbl"; sp.textContent = label + ":"; 
  ctrl.appendChild(sp);

  items.forEach((item, i) => {
    const c = document.createElement("div");
    c.className = "chip" + (isOn(item) ? "" : " off");
    c.textContent = item;
    const col = colors[i % colors.length];
    c.style.color = col;
    c.style.borderColor = col;
    c.style.background = col + "1a";
    c.dataset.key = String(item);
    c.dataset.group = label; // Track which group it belongs to
    c.addEventListener("click", () => { toggle(item); syncChips(); render(); });
    ctrl.appendChild(c);
  });
}

// Add Year chips
addChips("Year", YEARS, YEAR_COL,
  y => activeYears.has(y),
  y => activeYears.has(y) ? activeYears.delete(y) : activeYears.add(y));

// Add Type chips
addChips("Type", TYPES, NODE_TYPE,
  t => activeTypes.has(t),
  t => activeTypes.has(t) ? activeTypes.delete(t) : activeTypes.add(t));

// Add Diagnosis chips
addChips("Diagnosis", DIAGS, NODE_DIAG,
  d => activeDiags.has(d),
  d => activeDiags.has(d) ? activeDiags.delete(d) : activeDiags.add(d));

const rb = document.createElement("button");
rb.id = "reset"; rb.textContent = "Reset Filters";
rb.addEventListener("click", () => {
  activeYears = new Set(YEARS); 
  activeTypes = new Set(TYPES);
  activeDiags = new Set(DIAGS);
  highlightKey = null; syncChips(); render();
});
ctrl.appendChild(rb);

function syncChips() {
  ctrl.querySelectorAll(".chip").forEach(c => {
    const k = c.dataset.key;
    const group = c.dataset.group;
    let on = false;
    if (group === "Year") on = activeYears.has(+k);
    else if (group === "Type") on = activeTypes.has(k);
    else if (group === "Diagnosis") on = activeDiags.has(k);
    c.classList.toggle("off", !on);
  });
}

// ── CANVAS ────────────────────────────────────────────────────────────────
const wrap = document.getElementById("wrap");
const bgC  = document.getElementById("bg"),  fgC = document.getElementById("fg");
const bgX  = bgC.getContext("2d"),           fgX = fgC.getContext("2d");

function resize() {
  const W = wrap.clientWidth, H = wrap.clientHeight;
  [bgC, fgC].forEach(c => {
    c.width = W; c.height = H;
    c.style.width = W+"px"; c.style.height = H+"px";
  });
}

// ── LAYOUT ────────────────────────────────────────────────────────────────
const NW=18, GAP=3, PL=14, PR=14, PT=20, PB=6;
const MIN_LINK = 1.0;  

function buildCol(keys, totals, cx, colors) {
  const H = bgC.height;
  const usH = H - PT - PB - GAP*(keys.length-1);
  const tot = keys.reduce((s,k)=>s+(totals[k]||0),0) || 1;
  let y = PT;
  return keys.map((key,i) => {
    const val = totals[key]||0;
    const h   = Math.max(2, val/tot * usH);
    const nd  = { key, val, h, x:cx, y, color:colors[i%colors.length] };
    y += h + GAP;
    return nd;
  });
}

// ── RENDER ────────────────────────────────────────────────────────────────
let nodes = [], links = [];

function render() {
  const W = bgC.width, H = bgC.height;
  if (!W || !H) return;
  bgX.clearRect(0,0,W,H); fgX.clearRect(0,0,W,H);

  const rows = RAW.filter(d => 
    activeYears.has(d.Year) && 
    activeDiags.has(d["Diagnosis code and description"])
  );
  
  const yTot={}, dTot={}, tTot={};
  rows.forEach(d => {
    const yr = d.Year;
    const dg = d["Diagnosis code and description"];
    const fae = d["Finished Admission Episodes"] || 0;
    
    yTot[yr] = (yTot[yr] || 0) + fae;
    dTot[dg] = (dTot[dg] || 0) + fae;
    
    TKEYS.forEach((tk, ti) => {
      const typeName = TYPES[ti];
      if (!activeTypes.has(typeName)) return;
      tTot[typeName] = (tTot[typeName] || 0) + (d[tk] || 0);
    });
  });

  const yearArr = YEARS.filter(y => activeYears.has(y) && (yTot[y] > 0));
  const diagArr = DIAGS.filter(d => activeDiags.has(d) && (dTot[d] > 0));
  const typeArrF = TYPES.filter(t => activeTypes.has(t) && (tTot[t] > 0));

  const x0 = PL, x2 = W - PR - NW, x1 = x0 + Math.round((x2 - x0 - NW) * 0.40) + NW;

  const yNodes = buildCol(yearArr, yTot, x0, NODE_YEAR);
  const dNodes = buildCol(diagArr, dTot, x1, NODE_DIAG);
  const tNodes = buildCol(typeArrF, tTot, x2, NODE_TYPE);

  nodes = [...yNodes, ...dNodes, ...tNodes];
  const nMap = {};
  nodes.forEach(n => nMap[n.key] = n);

  // ── Build links ──────────────────────────────────────────────────
  links = [];
  const offYR={}, offDI={}, offDO={}, offTI={};
  yearArr.forEach(y => offYR[y] = 0);
  diagArr.forEach(d => { offDI[d] = 0; offDO[d] = 0; });
  typeArrF.forEach(t => offTI[t] = 0);

  // Pass A: Year → Diag
  yearArr.forEach(yr => {
    const yn = nMap[yr];
    const col = YEAR_COL[YEARS.indexOf(yr)];
    diagArr.forEach(dg => {
      const dn = nMap[dg];
      const row = rows.find(d => d.Year === yr && d["Diagnosis code and description"] === dg);
      const val = row ? (row["Finished Admission Episodes"] || 0) : 0;
      if (!val) return;
      const swR = (val / (yTot[yr] || 1)) * yn.h;
      const twR = (val / (dTot[dg] || 1)) * dn.h;
      links.push({
        kind: "yd", yearKey: yr, label: `Year ${yr} → ${dg}`, val, col,
        sx: yn.x + NW, sy: yn.y + offYR[yr], swR, swV: Math.max(MIN_LINK, swR),
        tx: dn.x, ty: dn.y + offDI[dg], twR, twV: Math.max(MIN_LINK, twR),
        srcKey: yr, tgtKey: dg
      });
      offYR[yr] += swR; offDI[dg] += twR;
    });
  });

  // Pass B: Diag → Type
  const dtLinks = [];
  diagArr.forEach(dg => {
    const dn = nMap[dg];
    yearArr.forEach(yr => {
      const col = YEAR_COL[YEARS.indexOf(yr)];
      const row = rows.find(d => d.Year === yr && d["Diagnosis code and description"] === dg);
      if (!row) return;
      typeArrF.forEach(tp => {
        const ti = TYPES.indexOf(tp);
        const val = (row[TKEYS[ti]] || 0);
        if (!val) return;
        const swR = (val / (dTot[dg] || 1)) * dn.h;
        dtLinks.push({
          kind: "dt", yearKey: yr, label: `Year ${yr} · ${dg} → ${tp}`, val, col,
          sx: dn.x + NW, sy: dn.y + offDO[dg], swR, swV: Math.max(MIN_LINK, swR),
          tx: null, ty: null, srcKey: dg, tgtKey: tp, _tp: tp
        });
        offDO[dg] += swR;
      });
    });
  });

  const dtMap = {};
  dtLinks.forEach(lk => { dtMap[`${lk.srcKey}|${lk.yearKey}|${lk._tp}`] = lk; });

  yearArr.forEach(yr => {
    typeArrF.forEach(tp => {
      const tn = nMap[tp];
      diagArr.forEach(dg => {
        const lk = dtMap[`${dg}|${yr}|${tp}`];
        if (!lk) return;
        const twR = (lk.val / (tTot[tp] || 1)) * tn.h;
        lk.tx = tn.x; 
        lk.ty = tn.y + offTI[tp];
        lk.twR = twR; 
        lk.twV = Math.max(MIN_LINK, twR);
        offTI[tp] += twR;
      });
    });
  });

  dtLinks.filter(lk => lk.tx !== null).forEach(lk => links.push(lk));

  // ── DRAWING ──────────────────────────────────────────────────────
  const ctx = bgX; ctx.save();
  links.forEach(lk => { if (!isConnected(lk)) drawLink(ctx, lk, 0.06); });
  links.forEach(lk => { if (isConnected(lk)) drawLink(ctx, lk, 0.50); });

  ctx.font = "10px Segoe UI,sans-serif"; ctx.textAlign = "center"; ctx.fillStyle = "#444";
  [{x:x0+NW/2,t:"Year"},{x:x1+NW/2,t:"Diagnosis"},{x:x2+NW/2,t:"Admission Type"}]
    .forEach(h => ctx.fillText(h.t, h.x, PT-5));

  nodes.forEach(n => {
    const dim = highlightKey !== null && String(n.key) !== String(highlightKey);
    ctx.globalAlpha = dim ? 0.15 : 1;
    ctx.fillStyle = n.color;
    rRect(ctx, n.x, n.y, NW, Math.max(2, n.h), 2); ctx.fill();
    ctx.globalAlpha = 1;

    if (n.h < 6) return;
    ctx.fillStyle = dim ? "#2a2a2a" : "#bbb";
    ctx.font = "9px Segoe UI,sans-serif";
    const right = n.x > W/2;
    ctx.textAlign = right ? "left" : "right";
    const lx = right ? n.x+NW+4 : n.x-4;
    const ly = n.y+n.h/2+3;
    let label = String(n.key);
    if (n.h < 20) label = label.split(" ")[0];
    ctx.fillText(label, lx, ly);
  });
  ctx.restore();
  drawHover();
}

function isConnected(lk) {
  if (highlightKey === null) return true;
  
  if (typeof highlightKey === 'string') {
    const hk = highlightKey;
    return String(lk.srcKey) === hk || String(lk.tgtKey) === hk || String(lk.yearKey) === hk;
  }
  
  if (typeof highlightKey === 'object') {
    // Show the specific Year -> Diagnosis link AND all Diagnosis -> Type links for that pair
    const matchYD = (lk.kind === "yd" && lk.yearKey === highlightKey.yr && lk.tgtKey === highlightKey.dg);
    const matchDT = (lk.kind === "dt" && lk.yearKey === highlightKey.yr && lk.srcKey === highlightKey.dg);
    return matchYD || matchDT;
  }
  return false;
}

function drawLink(ctx, lk, alpha) {
  const {sx,sy,swV,tx,ty,twV,col}=lk;
  if (tx===null) return;
  const mx=(sx+tx)/2;
  ctx.save();
  ctx.globalAlpha=alpha;
  ctx.fillStyle=col;
  ctx.beginPath();
  ctx.moveTo(sx, sy);
  ctx.bezierCurveTo(mx,sy, mx,ty, tx,ty);
  ctx.lineTo(tx, ty+twV);
  ctx.bezierCurveTo(mx,ty+twV, mx,sy+swV, sx,sy+swV);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function drawHover() {
  fgX.clearRect(0,0,fgC.width,fgC.height);
  if (!hoverLink) return;
  drawLink(fgX, hoverLink, 0.90);
  // white edge highlight
  const {sx,sy,swV,tx,ty,twV}=hoverLink;
  if (tx===null) return;
  const mx=(sx+tx)/2;
  fgX.save();
  fgX.strokeStyle="#fff"; fgX.lineWidth=0.7; fgX.globalAlpha=0.28;
  fgX.beginPath();
  fgX.moveTo(sx,sy); fgX.bezierCurveTo(mx,sy,mx,ty,tx,ty);
  fgX.moveTo(sx,sy+swV); fgX.bezierCurveTo(mx,sy+swV,mx,ty+twV,tx,ty+twV);
  fgX.stroke(); fgX.restore();
}

function rRect(ctx,x,y,w,h,r) {
  r=Math.min(r,h/2,w/2);
  ctx.beginPath();
  ctx.moveTo(x+r,y); ctx.lineTo(x+w-r,y); ctx.quadraticCurveTo(x+w,y,x+w,y+r);
  ctx.lineTo(x+w,y+h-r); ctx.quadraticCurveTo(x+w,y+h,x+w-r,y+h);
  ctx.lineTo(x+r,y+h); ctx.quadraticCurveTo(x,y+h,x,y+h-r);
  ctx.lineTo(x,y+r); ctx.quadraticCurveTo(x,y,x+r,y); ctx.closePath();
}

// ── HIT TEST ──────────────────────────────────────────────────────────────
function hitNode(mx,my) {
  for (const n of nodes)
    if (mx>=n.x&&mx<=n.x+NW&&my>=n.y&&my<=n.y+n.h) return n;
  return null;
}

function cubicY(t,a,b,c,d) {
  const m=1-t;
  return m*m*m*a + 3*m*m*t*b + 3*m*t*t*c + t*t*t*d;
}

function inLink(lk,mx,my) {
  const {sx,sy,swV,tx,ty,twV}=lk;
  if (tx===null||mx<sx||mx>tx) return false;
  const t=(mx-sx)/(tx-sx);
  const mid=(sx+tx)/2;
  const topY=cubicY(t,sy,sy,ty,ty);
  const botY=cubicY(t,sy+swV,sy+swV,ty+twV,ty+twV);
  return my>=Math.min(topY,botY)-1 && my<=Math.max(topY,botY)+1;
}

// ── EVENTS ────────────────────────────────────────────────────────────────
const tip = document.getElementById("tip");

fgC.addEventListener("mousemove", e => {
  const r = fgC.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top;
  const nd = hitNode(mx, my);
  
  if (nd) {
    hoverLink = null; drawHover();
    tip.style.display = "block";
    tip.innerHTML = `<b>${nd.key}</b><br>Total Episodes: <b>${fmt(nd.val)}</b>`;
    moveTip(e); fgC.style.cursor = "pointer"; return;
  }

  let found = null;
  for (let i = links.length - 1; i >= 0; i--) {
    if (inLink(links[i], mx, my)) { found = links[i]; break; }
  }

  if (found !== hoverLink) { hoverLink = found; drawHover(); }

  if (found) {
    tip.style.display = "block";
    const col = found.col;
    let detailHtml = "";

    if (found.kind === "yd") {
      const row = RAW.find(d => d.Year === found.yearKey && d["Diagnosis code and description"] === found.tgtKey);
      if (row) {
        detailHtml = `<div style="margin-top:5px; border-top:1px solid #333; padding-top:5px; font-size:11px;">`;
        TKEYS.forEach((tk, i) => {
          const val = row[tk] || 0;
          const perc = ((val / found.val) * 100).toFixed(1);
          detailHtml += `• ${TYPES[i]}: <b>${fmt(val)}</b> <span style="color:#888">(${perc}%)</span><br>`;
        });
        detailHtml += `</div>`;
      }
      
      tip.innerHTML = `
        <span class="dot" style="background:${col}"></span>
        <b>${found.yearKey} → ${found.tgtKey}</b><br>
        Total: <b>${fmt(found.val)}</b>
        ${detailHtml}`;

    } else {
      const row = RAW.find(d => d.Year === found.yearKey && d["Diagnosis code and description"] === found.srcKey);
      const parentTotal = row ? row["Finished Admission Episodes"] : 0;
      const percOfDiag = parentTotal ? ((found.val / parentTotal) * 100).toFixed(1) : 0;

      tip.innerHTML = `
        <span class="dot" style="background:${col}"></span>
        <b>${found.srcKey} (${found.yearKey}) → ${found.tgtKey}</b><br>
        Episodes: <b>${fmt(found.val)}</b><br>
        <span style="font-size:11px; color:#888;">
          In ${found.yearKey}, <b>${percOfDiag}%</b> of all patients were admitted for  ${found.srcKey} conditions.<br> 
        </span>`;
    }

    moveTip(e); fgC.style.cursor = "crosshair";
  } else {
    tip.style.display = "none"; fgC.style.cursor = "default";
  }
});

fgC.addEventListener("mouseleave",()=>{
  tip.style.display="none"; hoverLink=null; drawHover();
});

fgC.addEventListener("click", e => {
  const r = fgC.getBoundingClientRect();
  const mx = e.clientX - r.left, my = e.clientY - r.top;
  
  const nd = hitNode(mx, my);
  if (nd) {
    highlightKey = (String(highlightKey) === String(nd.key)) ? null : String(nd.key);
    render();
    return;
  }

  let foundLk = null;
  for (let i = links.length - 1; i >= 0; i--) {
    if (inLink(links[i], mx, my)) { foundLk = links[i]; break; }
  }

  if (foundLk) {
    const yr = foundLk.yearKey;
    const dg = (foundLk.kind === "yd") ? foundLk.tgtKey : foundLk.srcKey;
    
    if (highlightKey && highlightKey.yr === yr && highlightKey.dg === dg) {
      highlightKey = null;
    } else {
      highlightKey = { yr, dg };
    }
    render();
  }
});
function moveTip(e){
  const tw=tip.offsetWidth,th=tip.offsetHeight;
  let lx=e.clientX+15,ly=e.clientY-th/2;
  if (lx+tw>window.innerWidth) lx=e.clientX-tw-15;
  if (ly<4) ly=4; if (ly+th>window.innerHeight) ly=window.innerHeight-th-4;
  tip.style.left=lx+"px"; tip.style.top=ly+"px";
}

window.addEventListener("resize",()=>{resize();render();});
resize();
requestAnimationFrame(()=>{resize();render();});
</script>
</body>
</html>"""

with open("alluvial_diagnosis.html","w",encoding="utf-8") as f:
    f.write(html)

print("Generated: alluvial_diagnosis.html")
print(f"Rows: {len(df)}  |  Years: {sorted(df['Year'].unique())}  |  Diagnoses: {df['Diagnosis code and description'].nunique()}")