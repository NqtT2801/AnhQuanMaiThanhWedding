# -*- coding: utf-8 -*-
"""
Generator for thiep-moi.html — a self-contained wedding-invitation name tool.

Reads quan.jpg, thanh.jpg (and optionally playfair.ttf) from this folder and
writes a single standalone thiep-moi.html with the images + font embedded as
base64. Re-run this whenever quan.jpg / thanh.jpg change.

    python build-thiep.py
"""
import base64, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))

# --- per-card geometry (image pixels), measured from the artwork ---------------
# cx/baseline = where the guest name is centered; the name sits just above the
# existing dotted line so the dots act as an underline. maxw = shrink-to-fit
# width; base = default font size (px in image space).
CARDS = {
    "quan":  dict(file="quan.jpg",  w=1102, h=897, cx=831, baseline=252, maxw=376, base=30, label="Quan"),
    "thanh": dict(file="thanh.jpg", w=1196, h=931, cx=900, baseline=241, maxw=411, base=32, label="Thanh"),
}

def b64_file(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")

def get_font_face():
    """Return @font-face CSS with the font embedded, or '' to fall back to Georgia."""
    ttf = os.path.join(HERE, "playfair.ttf")
    if not os.path.exists(ttf):
        url = "https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf"
        try:
            print("playfair.ttf not found, downloading...")
            urllib.request.urlretrieve(url, ttf)
        except Exception as e:
            print("  font download failed (%s); using Georgia fallback." % e)
            return ""
    data = b64_file(ttf)
    print("embedding font (%d KB base64)" % (len(data) // 1024))
    return ("@font-face{font-family:'Playfair Display';"
            "src:url(data:font/ttf;base64,%s) format('truetype');"
            "font-weight:100 900;font-style:normal;font-display:swap;}" % data)

# --- HTML template (placeholders @@...@@ filled below) -------------------------
TEMPLATE = r"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tạo thiệp mời cưới · Anh Quân & Mai Thanh</title>
<style>
@@FONT_FACE@@
:root{--wine:#7a1f22;--paper:#f4f1ec;}
*{box-sizing:border-box}
body{margin:0;font-family:'Segoe UI',Roboto,Arial,sans-serif;background:var(--paper);color:#222}
header{background:var(--wine);color:#fff;padding:18px 20px;text-align:center}
header h1{margin:0;font-family:'Playfair Display',Georgia,serif;font-weight:600;font-size:23px}
header p{margin:7px 0 0;opacity:.9;font-size:13px}
.tabs{display:flex;gap:8px;justify-content:center;margin:18px 12px 6px;flex-wrap:wrap}
.tab{padding:10px 20px;border:1px solid #d8cfc4;background:#fff;border-radius:999px;cursor:pointer;font-size:15px}
.tab.active{background:var(--wine);color:#fff;border-color:var(--wine)}
.wrap{max-width:1000px;margin:0 auto;padding:6px 16px 48px}
.card-form{display:none}
.card-form.active{display:block}
.controls{display:flex;flex-wrap:wrap;gap:16px 26px;align-items:flex-end;background:#fff;border:1px solid #eadfd3;border-radius:12px;padding:18px;margin:14px 0}
.controls label{font-size:13px;color:#555;display:flex;flex-direction:column;gap:6px}
.controls input[type=text]{font-size:16px;padding:10px 12px;border:1px solid #cbb9a6;border-radius:8px;min-width:300px;font-family:inherit}
.controls input[type=range]{width:170px}
.row{display:flex;align-items:center;gap:9px;font-size:13px;color:#555}
.swatch{width:26px;height:26px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 1px #bbb;cursor:pointer}
.swatch.sel{box-shadow:0 0 0 2px #333}
.canvas-box{background:#fff;border:1px solid #eadfd3;border-radius:12px;padding:12px;text-align:center}
canvas{max-width:100%;height:auto;box-shadow:0 2px 14px rgba(0,0,0,.13);border-radius:2px}
.actions{margin-top:14px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.btn{background:var(--wine);color:#fff;border:none;padding:13px 28px;font-size:16px;border-radius:8px;cursor:pointer}
.btn:hover{background:#641619}
.hint{font-size:13px;color:#777}
</style>
</head>
<body>
<header>
  <h1>Thiệp mời cưới · Anh Quân &amp; Mai Thanh</h1>
  <p>Chọn thiệp → nhập tên khách mời → bấm “Tải ảnh xuống” → gửi qua Messenger</p>
</header>

<div class="tabs">
  <div class="tab active" data-card="quan">Thiệp Quân — Hà Nội</div>
  <div class="tab" data-card="thanh">Thiệp Thanh — Hưng Yên</div>
</div>

<div class="wrap">
@@FORMS@@
</div>

<script>
const CARDS = @@CARDS_JSON@@;
const IMG = @@IMG_JSON@@;
const state = {};
const images = {};
Object.keys(CARDS).forEach(function(k){ state[k]={name:"",size:CARDS[k].base,color:"#2b2b2b"}; });

function loadImages(){
  return Promise.all(Object.keys(IMG).map(function(k){
    return new Promise(function(res,rej){
      const im=new Image(); im.onload=function(){images[k]=im;res();}; im.onerror=rej; im.src=IMG[k];
    });
  }));
}
function fontStr(s){ return "500 "+s+"px 'Playfair Display', Georgia, 'Times New Roman', serif"; }
function fitSize(ctx, text, cfg, desired){
  let s=desired; ctx.font=fontStr(s);
  while(s>16 && ctx.measureText(text).width>cfg.maxw){ s--; ctx.font=fontStr(s); }
  return s;
}
function draw(card){
  const cfg=CARDS[card], st=state[card];
  const cv=document.getElementById('cv-'+card), ctx=cv.getContext('2d');
  cv.width=cfg.w; cv.height=cfg.h;
  ctx.clearRect(0,0,cfg.w,cfg.h);
  if(images[card]) ctx.drawImage(images[card],0,0,cfg.w,cfg.h);
  const name=(st.name||"").trim();
  if(name){
    ctx.textAlign='center'; ctx.textBaseline='alphabetic'; ctx.fillStyle=st.color;
    const s=fitSize(ctx,name,cfg,st.size); ctx.font=fontStr(s);
    ctx.fillText(name, cfg.cx, cfg.baseline);
  }
}
function sanitize(s){
  if(!s) return "khach-moi";
  s=s.replace(/đ/g,'d').replace(/Đ/g,'D').normalize('NFD');
  var out="";
  for(var i=0;i<s.length;i++){ var c=s.charCodeAt(i); if(c>=0x300 && c<=0x36f) continue; out+=s[i]; }
  out=out.replace(/[^A-Za-z0-9]+/g,'_').replace(/^_+|_+$/g,'');
  return out||"khach-moi";
}
function download(card){
  draw(card);
  const cv=document.getElementById('cv-'+card);
  cv.toBlob(function(blob){
    const a=document.createElement('a');
    a.download="Thiep-"+CARDS[card].label+"-"+sanitize(state[card].name)+".png";
    a.href=URL.createObjectURL(blob);
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function(){URL.revokeObjectURL(a.href);},1500);
  }, 'image/png');
}
function initCard(card){
  const cfg=CARDS[card];
  const nameInp=document.getElementById('name-'+card);
  const sizeInp=document.getElementById('size-'+card);
  sizeInp.value=cfg.base;
  nameInp.addEventListener('input',function(e){state[card].name=e.target.value;draw(card);});
  sizeInp.addEventListener('input',function(e){state[card].size=+e.target.value;draw(card);});
  document.querySelectorAll('.swatch[data-card="'+card+'"]').forEach(function(sw){
    sw.addEventListener('click',function(){
      state[card].color=sw.dataset.color;
      document.querySelectorAll('.swatch[data-card="'+card+'"]').forEach(function(x){x.classList.remove('sel');});
      sw.classList.add('sel'); draw(card);
    });
  });
  document.getElementById('dl-'+card).addEventListener('click',function(){download(card);});
}
document.querySelectorAll('.tab').forEach(function(t){
  t.addEventListener('click',function(){
    document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('active');});
    document.querySelectorAll('.card-form').forEach(function(x){x.classList.remove('active');});
    t.classList.add('active');
    document.getElementById('form-'+t.dataset.card).classList.add('active');
  });
});
Object.keys(CARDS).forEach(initCard);
loadImages().then(function(){
  function go(){ Object.keys(CARDS).forEach(draw); }
  if(document.fonts && document.fonts.load){
    document.fonts.load("500 30px 'Playfair Display'").catch(function(){}).then(function(){
      return document.fonts.ready;
    }).then(go);
  } else { go(); }
}).catch(function(e){ console.error(e); alert("Không tải được ảnh thiệp."); });
</script>
</body>
</html>
"""

FORM_TMPL = r"""  <div class="card-form @@ACTIVE@@" id="form-@@CARD@@">
    <div class="controls">
      <label>Tên khách mời
        <input type="text" id="name-@@CARD@@" placeholder="@@PLACEHOLDER@@" autocomplete="off">
      </label>
      <label>Cỡ chữ
        <input type="range" id="size-@@CARD@@" min="16" max="46" step="1">
      </label>
      <div class="row">Màu chữ:
        <span class="swatch sel" data-card="@@CARD@@" data-color="#2b2b2b" style="background:#2b2b2b" title="Đen"></span>
        <span class="swatch" data-card="@@CARD@@" data-color="#7a1f22" style="background:#7a1f22" title="Đỏ đô"></span>
        <span class="swatch" data-card="@@CARD@@" data-color="#c20e2f" style="background:#c20e2f" title="Đỏ tươi"></span>
      </div>
    </div>
    <div class="canvas-box"><canvas id="cv-@@CARD@@"></canvas></div>
    <div class="actions">
      <button class="btn" id="dl-@@CARD@@">⬇  Tải ảnh xuống</button>
      <span class="hint">Ảnh xuất ra giữ nguyên cả 2 mặt thiệp, đúng kích thước gốc (PNG).</span>
    </div>
  </div>
"""

def main():
    import json
    cfg_for_js, img_for_js, forms = {}, {}, []
    placeholders = {"quan": "VD: Anh Nguyễn Văn A & Gia đình",
                    "thanh": "VD: Chị Trần Thị Bích Ngọc"}
    for i, (card, c) in enumerate(CARDS.items()):
        path = os.path.join(HERE, c["file"])
        if not os.path.exists(path):
            sys.exit("Missing image: %s" % path)
        img_for_js[card] = "data:image/jpeg;base64," + b64_file(path)
        cfg_for_js[card] = {k: c[k] for k in ("w", "h", "cx", "baseline", "maxw", "base", "label")}
        forms.append(FORM_TMPL
                     .replace("@@ACTIVE@@", "active" if i == 0 else "")
                     .replace("@@PLACEHOLDER@@", placeholders.get(card, ""))
                     .replace("@@CARD@@", card))
        print("embedded %s (%d KB base64)" % (c["file"], len(img_for_js[card]) // 1024))

    html = (TEMPLATE
            .replace("@@FONT_FACE@@", get_font_face())
            .replace("@@FORMS@@", "\n".join(forms))
            .replace("@@CARDS_JSON@@", json.dumps(cfg_for_js, ensure_ascii=False))
            .replace("@@IMG_JSON@@", json.dumps(img_for_js)))

    out = os.path.join(HERE, "thiep-moi.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("\nWROTE %s  (%d KB)" % (out, os.path.getsize(out) // 1024))

    # Also emit deploy/index.html for static hosting (Netlify Drop / GitHub Pages / etc.)
    deploy_dir = os.path.join(HERE, "deploy")
    os.makedirs(deploy_dir, exist_ok=True)
    idx = os.path.join(deploy_dir, "index.html")
    with open(idx, "w", encoding="utf-8") as f:
        f.write(html)
    print("WROTE %s  (%d KB)" % (idx, os.path.getsize(idx) // 1024))

if __name__ == "__main__":
    main()
