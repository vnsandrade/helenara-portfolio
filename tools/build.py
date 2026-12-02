#!/usr/bin/env python3
"""Gera o site público do portfólio de Helenara Andrade a partir do Database.

Uso:
  python3 tools/build.py --db DIR_DO_SNAPSHOT --media DIR_DAS_FOTOS --out docs [--artifact]

--db     pasta com o snapshot do Database (subpastas obras/, novas/, edicoes/, fotos/, site/,
         cada uma com um JSON por documento). Fica FORA do repositório: contém preço, notas e local.
--media  pasta com as fotos de origem, uma por chave: <chave>.jpg
         (chaves das obras antigas: "01".."33", "f01".."f24", "26-b"; das novas: id do asset)
--out    pasta de saída do site (docs/ no repositório publicado pelo GitHub Pages)

Só sai do Database o que é público: título, ano, série, técnica, materiais, medidas, fotos
e se a obra foi vendida. Preço, notas e local nunca são escritos no site.
"""
import argparse, glob, html, json, os, re, unicodedata
from PIL import Image, ImageOps

ARTISTA = {
    "nome": "Helenara Andrade",
    "local": "Curitiba, Brasil",
    "whats": "5541991652920",
    "fone": "+55 41 99165 2920",
    "email": "helenara3@gmail.com",
    "insta": "helenarandrade",
}
STATEMENT = [
    "Minha pesquisa artística parte da investigação do comportamento da matéria na pintura.",
    "Trabalho com tintas acrílicas e a óleo, resinas e minerais, como óxidos, quartzo e mica. Exploro diferentes proporções, diluições e densidades, observando como esses materiais interagem entre si e respondem aos movimentos de pincéis, espátulas e outros instrumentos.",
    "O comportamento da matéria orienta a construção da composição. Por meio de depósitos, arrastos e sobreposições, acompanho os deslocamentos, as resistências e as transformações que surgem durante o processo. As camadas ora preservam seus limites, ora se misturam, revelando novas possibilidades pictóricas.",
    "Minha pintura se desenvolve no diálogo entre intenção, experimentação e acaso. Cada trabalho resulta de um processo de observação e de decisões que se reorganizam à medida que a matéria reage.",
]
CV = [
    ("Formação", [
        "Design de Interiores, Universidade Positivo, 2016",
        "Processo Criativo, Juliana dos Santos, Instituto Tomie Ohtake",
        "Mentoria Negócios de Arte, Adriana Braga",
        "Arte e Mercado, Escola Nano de Art Market",
    ]),
    ("Exposições individuais", [
        "2025 · Strata, Curitiba (PR). Curadoria de João Paulo Carvalho",
        "2023 · Rastros, Curitiba (PR). Curadoria de João Paulo Carvalho",
    ]),
    ("Exposições coletivas", [
        "2026 · Beyond Translations, Nova York, EUA",
        "2024 · Diálogos para o Planeta G20, Rio de Janeiro, Brasil",
        "2024 · Empower Her Art Forum, Cairo, Egito",
        "2024 · When Art Meets Carnival, Rio de Janeiro, Brasil",
        "2023 · Miami Art Week, Miami, EUA",
        "2023 · Revival, Nova York, EUA",
    ]),
]
TEC_PUBLICA = {"Acrílica sobre tela": "Acrílica sobre tela", "Tinta Acrílica": "Acrílica sobre tela",
               "Tinta Óleo": "Óleo sobre tela", "Técnica mista": "Técnica mista", "Colagem": "Colagem"}

e = lambda s: html.escape(str(s or ""), quote=True)
fmt = lambda x: (("%g" % float(x)).replace(".", ","))


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "obra"


def load_col(db, name):
    out = {}
    for f in glob.glob(os.path.join(db, name, "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        out[os.path.basename(f)[:-5]] = d.get("data", d) if isinstance(d, dict) else d
    return out


def montar_obras(base, db):
    obras, novas, edic, fotos, site = (load_col(db, n) for n in ("obras", "novas", "edicoes", "fotos", "site"))
    W = []
    for b in base:
        w = dict(b, foto=b["img"], detalhes=["26-b"] if b["id"] == "o26" else [], criado="")
        ed = edic.get(w["id"], {})
        if ed.get("removida"):
            continue
        for k in ("t", "a", "s", "tec", "mat"):
            if ed.get(k) is not None:
                w[k] = str(ed[k])
        if ed.get("q"):
            w["q"] = int(ed["q"]) or 1
        if ed.get("alt") and ed.get("larg"):
            w["alt"], w["larg"] = float(ed["alt"]), float(ed["larg"])
            w["dim"] = f'{fmt(ed["alt"])} x {fmt(ed["larg"])}' + (" (cada)" if w["q"] > 1 else "")
        if ed.get("foto"):
            w["foto"] = ed["foto"]
            if w["id"] == "o26":
                w["detalhes"] = []  # a foto nova já mostra os dois painéis
        W.append(w)
    for doc_id, n in sorted(novas.items(), key=lambda kv: str(kv[1].get("criado", ""))):
        W.append({"id": "n_" + doc_id, "ord": 1000, "t": n.get("t") or "Sem título", "a": str(n.get("a") or ""),
                  "s": n.get("s") or "", "tec": n.get("tec") or "", "mat": n.get("mat") or "",
                  "dim": f'{fmt(n["alt"])} x {fmt(n["larg"])}' + (" (cada)" if int(n.get("q") or 1) > 1 else ""), "q": int(n.get("q") or 1), "foto": n["foto"], "detalhes": [], "alt": float(n["alt"]), "larg": float(n["larg"]),
                  "criado": n.get("criado", "")})
    out = []
    for w in W:
        if site.get(w["id"], {}).get("visivel") is False:
            continue
        w["detalhes"] = w["detalhes"] + [x["id"] for x in fotos.get(w["id"], {}).get("lista", [])]
        w["vendida"] = obras.get(w["id"], {}).get("status") == "Vendida"
        w["tec"] = TEC_PUBLICA.get(w["tec"], w["tec"])
        out.append(w)
    out.sort(key=lambda w: (-(int(w["a"]) if w["a"].isdigit() else 0), w["ord"], w["criado"]))
    usados = set()
    for w in out:
        s = slug(w["t"] + (" " + w["a"] if w["a"] else ""))
        while s in usados:
            s += "-2"
        usados.add(s)
        w["slug"] = s
    return out


def gerar_imagens(keys, media, out):
    os.makedirs(os.path.join(out, "img"), exist_ok=True)
    tamanhos = {}
    for k in keys:
        dst, dst_t = os.path.join(out, "img", k + ".jpg"), os.path.join(out, "img", k + "-t.jpg")
        if not (os.path.exists(dst) and os.path.exists(dst_t)):
            src = next((p for p in (os.path.join(media, k + x) for x in (".jpg", ".jpeg", ".png")) if os.path.exists(p)), None)
            if not src:
                raise SystemExit(f"Foto não encontrada para a chave {k} em {media}")
            im = ImageOps.exif_transpose(Image.open(src))
            if im.mode != "RGB":
                bg = Image.new("RGB", im.size, (255, 255, 255))
                bg.paste(im, mask=im.convert("RGBA").split()[3]) if im.mode in ("RGBA", "LA", "P") else bg.paste(im)
                im = bg
            a = im.copy(); a.thumbnail((1800, 1800), Image.LANCZOS); a.save(dst, quality=84, optimize=True, progressive=True)
            b = im.copy(); b.thumbnail((720, 1200), Image.LANCZOS); b.save(dst_t, quality=80, optimize=True, progressive=True)
        with Image.open(dst_t) as t:
            tamanhos[k] = t.size
    return tamanhos


GAP_CM = 5


def separar_paineis(w, media, out, tam):
    """Díptico/tríptico fotografado lado a lado: separa os painéis pela faixa de fundo e
    refaz a foto principal com um respiro branco entre eles (igual ao Acervo)."""
    import numpy as np
    q, k = w["q"], w["foto"]
    if k == "26":
        return ["26", "26-b"]
    nomes = [f"{k}-p{i + 1}" for i in range(q)]
    if all(os.path.exists(os.path.join(out, "img", n + ".jpg")) for n in nomes):
        return nomes
    src = next(p for p in (os.path.join(media, k + x) for x in (".jpg", ".jpeg", ".png")) if os.path.exists(p))
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((2000, 2000), Image.LANCZOS)
    L = np.asarray(im.convert("L"), dtype=np.float32)
    mean, sd = L.mean(0), L.std(0)
    fundo = (sd < 16) & ((mean < 55) | (mean > 215))
    Wd = L.shape[1]
    x0, x1 = 0, Wd - 1
    while x0 < Wd * 0.1 and fundo[x0]: x0 += 1
    while x1 > Wd * 0.9 and fundo[x1]: x1 -= 1
    larg, cortes = x1 - x0 + 1, []
    for j in range(1, q):
        c, r, best, x = x0 + round(larg * j / q), round(larg * 0.12), None, None
        x = c - r
        while x <= c + r:
            if 0 <= x < Wd and fundo[x]:
                e2 = x
                while e2 + 1 < Wd and fundo[e2 + 1]: e2 += 1
                if e2 - x + 1 >= max(2, Wd * 0.003):
                    d = abs((x + e2) / 2 - c)
                    if best is None or d < best[2]: best = (x, e2 + 1, d)
                x = e2
            x += 1
        cortes.append((best[0], best[1]) if best else (c, c))
    paineis, ini = [], x0
    for a, b in cortes + [(x1 + 1, x1 + 1)]:
        paineis.append(im.crop((ini, 0, a, im.height))); ini = b
    for n, pnl in zip(nomes, paineis):
        pnl.save(os.path.join(out, "img", n + ".jpg"), quality=86)
    pw = sum(p.width for p in paineis) / len(paineis)
    gap = round(pw * GAP_CM / (w.get("larg") or 50))
    comp = Image.new("RGB", (sum(p.width for p in paineis) + gap * (q - 1), im.height), (255, 255, 255))
    x = 0
    for pnl in paineis:
        comp.paste(pnl, (x, 0)); x += pnl.width + gap
    a = comp.copy(); a.thumbnail((1800, 1800), Image.LANCZOS); a.save(os.path.join(out, "img", k + ".jpg"), quality=84, optimize=True, progressive=True)
    b = comp.copy(); b.thumbnail((720, 1200), Image.LANCZOS); b.save(os.path.join(out, "img", k + "-t.jpg"), quality=80, optimize=True, progressive=True)
    tam[k] = b.size
    return nomes


CSS = """
:root{--bg:#F8F7F4;--ink:#1C1B19;--muted:#7A766F;--line:#E4E1DB;--card:#EFEDE8;
--fn:"neue-haas-grotesk-display","Neue Haas Grotesk Display Pro","Helvetica Neue",Helvetica,Arial,sans-serif;--fs:"Cormorant Garamond","Times New Roman",Georgia,serif;--fb:"Satoshi","Helvetica Neue",Helvetica,Arial,sans-serif;
--ease:cubic-bezier(.22,1,.36,1);--pad:clamp(20px,4.5vw,72px);color-scheme:light}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.7 var(--fb);-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
img{max-width:100%;display:block}
h1,h2,h3{font-family:var(--fn);font-weight:400;letter-spacing:-.02em;line-height:1.05;margin:0;text-wrap:balance}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.lnk{display:inline-flex;gap:10px;align-items:center;font-size:14px;letter-spacing:.02em;border-bottom:1px solid currentColor;padding-bottom:2px;transition:opacity .3s}
.lnk:hover{opacity:.55}
.lnk.mut{color:var(--muted);border-color:transparent}
.lnk.mut:hover{color:var(--ink);opacity:1}
.btn{display:inline-flex;align-items:center;justify-content:center;padding:13px 26px;font:500 13px/1 var(--fb);letter-spacing:.06em;text-transform:uppercase;border:1px solid var(--ink);background:transparent;color:var(--ink);cursor:pointer;transition:background-color .35s var(--ease),color .35s var(--ease)}
.btn:hover,.btn.dark{background:var(--ink);color:var(--bg)}
.btn.dark:hover{background:transparent;color:var(--ink)}
.eyebrow{font:500 11px/1.4 var(--fb);letter-spacing:.18em;text-transform:uppercase;color:var(--muted);margin:0 0 18px}
/* cabeçalho */
.top{position:sticky;top:0;z-index:30;display:flex;justify-content:space-between;align-items:center;gap:32px;padding:26px var(--pad);background:rgba(248,247,244,.94);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
.brand,.nm{font-family:var(--fn);font-weight:500;letter-spacing:-.01em}
.brand{font-size:21px;line-height:1;white-space:nowrap}
.nav{display:flex;gap:clamp(16px,2vw,32px);font-size:13.5px;letter-spacing:.02em}
.nav a{position:relative;color:#4d4a45;transition:color .3s;white-space:nowrap}
.nav a::after{content:"";position:absolute;left:0;right:0;bottom:-5px;height:1px;background:currentColor;transform:scaleX(0);transform-origin:left;transition:transform .45s var(--ease)}
.nav a:hover{color:var(--ink)}
.nav a:hover::after,.nav a[aria-current="page"]::after{transform:scaleX(1)}
.nav a[aria-current="page"]{color:var(--ink)}
.mbtn{display:none;background:none;border:0;font:500 13px/1 var(--fb);letter-spacing:.08em;text-transform:uppercase;color:var(--ink);cursor:pointer;padding:8px 0}
.main{padding:0 var(--pad) 120px;min-height:70vh}
.foot{display:flex;justify-content:space-between;flex-wrap:wrap;gap:16px;padding:40px var(--pad) 48px;border-top:1px solid var(--line);margin:0 var(--pad);padding-left:0;padding-right:0;font-size:13px;color:var(--muted)}
.foot nav{display:flex;gap:22px}
.foot a:hover{color:var(--ink)}
/* animação discreta */
.fx{opacity:0;transform:translateY(18px);transition:opacity 1.1s var(--ease),transform 1.1s var(--ease)}
.fx.in{opacity:1;transform:none}
.im{opacity:0;transition:opacity .9s var(--ease)}
.im.ok{opacity:1}
/* abertura */
.hero{position:relative;margin:0 calc(-1 * var(--pad));height:min(calc(100svh - 82px),58vw);min-height:420px;overflow:hidden;background:#cfc8c4;color:#fff}
.hero>a{position:absolute;inset:0}
.hero img{width:100%;height:100%;object-fit:cover;object-position:50% 21%;animation:hin 2.6s var(--ease) both}
@keyframes hin{from{opacity:0;transform:scale(1.035)}to{opacity:1;transform:none}}
.hero::after{content:"";position:absolute;inset:auto 0 0 0;height:45%;background:linear-gradient(transparent,rgba(20,18,16,.42));pointer-events:none}
.hcap{position:absolute;left:var(--pad);right:var(--pad);bottom:clamp(28px,5vh,56px);z-index:2;display:flex;justify-content:space-between;align-items:flex-end;gap:32px;pointer-events:none}
.hcap a{pointer-events:auto}
.hero h1{font-size:clamp(48px,7.4vw,124px);line-height:.95;letter-spacing:-.03em;color:#fff}
.hero .sub{margin:16px 0 0;font-size:14px;letter-spacing:.04em;opacity:.85}
.hero .leg{color:rgba(255,255,255,.82);text-align:right;margin:0}
.hero .leg .t{color:#fff}
.leg{margin-top:14px;font-size:13px;line-height:1.55;color:var(--muted)}
.leg i,.leg .t{font-family:var(--fn);font-style:normal;font-weight:500;font-size:15px;letter-spacing:-.005em;color:var(--ink)}
/* cabeçalho de página */
.phead{padding:72px 0 64px;max-width:900px}
.phead h1{font-size:clamp(40px,4.6vw,72px)}
.phead p{margin:26px 0 0;font-size:16px;line-height:1.75;color:#4a4742;max-width:62ch}
.phead .back{margin-bottom:28px;display:inline-flex}
/* grade de obras: linhas justificadas, sem cortes */
.grid{display:flex;flex-wrap:wrap;gap:72px clamp(28px,3.2vw,56px);--h:300px}
.grid::after{content:"";flex-grow:999999}
.item{flex:var(--r) 1 calc(var(--r) * var(--h));max-width:calc(var(--r) * var(--h) * 1.9);display:block}
.frame{aspect-ratio:var(--r);background:var(--card);overflow:hidden}
.frame img{width:100%;height:100%;object-fit:contain;transition:opacity .9s var(--ease),transform 1.2s var(--ease)}
.item:hover .frame img{transform:scale(1.015)}
.meta{margin-top:16px;font-size:13px;line-height:1.5;color:var(--muted)}
.meta .t{font-family:var(--fn);font-weight:500;font-size:15.5px;letter-spacing:-.005em;color:var(--ink)}
.sold{display:inline-block;margin-top:4px;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
/* séries */
.slist{display:grid;gap:120px}
.sr2{display:grid;grid-template-columns:minmax(240px,.8fr) minmax(0,2fr);gap:clamp(32px,5vw,96px);align-items:start}
.sr2 h2{font-size:clamp(32px,3vw,46px)}
.sr2 p{margin:20px 0 28px;font-size:15px;line-height:1.75;color:#4a4742}
.row{display:flex;gap:clamp(16px,2vw,32px);align-items:flex-end}
.row a{flex:var(--r) 1 0;min-width:0}
.row img{width:100%;height:auto}
/* seções da página inicial */
.sec{padding-top:140px}
.shd{display:flex;justify-content:space-between;align-items:flex-end;gap:24px;margin-bottom:56px}
.shd h2{font-size:clamp(34px,3.4vw,52px)}
.about{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:clamp(40px,7vw,120px);align-items:center}
.about img{width:100%;aspect-ratio:4/5;object-fit:cover;object-position:50% 30%}
.about h2{font-size:clamp(34px,3.4vw,52px)}
.about p{margin:24px 0 32px;font-size:16px;line-height:1.8;color:#4a4742;max-width:52ch}
/* página da obra */
.obra{display:grid;grid-template-columns:minmax(0,1fr) minmax(260px,340px);gap:clamp(40px,6vw,110px);align-items:start;padding-top:40px}
.stage{display:flex;justify-content:center;background:transparent}
.view img{width:auto;max-width:100%;height:auto;max-height:calc(100svh - 240px);object-fit:contain;cursor:zoom-in}
.wall svg{width:100%;height:auto;max-height:calc(100svh - 240px);display:block}
.wall[hidden],.view[hidden],.thumbs[hidden],.zoomcap[hidden],.wallcap[hidden]{display:none}
.thumbs{display:flex;gap:12px;flex-wrap:wrap;margin-top:22px;justify-content:center}
.thumbs button{padding:0;border:0;background:none;cursor:pointer;opacity:.45;transition:opacity .3s}
.thumbs button[aria-current="true"],.thumbs button:hover{opacity:1}
.thumbs img{width:64px;height:64px;object-fit:cover}
.cap{font-size:12px;color:var(--muted);margin:14px 0 0;text-align:center}
.obra-txt{position:sticky;top:120px;display:flex;flex-direction:column;gap:30px;padding-top:8px}
.obra-txt h1{font-size:clamp(34px,3vw,48px)}
.obra-txt .yr{margin:10px 0 0;color:var(--muted)}
.ficha{margin:0;display:grid;gap:14px;font-size:14px;border-top:1px solid var(--line);padding-top:24px}
.ficha div{display:grid;gap:2px}
.ficha dt{font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}
.ficha dd{margin:0}
.ficha a{border-bottom:1px solid var(--line)}
.modes{display:flex;gap:22px;font-size:13px}
.modes button{background:none;border:0;padding:0 0 3px;font:inherit;color:var(--muted);cursor:pointer;border-bottom:1px solid transparent}
.modes button[aria-pressed="true"]{color:var(--ink);border-color:var(--ink)}
.cta{display:flex;flex-direction:column;align-items:flex-start;gap:16px}
.pn{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;border-top:1px solid var(--line);margin-top:110px;padding-top:36px;font-size:14px}
.pn a{color:var(--muted);transition:color .3s}.pn a:hover{color:var(--ink)}
.pn i{font-family:var(--fn);font-style:normal;font-weight:500;font-size:15.5px;color:var(--ink)}
/* sobre, exposições e contato */
.sobre{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:clamp(40px,7vw,120px);align-items:start;padding-top:72px}
.sobre figure{margin:0;position:sticky;top:120px}
.sobre img{width:100%;aspect-ratio:3/4;object-fit:cover;object-position:50% 35%}
.sobre h1{font-size:clamp(44px,4.6vw,72px)}
.sobre .sub{color:var(--muted);margin:16px 0 0}
.sobre .txt>p{margin:28px 0 0;font-size:16px;line-height:1.85;color:#3f3c38;max-width:60ch}
.sobre .txt>p:first-of-type{margin-top:56px}
.cvb{margin-top:72px;border-top:1px solid var(--line);padding-top:36px}
.cvb h2{font:500 11px/1.4 var(--fb);letter-spacing:.18em;text-transform:uppercase;color:var(--muted);margin-bottom:20px}
.cvb ul{list-style:none;margin:0;padding:0;display:grid;gap:10px;font-size:15px}
.expo{display:grid;gap:96px;max-width:1000px}
.expo h2{font:500 11px/1.4 var(--fb);letter-spacing:.18em;text-transform:uppercase;color:var(--muted);margin-bottom:12px}
.expo ul{list-style:none;margin:0;padding:0}
.expo li{display:grid;grid-template-columns:110px minmax(0,1fr);gap:24px;padding:24px 0;border-bottom:1px solid var(--line)}
.expo li b{font-weight:400;color:var(--muted)}
.expo li span{font-family:var(--fn);font-size:22px;line-height:1.25;letter-spacing:-.01em}
.expo li small{display:block;font-family:var(--fb);font-size:14px;color:var(--muted);margin-top:4px}
.contato{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(40px,7vw,120px);padding-top:72px;align-items:start}
.contato h1{font-size:clamp(44px,4.6vw,72px)}
.contato p{color:#4a4742;font-size:16px;line-height:1.8;max-width:44ch;margin:24px 0 0}
.clist{list-style:none;margin:0;padding:0;border-top:1px solid var(--line)}
.clist li{padding:26px 0;border-bottom:1px solid var(--line)}
.clist small{display:block;font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--muted);margin-bottom:6px}
.clist a{font-family:var(--fs);font-size:clamp(24px,2.2vw,32px);line-height:1.2;transition:opacity .3s}
.clist a:hover{opacity:.55}
/* obra em camada sobre a página */
#ov{position:fixed;inset:0;z-index:40;background:var(--bg);overflow-y:auto;overscroll-behavior:contain;opacity:0;visibility:hidden;transition:opacity .45s var(--ease),visibility .45s}
#ov.on{opacity:1;visibility:visible}
body.ov-on{overflow:hidden}
.ovbar{position:sticky;top:0;z-index:3;display:flex;justify-content:space-between;align-items:center;padding:24px var(--pad);background:rgba(248,247,244,.94);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
.ovbar button{background:none;border:0;font:400 14px/1 var(--fb);letter-spacing:.02em;color:var(--ink);cursor:pointer;padding:6px 0;transition:opacity .3s}
.ovbar button:hover{opacity:.5}
.ovnav{display:flex;gap:26px}.ovnav button{font-size:18px}
.ovx span{font-size:20px;margin-left:6px;vertical-align:-1px}
.ovc{padding:0 var(--pad) 90px;transition:opacity .35s var(--ease)}
.ovc .obra{padding-top:8px}
.ovc .obra-txt{top:96px}
/* zoom */
#lb{position:fixed;inset:0;background:rgba(248,247,244,.985);display:none;z-index:50;overflow:hidden;touch-action:none}
#lb.on{display:flex;align-items:center;justify-content:center}
#lb img{max-width:94vw;max-height:92vh;object-fit:contain;transform-origin:center;cursor:zoom-in;user-select:none}
#lb.z img{cursor:grab}
#lb button{position:absolute;top:20px;right:24px;width:44px;height:44px;border:0;background:none;color:var(--ink);font:300 30px/1 var(--fb);cursor:pointer}
@media (max-width:1180px){.nav{gap:14px;font-size:12.5px}}
@media (max-width:1000px){
 .top{padding:20px var(--pad)}
 .mbtn{display:block}
 .nav{position:fixed;inset:0;top:0;z-index:-1;flex-direction:column;justify-content:center;gap:22px;padding:0 var(--pad);background:var(--bg);font-family:var(--fs);font-size:34px;opacity:0;visibility:hidden;transition:opacity .4s var(--ease),visibility .4s}
 .nav a{color:var(--ink)}
 .nav a::after{display:none}
 body.menu-on{overflow:hidden}
 body.menu-on .nav{opacity:1;visibility:visible}
 .hero{height:min(calc(100svh - 68px),125vw);min-height:440px}
 .hcap{flex-direction:column;align-items:flex-start}
 .hero h1{font-size:11.5vw}
 .hero .leg{text-align:left}
 .sr2,.about,.obra,.sobre,.contato{grid-template-columns:1fr}
 .obra-txt,.sobre figure{position:static}
 .grid{--h:210px;gap:56px 24px}
 .sec{padding-top:96px}
 .phead{padding:48px 0 44px}
}
@media (max-width:600px){
 .item{flex:1 1 100%;max-width:none}
 .expo li{grid-template-columns:1fr;gap:4px}
 .row{flex-wrap:wrap}.row a{flex:1 1 40%}
 .foot{flex-direction:column}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}.fx,.im{opacity:1;transform:none}}
"""

UI_JS = """
(()=>{document.querySelectorAll('img.im').forEach(i=>{const f=()=>i.classList.add('ok');i.complete&&i.naturalWidth?f():i.addEventListener('load',f)});
const io='IntersectionObserver' in window?new IntersectionObserver(es=>es.forEach(x=>{if(x.isIntersecting){x.target.classList.add('in');io.unobserve(x.target)}}),{rootMargin:'0px 0px -8% 0px'}):null;
document.querySelectorAll('.fx').forEach(el=>io?io.observe(el):el.classList.add('in'));
const b=document.querySelector('.mbtn');if(b)b.onclick=()=>{const on=document.body.classList.toggle('menu-on');b.textContent=on?'Fechar':'Menu';b.setAttribute('aria-expanded',on)};})();
"""

LB_JS = """
(()=>{const lb=document.getElementById('lb');if(!lb)return;const im=lb.querySelector('img');let s=1,x=0,y=0,d=null,m=false;
const ap=()=>{im.style.transform=`translate(${x}px,${y}px) scale(${s})`;lb.classList.toggle('z',s>1)};
const open=src=>{im.src=src;s=1;x=y=0;ap();lb.classList.add('on')};
window.__lbClose=()=>{if(!lb.classList.contains('on'))return false;lb.classList.remove('on');return true};
lb.querySelector('button').onclick=()=>window.__lbClose();
document.addEventListener('click',e=>{
 const z=e.target.closest('[data-zoom]');if(z&&!lb.contains(z)){open(z.dataset.zoom||z.src);return}
 const tb=e.target.closest('.thumbs button');if(tb){const a=tb.closest('.obra');const v=a.querySelector('.view img');v.src=tb.dataset.src;v.dataset.zoom=tb.dataset.full;
  a.querySelectorAll('.thumbs button').forEach(o=>o.setAttribute('aria-current',o===tb));return}
 const mb=e.target.closest('.modes button');if(mb){const a=mb.closest('.obra'),p=mb.dataset.m==='parede';a.querySelectorAll('.modes button').forEach(o=>o.setAttribute('aria-pressed',o===mb));
  a.querySelector('.wall').hidden=!p;a.querySelector('.view').hidden=p;['.thumbs','.zoomcap'].forEach(c=>{const el=a.querySelector(c);if(el)el.hidden=p});
  const wc=a.querySelector('.wallcap');if(wc)wc.hidden=!p}});
im.addEventListener('pointerdown',e=>{d=[e.clientX,e.clientY];m=false;im.setPointerCapture(e.pointerId)});
im.addEventListener('pointermove',e=>{if(!d||s===1)return;const dx=e.clientX-d[0],dy=e.clientY-d[1];if(Math.abs(dx)+Math.abs(dy)>3)m=true;x+=dx;y+=dy;d=[e.clientX,e.clientY];ap()});
im.addEventListener('pointerup',e=>{d=null;if(m)return;if(s>1){s=1;x=y=0}else{const r=im.getBoundingClientRect();s=2.6;x=(r.left+r.width/2-e.clientX)*(s-1);y=(r.top+r.height/2-e.clientY)*(s-1)}ap()});
lb.addEventListener('click',e=>{if(e.target===lb)window.__lbClose()});
addEventListener('keydown',e=>{if(e.key==='Escape'&&!document.querySelector('#ov.on'))window.__lbClose()});
lb.addEventListener('wheel',e=>{e.preventDefault();s=Math.min(5,Math.max(1,s*Math.exp(-e.deltaY*.002)));if(s===1){x=y=0}ap()},{passive:false});
})();
"""

MODES_JS = """
(()=>{const SEL='a.item,.row a[href*="obras/"]';let ov=null,list=[],idx=-1,pushed=false,sy=0;const T0=document.title;
const slugOf=u=>(u.match(/obras\\/([^/?#]+)\\.html/)||[])[1];
const urlOf=sl=>{const a=document.querySelector(`a[href$="obras/${sl}.html"]`);return a?a.href:new URL('obras/'+sl+'.html',location.href).href};
function mk(){ov=document.createElement('div');ov.id='ov';ov.setAttribute('role','dialog');ov.setAttribute('aria-modal','true');
 ov.innerHTML='<div class="ovbar"><div class="ovnav"><button class="ovp" aria-label="Obra anterior">←</button><button class="ovn" aria-label="Próxima obra">→</button></div><button class="ovx">Fechar <span aria-hidden="true">×</span></button></div><div class="ovc"></div>';
 document.body.appendChild(ov);ov.querySelector('.ovx').onclick=close;ov.querySelector('.ovp').onclick=()=>step(-1);ov.querySelector('.ovn').onclick=()=>step(1)}
async function load(url){const c=ov.querySelector('.ovc');c.style.opacity=.15;
 try{const r=await fetch(url);const d=new DOMParser().parseFromString(await r.text(),'text/html');const a=d.querySelector('.obra');
  a.querySelectorAll('*').forEach(el=>['src','href','data-src','data-full','data-zoom'].forEach(k=>{const v=el.getAttribute(k);if(v&&!/^(https?:|mailto:|#|data:)/.test(v))el.setAttribute(k,new URL(v,r.url).href)}));
  c.replaceChildren(document.importNode(a,true));document.title=d.title}catch(e){location.href=url;return}
 c.style.opacity=1;ov.scrollTop=0;const n=list.length>1;ov.querySelector('.ovnav').style.visibility=n?'visible':'hidden'}
function show(url){if(!ov)mk();if(!ov.classList.contains('on'))sy=scrollY;idx=list.indexOf(url);document.body.classList.add('ov-on');ov.classList.add('on');load(url)}
function close(){if(!ov||!ov.classList.contains('on'))return;if(pushed){pushed=false;history.back();return}
 history.replaceState(null,'',location.pathname+location.search);hide()}
function hide(){ov.classList.remove('on');document.body.classList.remove('ov-on');document.title=T0;scrollTo(0,sy);requestAnimationFrame(()=>scrollTo(0,sy))}
function step(k){if(list.length<2)return;idx=(idx+k+list.length)%list.length;const u=list[idx];history.replaceState({ov:1},'','#obra='+slugOf(u));load(u)}
const collect=()=>[...new Set([...document.querySelectorAll(SEL)].map(x=>x.href))];
document.addEventListener('click',e=>{const a=e.target.closest(SEL);if(!a||e.metaKey||e.ctrlKey||e.shiftKey||e.button)return;
 e.preventDefault();list=collect();history.pushState({ov:1},'','#obra='+slugOf(a.href));pushed=true;show(a.href)});
addEventListener('popstate',()=>{const m=location.hash.match(/^#obra=(.+)/);if(m){list=collect();show(urlOf(m[1]))}else if(ov){pushed=false;hide()}});
addEventListener('keydown',e=>{if(!ov||!ov.classList.contains('on'))return;if(e.key==='Escape'){if(!(window.__lbClose&&window.__lbClose()))close()}
 else if(e.key==='ArrowRight'&&!document.querySelector('#lb.on'))step(1);else if(e.key==='ArrowLeft'&&!document.querySelector('#lb.on'))step(-1)});
const m=location.hash.match(/^#obra=(.+)/);if(m){list=collect();show(urlOf(m[1]))}
document.querySelectorAll('a.back').forEach(a=>a.addEventListener('click',e=>{try{if(document.referrer&&new URL(document.referrer).origin===location.origin&&history.length>1){e.preventDefault();history.back()}}catch(_){}}));
})();
"""

IC_EM = ""
PESSOA_FRENTE = {"o06", "o07", "o21", "o22", "o26", "o28", "o30", "o33", "x07", "x17", "x18", "x19"}


def parede(w, tam):
    """Simulação em escala na parede do ateliê (mesma régua do Acervo: 6,0935 px por cm)."""
    nums = [float(x.replace(",", ".")) for x in re.findall(r"[\d,]+", w["dim"])][:2]
    L, S = max(nums), min(nums)
    tw, th = tam.get(w["foto"], (1, 1))
    pw, ph = (L, S) if tw >= th else (S, L)
    if w.get("alt") and w.get("larg"):
        pw, ph = w["larg"], w["alt"]
    paineis = w.get("paineis") or [w["foto"]]
    if len(paineis) > 1:
        tw, th = tam.get(paineis[0] + "#p", (tw, th))
        pw, ph = (L, S) if tw >= th else (S, L)
        if w.get("alt") and w.get("larg"):
            pw, ph = w["larg"], w["alt"]
    PX, CX, CY, gap = 6.0935, 574.5, 760.4, GAP_CM
    w2, h2, g2 = pw * PX, ph * PX, gap * PX
    tot = len(paineis) * w2 + (len(paineis) - 1) * g2
    x0, y0 = CX - tot / 2, CY - h2 / 2
    if w["id"].startswith("n_") or w.get("alt"):
        pessoa = CX + pw * PX / 2 >= 860 and ph >= 60
    else:
        pessoa = w["id"] in PESSOA_FRENTE
    imgs = "".join(f'<image href="../img/{k}.jpg" x="{x0 + i * (w2 + g2):.1f}" y="{y0:.1f}" width="{w2:.1f}" height="{h2:.1f}" preserveAspectRatio="none"/>'
                   for i, k in enumerate(paineis))
    return (f'<svg viewBox="0 150 1200 1600" preserveAspectRatio="xMidYMid meet" role="img" aria-label="{e(w["t"])} em escala na parede do ateliê">'
            '<defs><filter id="sh" x="-10%" y="-10%" width="125%" height="125%"><feDropShadow dx="6" dy="9" stdDeviation="9" flood-color="#000" flood-opacity=".26"/></filter></defs>'
            f'<image href="../img/{"parede.jpg" if pessoa else "parede-vazia.jpg"}" x="0" y="0" width="1200" height="1800"/>'
            f'<g filter="url(#sh)">{imgs}</g>'
            + ('<image href="../img/pessoa.png" x="629" y="545.1" width="461" height="1167"/>' if pessoa else "") + '</svg>')



import hashlib
CSS_V = hashlib.md5(CSS.encode()).hexdigest()[:8]
SERIES_NAV, SERIES_TXT, SEL = [], {}, []
HERO_ID = "o08"  # Presença Velada (2026)
MENU = [("inicio", "Início", "index.html"), ("selecao", "Obras selecionadas", "selecao.html"), ("obras", "Todas as obras", "obras.html"),
        ("series", "Séries", "series.html"), ("sobre", "Sobre a artista", "sobre.html"), ("expo", "Exposições", "exposicoes.html"),
        ("contato", "Contato", "contato.html")]


def pagina(titulo, desc, corpo, rel, atual, artifact_index=False, og="", classe=""):
    head = (f'<title>{e(titulo)}</title>\n<meta name="description" content="{e(desc)}">\n'
            f'<meta property="og:title" content="{e(titulo)}">\n<meta property="og:description" content="{e(desc)}">\n'
            + (f'<meta property="og:image" content="{e(og)}">\n' if og else "")
            + '<meta name="theme-color" content="#F8F7F4">\n'
              '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
              '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;1,400&display=swap">\n'
              '<link rel="stylesheet" href="https://use.typekit.net/jdn4fjj.css">\n'
              '<link rel="preconnect" href="https://api.fontshare.com" crossorigin>\n'
              '<link rel="stylesheet" href="https://api.fontshare.com/v2/css?f[]=satoshi@400,500&display=swap">\n'
            + f'<link rel="stylesheet" href="{rel}estilo.css?v={CSS_V}">\n')
    cur = lambda k: ' aria-current="page"' if atual == k else ""
    nav = "".join(f'<a href="{rel}{h}"{cur(k)}>{t}</a>' for k, t, h in MENU)
    top = (f'<header class="top"><a class="brand" href="{rel}index.html">{e(ARTISTA["nome"])}</a>'
           f'<nav class="nav" id="menu" aria-label="Menu">{nav}</nav>'
           '<button class="mbtn" aria-controls="menu" aria-expanded="false">Menu</button></header>')
    foot = (f'<footer class="foot"><span>© 2026 {e(ARTISTA["nome"])} · {e(ARTISTA["local"])}</span>'
            f'<nav><a href="https://instagram.com/{ARTISTA["insta"]}" target="_blank" rel="noopener">Instagram</a>'
            f'<a href="mailto:{e(ARTISTA["email"])}">E-mail</a><a href="https://wa.me/{ARTISTA["whats"]}" target="_blank" rel="noopener">WhatsApp</a></nav></footer>')
    body = (top + f'<main class="main">{corpo}</main>' + foot
            + f'<div id="lb" role="dialog" aria-label="Foto ampliada"><img alt=""><button aria-label="Fechar">×</button></div><script>{LB_JS}{MODES_JS}{UI_JS}</script>')
    if artifact_index:
        return head + f'<style>{CSS}</style>\n' + body
    return ('<!doctype html>\n<html lang="pt-BR"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n' + head + f'</head><body class="{classe}">' + body + '</body></html>')


def ratio(w, tam):
    tw, th = tam.get(w["foto"], (720, 900))
    return tw / th


def card(w, rel, tam, i=0):
    tw, th = tam.get(w["foto"], (720, 900))
    return (f'<a class="item fx" href="{rel}obras/{w["slug"]}.html" style="--r:{tw / th:.4f}">'
            f'<div class="frame"><img class="im" src="{rel}img/{w["foto"]}-t.jpg" width="{tw}" height="{th}" alt="{e(w["t"])}" loading="lazy"></div>'
            f'<div class="meta"><span class="t">{e(w["t"])}</span>{", " + e(w["a"]) if w["a"] else ""}<br>{e(w["dim"]).replace(" x ", " × ")} cm'
            f'{"<br><span class=sold>Vendida</span>" if w["vendida"] else ""}</div></a>')


def grade(ws, rel, tam):
    return f'<div class="grid">{"".join(card(w, rel, tam, i) for i, w in enumerate(ws))}</div>'


def legenda(w):
    return (f'<span class="t">{e(w["t"])}</span>{", " + e(w["a"]) if w["a"] else ""}<br>'
            f'{e(w["tec"]) + " · " if w["tec"] else ""}{e(w["dim"]).replace(" x ", " × ")} cm')


def ordem_series(W):
    nomes = {w["s"] for w in W if w["s"]}
    return sorted(nomes, key=lambda n: (-max(int(w["a"]) if w["a"].isdigit() else 0 for w in W if w["s"] == n), n))


def build(args):
    base = json.load(open(args.base, encoding="utf-8"))
    W = montar_obras(base, args.db)
    keys = ["inicio"] + [w["foto"] for w in W] + [k for w in W for k in w["detalhes"]]
    if args.faltando:
        for k in dict.fromkeys(keys):
            pronto = all(os.path.exists(os.path.join(args.out, "img", k + x)) for x in (".jpg", "-t.jpg"))
            if not pronto and not any(os.path.exists(os.path.join(args.media, k + x)) for x in (".jpg", ".jpeg", ".png")):
                print(k)
        return
    tam = gerar_imagens(dict.fromkeys(keys), args.media, args.out)
    for w in W:
        if w["q"] > 1:
            w["paineis"] = separar_paineis(w, args.media, args.out, tam)
            with Image.open(os.path.join(args.out, "img", w["paineis"][0] + ".jpg")) as t:
                tam[w["paineis"][0] + "#p"] = t.size
    os.makedirs(os.path.join(args.out, "obras"), exist_ok=True)
    import shutil
    raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    for f in ("parede.jpg", "parede-vazia.jpg", "pessoa.png"):
        shutil.copyfile(os.path.join(raiz, "data", "parede", f), os.path.join(args.out, "img", f))
    shutil.copyfile(os.path.join(raiz, "data", "hero.jpg"), os.path.join(args.out, "img", "hero.jpg"))
    open(os.path.join(args.out, "estilo.css"), "w").write(CSS)
    nome = ARTISTA["nome"]
    global SERIES_NAV, SERIES_TXT, SEL
    SERIES_TXT = json.load(open(os.path.join(raiz, "data", "series.json")))
    por_id = {w["id"]: w for w in W}
    SEL = [por_id[i] for i in json.load(open(os.path.join(raiz, "data", "selecao.json"))) if i in por_id]
    SERIES_NAV = [(n, slug(n)) for n in ordem_series(W)]
    W_ser = {n: [w for w in W if w["s"] == n] for n, _ in SERIES_NAV}

    # todas as obras
    corpo = (f'<header class="phead fx"><h1>Todas as obras</h1></header>' + grade(W, "", tam))
    open(os.path.join(args.out, "obras.html"), "w").write(pagina(f"Todas as obras · {nome}", f"Pinturas da artista visual {nome}.", corpo, "", "obras", og="img/inicio.jpg"))
    # obras selecionadas
    corpo = (f'<header class="phead fx"><h1>Obras selecionadas</h1>'
             f'<p>Uma seleção da produção recente de {e(nome)}, em que a matéria — minerais, resinas e pigmentos — conduz a construção da pintura.</p></header>'
             + grade(SEL, "", tam))
    open(os.path.join(args.out, "selecao.html"), "w").write(pagina(f"Obras selecionadas · {nome}", f"Seleção de obras recentes de {nome}.", corpo, "", "selecao", og=f"img/{por_id[HERO_ID]['foto']}.jpg"))
    # séries: índice e páginas
    os.makedirs(os.path.join(args.out, "series"), exist_ok=True)
    for f in glob.glob(os.path.join(args.out, "series", "*.html")):
        os.remove(f)
    blocos = ""
    for n, sl in SERIES_NAV:
        ws = W_ser[n]
        mini = "".join(f'<a href="obras/{w["slug"]}.html" style="--r:{ratio(w, tam):.4f}"><img class="im" src="img/{w["foto"]}-t.jpg" alt="{e(w["t"])}" loading="lazy"></a>' for w in ws[:4])
        txt = SERIES_TXT.get(n, "")
        blocos += (f'<section class="sr2 fx"><div><h2>{e(n)}</h2>' + (f'<p>{e(txt)}</p>' if txt else '<p></p>')
                   + f'<a class="lnk" href="series/{sl}.html">Ver a série</a></div><div class="row">{mini}</div></section>')
        corpo = (f'<header class="phead fx"><a class="lnk mut back" href="../series.html">← Séries</a><h1>{e(n)}</h1>'
                 + (f'<p>{e(txt)}</p>' if txt else "") + '</header>' + grade(ws, "../", tam))
        open(os.path.join(args.out, "series", sl + ".html"), "w").write(pagina(f"Série {n} · {nome}", txt or f"Série {n}, de {nome}.", corpo, "../", "series"))
    corpo = f'<header class="phead fx"><h1>Séries</h1></header><div class="slist">{blocos}</div>'
    open(os.path.join(args.out, "series.html"), "w").write(pagina(f"Séries · {nome}", f"Séries de pinturas de {nome}.", corpo, "", "series"))
    # cada obra
    from urllib.parse import quote
    for i, w in enumerate(W):
        fotos = [w["foto"]] + w["detalhes"]
        thumbs = "".join(f'<button data-src="../img/{k}.jpg" data-full="../img/{k}.jpg" aria-current="{"true" if j == 0 else "false"}" aria-label="Foto {j + 1}"><img src="../img/{k}-t.jpg" alt="" loading="lazy"></button>'
                         for j, k in enumerate(fotos)) if len(fotos) > 1 else ""
        serie = f'<a href="../series/{slug(w["s"])}.html">{e(w["s"])}</a>' if w["s"] else ""
        ficha = [("Série", serie), ("Técnica", e(w["tec"])), ("Materiais", e(w["mat"]) if w["mat"] != "Díptico" else ""),
                 ("Dimensões", e(f'{w["dim"]} cm'.replace(" x ", " × "))), ("Formato", "Díptico" if w["q"] > 1 else "")]
        msg = f'Olá, Helenara! Tenho interesse na obra "{w["t"]}"' + (f' ({w["a"]})' if w["a"] else "") + "."
        if w["vendida"]:
            cta = '<div class="cta"><span class="sold">Vendida · coleção particular</span></div>'
        else:
            cta = (f'<div class="cta"><a class="btn dark" href="https://wa.me/{ARTISTA["whats"]}?text={quote(msg)}" target="_blank" rel="noopener">Consultar disponibilidade</a>'
                   f'<a class="lnk mut" href="mailto:{ARTISTA["email"]}?subject={quote("Obra: " + w["t"])}&body={quote(msg)}">ou escreva por e-mail</a></div>')
        if w["s"]:
            ws = W_ser[w["s"]]
            k = ws.index(w)
            ant, prox = ws[k - 1], ws[(k + 1) % len(ws)]
            volta = f'<a class="lnk mut back" href="../series/{slug(w["s"])}.html">← Voltar à série {e(w["s"])}</a>'
        else:
            ant, prox = W[i - 1], W[(i + 1) % len(W)]
            volta = '<a class="lnk mut back" href="../obras.html">← Todas as obras</a>'
        pn = ("" if ant is w else
              f'<nav class="pn" aria-label="Outras obras"><a href="{ant["slug"]}.html">← <i>{e(ant["t"])}</i></a><a href="{prox["slug"]}.html"><i>{e(prox["t"])}</i> →</a></nav>')
        corpo = (f'<article><div style="padding-top:40px">{volta}</div><div class="obra"><div>'
                 f'<div class="wall stage" hidden>{parede(w, tam)}</div>'
                 f'<div class="view stage"><img src="../img/{w["foto"]}.jpg" data-zoom="../img/{w["foto"]}.jpg" alt="{e(w["t"])}"></div>'
                 f'<p class="cap wallcap" hidden>Simulação em escala aproximada na parede do ateliê. A artista tem 1,60 m.</p>'
                 f'<div class="thumbs">{thumbs}</div><p class="cap zoomcap">Clique ou toque na imagem para ampliar</p></div>'
                 f'<aside class="obra-txt"><div><h1>{e(w["t"])}</h1><p class="yr">{e(w["a"])}</p></div>'
                 f'<dl class="ficha">{"".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in ficha if v)}</dl>'
                 f'<div class="modes" role="group" aria-label="Visualização"><button type="button" data-m="obra" aria-pressed="true">Obra</button>'
                 f'<button type="button" data-m="parede" aria-pressed="false">Na parede, em escala</button></div>{cta}</aside></div>{pn}</article>')
        desc = f'{w["t"]}' + (f', {w["a"]}' if w["a"] else "") + f'. {w["tec"] + ", " if w["tec"] else ""}{w["dim"]} cm. Obra de {nome}.'
        open(os.path.join(args.out, "obras", w["slug"] + ".html"), "w").write(pagina(f'{w["t"]} · {nome}', desc, corpo, "../", "obras", og=f'../img/{w["foto"]}.jpg'))
    # sobre a artista
    formacao = dict(CV)["Formação"]
    corpo = (f'<section class="sobre"><figure class="fx"><img class="im" src="img/inicio.jpg" alt="{e(nome)} no ateliê"></figure>'
             f'<div class="txt fx"><h1 class="nm">{e(nome)}</h1><p class="sub">Artista visual. Nascida em Porto Alegre (RS), vive e trabalha em Curitiba (PR).</p>'
             + "".join(f"<p>{e(p)}</p>" for p in STATEMENT)
             + f'<div class="cvb"><h2>Formação</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in formacao)}</ul></div>'
             f'<div class="cvb"><a class="lnk" href="exposicoes.html">Exposições</a>&nbsp;&nbsp;&nbsp;&nbsp;<a class="lnk" href="contato.html">Contato</a></div></div></section>')
    open(os.path.join(args.out, "sobre.html"), "w").write(pagina(f"Sobre a artista · {nome}", STATEMENT[0][:150], corpo, "", "sobre"))
    # exposições
    def expo_li(x):
        ano, resto = x.split(" · ", 1)
        tit, _, onde = resto.partition(", ")
        return f'<li><b>{e(ano)}</b><span>{e(tit)}<small>{e(onde)}</small></span></li>'
    blocos = "".join(f'<section class="fx"><h2>{e(t)}</h2><ul>{"".join(expo_li(x) for x in L)}</ul></section>' for t, L in CV if t.startswith("Exposições"))
    corpo = f'<header class="phead fx"><h1>Exposições</h1></header><div class="expo">{blocos}</div>'
    open(os.path.join(args.out, "exposicoes.html"), "w").write(pagina(f"Exposições · {nome}", f"Exposições individuais e coletivas de {nome}.", corpo, "", "expo"))
    # contato
    corpo = (f'<section class="contato"><div class="fx"><h1>Contato</h1><p>Para informações sobre obras, disponibilidade, exposições e projetos, entre em contato.</p>'
             f'<p>{e(ARTISTA["local"])}</p></div>'
             f'<ul class="clist fx"><li><small>E-mail</small><a href="mailto:{e(ARTISTA["email"])}">{e(ARTISTA["email"])}</a></li>'
             f'<li><small>WhatsApp</small><a href="https://wa.me/{ARTISTA["whats"]}" target="_blank" rel="noopener">{e(ARTISTA["fone"])}</a></li>'
             f'<li><small>Instagram</small><a href="https://instagram.com/{ARTISTA["insta"]}" target="_blank" rel="noopener">@{e(ARTISTA["insta"])}</a></li></ul></section>')
    open(os.path.join(args.out, "contato.html"), "w").write(pagina(f"Contato · {nome}", f"Contato de {nome}.", corpo, "", "contato"))
    # início
    h = por_id[HERO_ID]
    hero = (f'<section class="hero"><a href="obras/{h["slug"]}.html" aria-label="{e(h["t"])}"><img src="img/hero.jpg" alt="{e(h["t"])}, {e(h["a"])}" fetchpriority="high"></a>'
            f'<div class="hcap"><div><h1 class="nm">{e(nome)}</h1><p class="sub">Artista visual · {e(ARTISTA["local"])}</p></div>'
            f'<a class="leg" href="obras/{h["slug"]}.html">{legenda(h)}</a></div></section>')
    sel = (f'<section class="sec"><div class="shd fx"><h2>Obras selecionadas</h2><a class="lnk" href="selecao.html">Ver a seleção</a></div>'
           + grade([w for w in SEL if w["id"] != HERO_ID][:8], "", tam) + '</section>')
    sers = "".join(f'<a class="fx" href="series/{sl}.html" style="--r:{ratio(W_ser[n][0], tam):.4f}"><img class="im" src="img/{W_ser[n][0]["foto"]}-t.jpg" alt="" loading="lazy">'
                   f'<div class="meta"><span class="t">{e(n)}</span></div></a>' for n, sl in SERIES_NAV[:5])
    series_sec = (f'<section class="sec"><div class="shd fx"><h2>Séries</h2><a class="lnk" href="series.html">Todas as séries</a></div>'
                  f'<div class="row">{sers}</div></section>')
    about = (f'<section class="sec"><div class="about"><img class="im fx" src="img/inicio.jpg" alt="{e(nome)} no ateliê" loading="lazy">'
             f'<div class="fx"><p class="eyebrow">Sobre a artista</p><h2 class="nm">{e(nome)}</h2><p>{e(STATEMENT[0])} {e(STATEMENT[3])}</p>'
             f'<a class="lnk" href="sobre.html">Sobre a artista</a></div></div></section>')
    for velho in ("previa.html",):
        if os.path.exists(os.path.join(args.out, velho)):
            os.remove(os.path.join(args.out, velho))
    open(os.path.join(args.out, "index.html"), "w").write(
        pagina(f"{nome} · Artista visual", f"Portfólio da artista visual {nome}. Pintura, Curitiba.", hero + sel + series_sec + about, "", "inicio", og=f"img/{h['foto']}.jpg", classe="home"))
    validas = {w["slug"] + ".html" for w in W}
    for f in glob.glob(os.path.join(args.out, "obras", "*.html")):
        if os.path.basename(f) not in validas:
            os.remove(f)
    usadas = {k + x for k in keys for x in (".jpg", "-t.jpg")} | {"parede.jpg", "parede-vazia.jpg", "hero.jpg"} | {p + ".jpg" for w in W for p in w.get("paineis", [])}
    for f in glob.glob(os.path.join(args.out, "img", "*.jpg")):
        if os.path.basename(f) not in usadas:
            os.remove(f)
    json.dump({"obras": len(W), "fotos": len(dict.fromkeys(keys))}, open(os.path.join(args.out, "build.json"), "w"))
    print(f"Site gerado: {len(W)} obras, {len(dict.fromkeys(keys))} fotos → {args.out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.path.join(os.path.dirname(__file__), "..", "data", "base.json"))
    ap.add_argument("--db", required=True)
    ap.add_argument("--media", required=True)
    ap.add_argument("--out", default="docs")
    ap.add_argument("--artifact", action="store_true")
    ap.add_argument("--faltando", action="store_true", help="só lista as fotos que faltam em --media")
    build(ap.parse_args())
