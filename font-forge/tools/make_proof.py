"""make_proof.py —— 生成离线试排工具（单文件、内嵌字体、双击即开）

    python tools/make_proof.py
"""
import base64
import glob
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))

from fontTools.ttLib import TTFont


def to_woff2_bytes(path):
    f = TTFont(path)
    buf = io.BytesIO()
    f.flavor = 'woff2'
    f.save(buf)
    return buf.getvalue()


def font_metrics(path):
    f = TTFont(path)
    hhea = f['hhea']
    os2 = f['OS/2']
    return dict(upm=f['head'].unitsPerEm, cap=getattr(os2, 'sCapHeight', 700),
                xh=getattr(os2, 'sxHeight', 500), asc=hhea.ascent,
                desc=hhea.descent)


def collect():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'dist', '*.ttf'))):
        base = os.path.basename(p)
        pid = base.split('-')[0]
        rep_path = os.path.join(ROOT, 'dist', '%s-report.json' % pid)
        meta = {}
        if os.path.exists(rep_path):
            meta = json.load(open(rep_path, encoding='utf-8'))
        preset_path = os.path.join(ROOT, 'presets')
        cn, concept = '', ''
        for pj in glob.glob(os.path.join(preset_path, '*.json')):
            d = json.load(open(pj, encoding='utf-8'))
            if d.get('id') == pid:
                cn, concept = d.get('family_cn', ''), d.get('concept', '')
        data = to_woff2_bytes(p)
        out.append(dict(
            id=pid, file=base,
            name=os.path.splitext(base)[0],
            cn=cn, concept=concept,
            b64=base64.b64encode(data).decode('ascii'),
            metrics=font_metrics(p),
            chars=meta.get('chars', 0), kern=meta.get('kerning_pairs', 0),
            size=meta.get('size_kb', 0),
        ))
    return out


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>1957 字体工坊 · 试排与校样</title>
<style>
  :root{
    --bg:#F7F6F3; --panel:#FFFFFF; --ink:#141414; --muted:#7A7672;
    --line:#E2DFD9; --line2:#EFECE6; --accent:#C1442D; --accent-soft:#F6E7E2;
    --guide-cap:#5B8DEF; --guide-x:#7FB069; --guide-base:#D64545;
    --shadow:0 1px 2px rgba(20,20,20,.04), 0 8px 24px rgba(20,20,20,.05);
  }
  [data-theme="dark"]{
    --bg:#0E0E10; --panel:#16161A; --ink:#EDEBE6; --muted:#8B8781;
    --line:#2A2A30; --line2:#1F1F24; --accent:#E4674C; --accent-soft:#2A1A16;
    --guide-cap:#6D9BF5; --guide-x:#8FC276; --guide-base:#E4674C;
    --shadow:0 1px 2px rgba(0,0,0,.5), 0 8px 28px rgba(0,0,0,.45);
  }
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{
    background:var(--bg); color:var(--ink);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",
                "Hiragino Sans GB","Microsoft YaHei",sans-serif;
    font-size:14px; line-height:1.6; -webkit-font-smoothing:antialiased;
  }
  .wrap{max-width:1280px;margin:0 auto;padding:28px 28px 80px}

  header{display:flex;align-items:flex-end;justify-content:space-between;
    gap:24px;padding-bottom:18px;border-bottom:1px solid var(--line);flex-wrap:wrap}
  .brand{display:flex;align-items:baseline;gap:14px}
  .brand h1{margin:0;font-size:19px;font-weight:650;letter-spacing:.01em}
  .brand .tag{font-size:12px;color:var(--muted);letter-spacing:.14em;text-transform:uppercase}
  .head-right{display:flex;align-items:center;gap:10px}
  .badge{font-size:11.5px;color:var(--muted);border:1px solid var(--line);
    padding:4px 9px;border-radius:999px;white-space:nowrap}

  .bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:20px 0 14px}
  .seg{display:inline-flex;background:var(--line2);border-radius:9px;padding:3px;gap:2px}
  .seg button{
    appearance:none;border:0;background:transparent;color:var(--muted);
    font:inherit;font-size:13px;padding:6px 13px;border-radius:7px;cursor:pointer;
    transition:.15s;
  }
  .seg button[aria-selected="true"]{background:var(--panel);color:var(--ink);
    box-shadow:0 1px 3px rgba(0,0,0,.08);font-weight:550}

  .grid2{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:22px;align-items:start}
  @media (max-width:940px){.grid2{grid-template-columns:1fr}}

  .stage{background:var(--panel);border:1px solid var(--line);border-radius:14px;
    box-shadow:var(--shadow);overflow:hidden}
  .stage-top{display:flex;justify-content:space-between;align-items:center;
    padding:10px 14px;border-bottom:1px solid var(--line2);gap:12px;flex-wrap:wrap}
  .stage-top .meta{font-size:12px;color:var(--muted);display:flex;gap:14px;flex-wrap:wrap}
  .stage-top .meta b{color:var(--ink);font-weight:600}

  .sheet{padding:44px 40px;min-height:340px;outline:none}
  .sheet:focus{background:linear-gradient(0deg,transparent,transparent)}
  .sheet .run{white-space:pre-wrap;word-break:break-word}
  .sheet .para{margin:0}

  .panel{background:var(--panel);border:1px solid var(--line);border-radius:14px;
    padding:16px 16px 18px;box-shadow:var(--shadow);position:sticky;top:16px}
  .panel h3{margin:0 0 14px;font-size:11.5px;letter-spacing:.14em;
    text-transform:uppercase;color:var(--muted);font-weight:600}
  .row{margin-bottom:13px}
  .row label{display:flex;justify-content:space-between;align-items:baseline;
    font-size:12.5px;color:var(--muted);margin-bottom:6px}
  .row label b{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}
  input[type=range]{width:100%;accent-color:var(--accent);height:18px}
  .chips{display:flex;flex-wrap:wrap;gap:6px}
  .chips button{appearance:none;font:inherit;font-size:12.5px;padding:5px 10px;
    border-radius:7px;border:1px solid var(--line);background:transparent;
    color:var(--muted);cursor:pointer}
  .chips button[aria-pressed="true"]{background:var(--ink);color:var(--bg);
    border-color:var(--ink)}
  .fams{display:flex;flex-direction:column;gap:8px}
  .fam{display:block;text-align:left;border:1px solid var(--line);border-radius:10px;
    padding:10px 12px;background:transparent;cursor:pointer;color:inherit;font:inherit}
  .fam[aria-pressed="true"]{border-color:var(--accent);background:var(--accent-soft)}
  .fam .n{font-size:14px;font-weight:600;display:flex;justify-content:space-between;gap:8px}
  .fam .n span{font-family:var(--f);font-size:15px}
  .fam .d{font-size:11.5px;color:var(--muted);margin-top:2px;line-height:1.45}

  /* 网格校样 */
  .cells{display:grid;grid-template-columns:repeat(auto-fill,minmax(124px,1fr));
    gap:1px;background:var(--line2)}
  .cell{position:relative;background:var(--panel);height:172px;overflow:hidden}
  .cell .ch{position:absolute;left:0;right:0;top:26px;text-align:center;line-height:1}
  .cell .lab{position:absolute;top:6px;left:8px;font-size:10.5px;color:var(--muted);
    font-family:ui-monospace,monospace}
  .cell .g{position:absolute;left:0;right:0;height:1px;pointer-events:none}
  .cell .vb{position:absolute;top:0;bottom:0;width:1px;pointer-events:none}
  .uline{background:var(--guide-base);opacity:.55}
  .cline{background:var(--guide-cap);opacity:.5}
  .xline{background:var(--guide-x);opacity:.5}
  .side{background:var(--line);opacity:.9}

  /* 字偶 / 字号阶梯 */
  .pairs{padding:8px 16px 20px;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:2px}
  .pair{padding:10px 6px;text-align:center;border-bottom:1px solid var(--line2)}
  .pair .v{font-size:44px;line-height:1.1}
  .pair .k{font-size:10.5px;color:var(--muted);font-family:ui-monospace,monospace;margin-top:2px}
  .ramp{padding:26px 34px 34px}
  .ramp .r{display:flex;align-items:baseline;gap:16px;padding:6px 0;
    border-bottom:1px solid var(--line2)}
  .ramp .r .s{font-size:11px;color:var(--muted);width:44px;flex:none;
    font-family:ui-monospace,monospace}
  .ramp .r .t{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

  .foot{margin-top:22px;font-size:12px;color:var(--muted);display:flex;
    justify-content:space-between;gap:16px;flex-wrap:wrap}
  .foot a{color:var(--accent);text-decoration:none;border-bottom:1px solid currentColor}
  .missing{background:var(--accent-soft);color:var(--accent);
    border-radius:3px;padding:0 2px}
  .hidden{display:none !important}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <h1>字体试排与校样</h1>
      <div class="tag">1957 Type Workshop</div>
    </div>
    <div class="head-right">
      <span class="badge" id="fmeta">—</span>
      <button class="chips" style="border:1px solid var(--line);border-radius:8px;
        background:transparent;color:var(--muted);padding:5px 10px;cursor:pointer"
        id="theme">深色</button>
    </div>
  </header>

  <div class="bar">
    <div class="seg" id="modes">
      <button data-mode="free" aria-selected="true">自由试排</button>
      <button data-mode="grid" aria-selected="false">网格校样</button>
      <button data-mode="pairs" aria-selected="false">字偶对照</button>
      <button data-mode="ramp" aria-selected="false">字号阶梯</button>
    </div>
    <label class="badge" style="cursor:pointer">
      载入本地字体
      <input type="file" id="file" accept=".ttf,.otf,.woff,.woff2" class="hidden">
    </label>
    <span class="badge" id="hint">双击文字即可编辑 · 字体与文字都在本机处理</span>
  </div>

  <div class="grid2">
    <div class="stage">
      <div class="stage-top">
        <div class="meta">
          <span>字体 <b id="m-name">—</b></span>
          <span>字符 <b id="m-chars">—</b></span>
          <span>字偶 <b id="m-kern">—</b></span>
          <span>文件 <b id="m-size">—</b></span>
        </div>
        <div class="meta" id="m-concept"></div>
      </div>

      <div id="view-free" class="sheet">
        <div class="run" id="free-run" contenteditable="true" spellcheck="false"></div>
      </div>

      <div id="view-grid" class="cells hidden"></div>
      <div id="view-pairs" class="pairs hidden"></div>
      <div id="view-ramp" class="ramp hidden"></div>
    </div>

    <aside class="panel">
      <h3>字体家族</h3>
      <div class="fams" id="fams"></div>

      <h3 style="margin-top:20px">排版参数</h3>
      <div class="row">
        <label>字号 <b><span id="v-size">120</span> px</b></label>
        <input type="range" id="size" min="10" max="220" value="120" step="1">
      </div>
      <div class="row">
        <label>行距 <b><span id="v-lh">1.28</span></b></label>
        <input type="range" id="lh" min="0.8" max="2.2" value="1.28" step="0.01">
      </div>
      <div class="row">
        <label>字距 <b><span id="v-tr">0</span> ‰</b></label>
        <input type="range" id="tr" min="-80" max="200" value="0" step="1">
      </div>
      <div class="row">
        <label>段距 <b><span id="v-pg">0.85</span></b></label>
        <input type="range" id="pg" min="0" max="3" value="0.85" step="0.05">
      </div>
      <div class="row">
        <label>版心宽 <b><span id="v-w">100</span>%</b></label>
        <input type="range" id="w" min="30" max="100" value="100" step="1">
      </div>
      <div class="row">
        <label>对齐</label>
        <div class="chips" id="align">
          <button data-a="left" aria-pressed="true">左</button>
          <button data-a="center" aria-pressed="false">居中</button>
          <button data-a="right" aria-pressed="false">右</button>
          <button data-a="justify" aria-pressed="false">两端</button>
        </div>
      </div>
      <div class="row">
        <label>辅助线</label>
        <div class="chips" id="guides">
          <button data-g="base" aria-pressed="true">基线</button>
          <button data-g="cap" aria-pressed="false">大写线</button>
          <button data-g="x" aria-pressed="false">小写线</button>
          <button data-g="box" aria-pressed="false">字面框</button>
        </div>
      </div>
    </aside>
  </div>

  <div class="foot">
    <div>本页内嵌字体，可离线双击打开；本地载入的字体不会上传到任何服务器。</div>
    <div id="license">—</div>
  </div>
</div>

<script>
const FONTS = __FONT_DATA__;
const SAMPLES = [
  "1957 DESIGN CENTER",
  "设计是看得见的思考",
  "Hamburgefonstiv",
  "The quick brown fox jumps over the lazy dog. 0123456789",
  "Pack my box with five dozen liquor jugs.",
  "QUICK ZEPHYR · 1957文创",
];
const PAIRS = [["A","V"],["A","W"],["A","Y"],["A","T"],["T","o"],["T","a"],["T","."],
  ["Y","o"],["Y","a"],["L","T"],["L","Y"],["P","o"],["F","o"],["R","o"],["V","o"],
  ["W","a"],["K","o"],["r","."],["v","a"],["w","o"],["H","H"],["o","o"],["n","n"],
  ["T","h"],["f","i"],["1","0"],["4","7"],["9","5"]];

const state = { font: 0, size: 120, lh: 1.28, tr: 0, pg: 0.85, w: 100,
                align: 'left', mode: 'free',
                guides: {base:true, cap:false, x:false, box:false} };

let localFaces = {};   // 本地载入字体
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];

function fam(f){ return `1957${f.id[0].toUpperCase()}${f.id.slice(1)}`; }

function loadFaces(){
  FONTS.forEach((f,i)=>{
    f.family = 'F'+i;
    const style = document.createElement('style');
    style.textContent = `@font-face{font-family:"F${i}";src:url(data:font/woff2;base64,${f.b64}) format("woff2");font-display:block;}`;
    document.head.appendChild(style);
  });
}
function css(extra){
  const f = FONTS[state.font];
  return {
    fontFamily: f.family,
    fontSize: state.size+'px',
    lineHeight: state.lh,
    letterSpacing: (state.tr/1000*state.size)+'px',
  };
}

function renderFams(){
  const box = $('#fams'); box.innerHTML='';
  FONTS.forEach((f,i)=>{
    const b = document.createElement('button');
    b.className='fam'; b.setAttribute('aria-pressed', i===state.font);
    b.innerHTML = `<div class="n"><span style="font-family:'${f.family||('F'+i)}'">${f.name.split('-')[0].toUpperCase()} ${(f.name.split('-')[1]||'')}</span>
      <em style="font-style:normal;color:var(--muted);font-size:11.5px">${f.cn||''}</em></div>
      <div class="d">${f.concept||''}</div>`;
    b.onclick = ()=>{ state.font=i; refresh(); };
    box.appendChild(b);
  });
}

function renderFree(){
  const el = $('#free-run');
  Object.assign(el.style, css());
  el.style.textAlign = state.align;
  el.style.maxWidth = state.w+'%';
  el.style.margin = state.align==='left' ? '0 auto 0 0' : '0 auto';
  el.style.paddingBottom = '0';
  const lines = getText().split('\n');
  el.innerHTML = lines.map(t=>`<p class="para" style="margin:0 0 ${state.pg}em">${escapeHTML(t)||'&nbsp;'}</p>`).join('');
  applyGuides();
}

function escapeHTML(s){ return s.replace(/[&<>]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }
let customText = null;
function getText(){ return customText ?? SAMPLES.join('\n'); }

function applyGuides(){
  $$('.guide-el').forEach(e=>e.remove());
  const el = $('#free-run');
  const f = FONTS[state.font]; if(!f) return;
  const u = f.metrics.upm, px = state.size;
  const base = el.getBoundingClientRect(), host = base;
  const first = el.firstElementChild; if(!first) return;
  const r = first.getBoundingClientRect();
  const bottom = r.bottom;
  const add = (cls, y, vertical=false)=>{
    const d = document.createElement('div');
    d.className='guide-el';
    d.style.cssText = `position:absolute;background:var(--guide-${cls});opacity:.6;pointer-events:none;`;
    if(vertical){ d.style.cssText += `top:${r.top-base.top}px;height:${r.height}px;width:1px;left:${y}px;`; }
    else { d.style.cssText += `left:0;right:0;height:1px;top:${y}px;`; }
    el.style.position='relative'; el.appendChild(d);
  };
  if(state.guides.base) add('base', bottom-base.top);
  if(state.guides.cap) add('cap', bottom-base.top - f.metrics.cap/u*px*state.lh);
  if(state.guides.x) add('x', bottom-base.top - f.metrics.xh/u*px*state.lh);
}

function renderGrid(){
  const box = $('#view-grid');
  const f = FONTS[state.font];
  const m = f.metrics, u = m.upm, F = 96, TOP = 26;
  const contentH = (m.asc - m.desc)/u*F;
  const baseline = TOP + m.asc/u*F + (F - contentH)/2;
  const capY = baseline - m.cap/u*F;
  const xY = baseline - m.xh/u*F;
  const chars = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'];
  box.innerHTML = chars.map(c=>{
    const g = [];
    if(state.guides.base) g.push(`<div class="g uline" style="top:${baseline}px"></div>`);
    if(state.guides.cap)  g.push(`<div class="g cline" style="top:${capY}px"></div>`);
    if(state.guides.x)    g.push(`<div class="g xline" style="top:${xY}px"></div>`);
    if(state.guides.box)  g.push(`<div class="vb side" style="left:10%"></div><div class="vb side" style="right:10%"></div>`);
    return `<div class="cell"><div class="lab">${c}</div>${g.join('')}
      <div class="ch" style="font-family:'${f.family}';font-size:${F}px">${c}</div></div>`;
  }).join('');
}

function renderPairs(){
  const box = $('#view-pairs');
  box.innerHTML = PAIRS.map(([a,b])=>
    `<div class="pair"><div class="v" style="font-family:'${FONTS[state.font].family}'">${a}${b}</div>
     <div class="k">${a}+${b}</div></div>`).join('');
}

function renderRamp(){
  const box = $('#view-ramp');
  const sizes = [96,72,56,42,32,24,18,14,12];
  const t = 'Handgloves 1957 设计中心';
  box.innerHTML = sizes.map(s=>
    `<div class="r"><div class="s">${s}</div>
      <div class="t" style="font-family:'${FONTS[state.font].family}';font-size:${s}px;line-height:1.2">${t}</div></div>`).join('');
}

function refresh(){
  const f = FONTS[state.font] || null;
  if(f){
    $('#fmeta').textContent = `${f.name} · ${f.chars} 字符 · ${f.size} KB`;
    $('#m-name').textContent = f.name;
    $('#m-chars').textContent = f.chars;
    $('#m-kern').textContent = f.kern;
    $('#m-size').textContent = f.size+' KB';
    $('#m-concept').textContent = f.concept||'';
  }
  renderFams();
  if(state.mode==='free'){ $('#view-free').classList.remove('hidden'); }
  else $('#view-free').classList.add('hidden');
  ['grid','pairs','ramp'].forEach(k=>$('#view-'+k).classList.toggle('hidden', state.mode!==k));
  renderFree();
  if(state.mode==='grid') renderGrid();
  if(state.mode==='pairs') renderPairs();
  if(state.mode==='ramp') renderRamp();
}

// ---- 交互
$$('#modes button').forEach(b=>b.onclick=()=>{
  state.mode=b.dataset.mode;
  $$('#modes button').forEach(x=>x.setAttribute('aria-selected', x===b));
  refresh();
});
const bind = (id, key, fmt, div=1)=>{
  const el=$('#'+id);
  el.oninput=()=>{ state[key]=parseFloat(el.value)/div;
    const lab = {size:'v-size',lh:'v-lh',tr:'v-tr',pg:'v-pg',w:'v-w'}[id];
    if(lab) $('#'+lab).textContent = fmt(state[key]);
    refresh(); };
};
bind('size','size', v=>v);
bind('lh','lh', v=>v.toFixed(2));
bind('tr','tr', v=>v);
bind('pg','pg', v=>v.toFixed(2));
bind('w','w', v=>v);
$$('#align button').forEach(b=>b.onclick=()=>{
  state.align=b.dataset.a; $$('#align button').forEach(x=>x.setAttribute('aria-pressed', x===b)); refresh();
});
$$('#guides button').forEach(b=>b.onclick=()=>{
  const k=b.dataset.g; state.guides[k]=!state.guides[k];
  b.setAttribute('aria-pressed', state.guides[k]); refresh();
});
$('#theme').onclick=()=>{
  const dark = document.documentElement.dataset.theme==='dark';
  document.documentElement.dataset.theme = dark ? 'light' : 'dark';
  $('#theme').textContent = dark ? '深色' : '浅色';
};
$('#file').onchange = e=>{
  const f = e.target.files[0]; if(!f) return;
  const url = URL.createObjectURL(f);
  const face = new FontFace('LocalFont', `url(${url})`);
  face.load().then(fc=>{
    document.fonts.add(fc);
    FONTS.push({id:'local', family:'LocalFont', name:f.name.replace(/\.\w+$/,''), cn:'本地字体',
      concept:'本地载入，未做工程验收', b64:'', metrics:{upm:1000,cap:700,xh:500,asc:730,desc:-210},
      chars:'—', kern:'—', size:(f.size/1024).toFixed(0)});
    state.font = FONTS.length-1; refresh();
  }).catch(()=>alert('这个字体文件无法解析，换一个 TTF / OTF / WOFF2 试试。'));
};
$('#free-run').addEventListener('input', ()=>{ customText = $('#free-run').innerText; });
addEventListener('resize', ()=>{ if(state.mode==='free') applyGuides(); });

loadFaces();
setTimeout(refresh, 120);
</script>
</body>
</html>
"""


def main():
    fonts = collect()
    if not fonts:
        print('dist 里没有字体')
        return
    html = TEMPLATE.replace('__FONT_DATA__', json.dumps(fonts, ensure_ascii=False))
    out = os.path.join(ROOT, 'dist', 'proof.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('%s  %.0f KB  内嵌 %d 款' % (out, os.path.getsize(out) / 1024, len(fonts)))


if __name__ == '__main__':
    main()
