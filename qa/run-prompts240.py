# -*- coding: utf-8 -*-
"""Pass 240 bench: long descriptive sentences for Brick, Timber, Pavers and cut / perforated screens (qa/prompts-240.json).

Each sentence goes through the reader a person uses: Brick and Timber through the Describe it box's reader (PS_T110),
Pavers through the real 'Describe the paving' box (its textarea and Apply button, on a fresh Pavers start case),
cut screens through Text -> pattern's keyword reader. Then the case's check runs on the state the words left.

    python qa/run-prompts240.py              every case, against the live tool (QA_PAGE=<file> for a copy)
    python qa/run-prompts240.py --only 7     one case by index
    python qa/run-prompts240.py --fam brick  one family

Writes qa/prompt240-report.md (QA_REPORT_DIR to put it elsewhere). Exit 0 all pass, 1 something failed.
Needs Playwright with the installed Chrome (as dev-tools/scripts/drive.py does).
"""
import io, json, os, pathlib, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGE = os.environ.get("QA_PAGE") or os.path.join(ROOT, "pattern-studio.html")
REPORT_DIR = os.environ.get("QA_REPORT_DIR") or HERE
CASES = os.environ.get("QA_CASES") or os.path.join(HERE, "prompts-240.json")

PRE = r"""
window.__b240=window.__b240||{
  lum:function(h){h=String(h||'').replace('#','');if(h.length!==6)return .5;var r=parseInt(h.slice(0,2),16)/255,g=parseInt(h.slice(2,4),16)/255,b=parseInt(h.slice(4,6),16)/255;return .2126*r+.7152*g+.0722*b;},
  start:function(fam){var K=PS_T210.k;if(fam==='paver'){K.startCase('pavers');}return 1;},
  run:function(fam,text){var K=PS_T210.k,o={said:[],not:[],p:null};
    if(fam==='brick'){o.said=(PS_T110.brick(text)||[]).map(String);}
    else if(fam==='timber'){o.said=(PS_T110.timber(text)||[]).map(String);}
    else if(fam==='cut'){var p=PS_T228.read(text);o.p=p;o.said=(p.covered||[]).map(function(c){return String(c.asked)+' -> '+String(c.setting);});}
    else if(fam==='paver'){var ta=document.querySelector('.pr210 textarea'),b=document.querySelector('.pr210 button[data-a=go]');if(ta&&b){ta.value=text;ta.dispatchEvent(new Event('input',{bubbles:true}));b.click();}else{PS_T210.apply(text);}}
    window.__b240.last=o;return 1;},
  check:function(fam,expr){var K=PS_T210.k,S=K.S(),F=S.field,P=S.paver,L=S.lat||{},B=S.brick,o=window.__b240.last||{},p=o.p||{},lum=window.__b240.lum;
    if(fam==='paver'){var T=PS_T210.last||{};o.said=(T.said||[]).map(String);o.not=(T.not||[]).map(String);}
    var R=o.said||[],N=(o.not||[]).concat(R.filter(function(x){return /not used/i.test(x);}));
    if(fam==='cut'){N=N.concat((p.covered||[]).filter(function(c){return /^not used/i.test(String(c.setting));}).map(function(c){return String(c.asked)+' '+String(c.setting);}));}
    var said=function(re){return R.some(function(x){return re.test(x);});},nu=function(re){return N.some(function(x){return re.test(x);});};
    var pal=function(){var n=Math.max(1,+P.types||0);return String(P.palette||'').split(/[,;\s]+/).filter(Boolean).slice(0,n);};
    var trees=function(){if(F.kind==='curves'&&F.curves&&/pads|holes/.test(String(P.rule224||'')))return String(F.curves.pts||'').split('|').filter(Boolean).length;return -1;};
    var grad=function(){var a='';try{var q=JSON.parse(P.arr226||'null');if(q){a=q.k+(q.mod2?' '+q.mod2.k+' mod2':'')+(q.dir?' '+q.dir:'');}}catch(e){}return a+' '+F.kind+(F.kind==='gradient'?' '+F.gradient.dir:'');};
    var ok=false,err='';try{ok=!!eval(expr);}catch(e){err=e.message;}
    var got={kind:F.kind,mat:S.material,W:S.width,H:S.height};
    if(fam==='brick')got.brick={op:B.op,d2:B.d2,open:B.open,split:B.splitDo,col2:B.col2,bond:B.bond,form:B.form,shift:B.shiftMax,door:B.door};
    if(fam==='timber')got.lat={kind:L.kind,mode:L.sMode,dir:L.scDir,drive:L.scDrive,sec:L.scSec,fin:L.scFin,win:L.sWin,len:L.len,h:L.height,waves:L.waves};
    if(fam==='paver')got.paver={tiling:P.tiling,size:P.size,types:P.types,pal:pal().join(' '),rule:P.rule224,trees:trees(),grad:grad()};
    if(fam==='cut')got.p={mode:p.mode,pattern:p.pattern,material:p.material,shape:p.perf&&p.perf.shape,stagger:p.perf&&p.perf.stagger,rowPitch:p.perf&&p.perf.rowPitch,image:p.omb&&p.omb.image};
    if(F.kind&&F[F.kind])got.field=JSON.stringify(F[F.kind]).slice(0,120);
    return {ok:ok,err:err,said:R,not:N,got:got};}
};1
"""


def main():
    args = sys.argv[1:]
    data = json.load(io.open(CASES, encoding="utf-8"))
    cases = data["cases"]
    idx = list(range(len(cases)))
    if "--only" in args:
        idx = [int(args[args.index("--only") + 1])]
    if "--fam" in args:
        f = args[args.index("--fam") + 1]
        idx = [i for i in idx if cases[i]["fam"] == f]
    rows = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = b.new_context(viewport={"width": 1600, "height": 1000}).new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(pathlib.Path(os.path.abspath(PAGE)).as_uri())
        pg.wait_for_timeout(4000)
        pg.evaluate("(()=>{var w=document.getElementById('welcome');if(w)w.classList.add('hidden');})()")
        pg.evaluate(PRE)
        for i in idx:
            c = cases[i]
            fam = c["fam"]
            try:
                pg.evaluate("([f])=>window.__b240.start(f)", [fam])
                pg.wait_for_timeout(1400 if fam == "paver" else 50)
                pg.evaluate("([f,t])=>window.__b240.run(f,t)", [fam, c["text"]])
                pg.wait_for_timeout(3600 if fam == "paver" else 120)
                r = pg.evaluate("([f,e])=>window.__b240.check(f,e)", [fam, c["check"]])
            except Exception as e:
                r = {"ok": False, "err": str(e)[:300], "said": [], "not": [], "got": {}}
            r["i"] = i
            r["fam"] = fam
            r["text"] = c["text"]
            r["want"] = c.get("want", "")
            rows.append(r)
            print(("PASS " if r["ok"] else "FAIL ") + str(i).rjust(2) + " " + fam.ljust(6) + " " + c["text"][:80] + ("  ERR " + r["err"] if r.get("err") else ""))
            sys.stdout.flush()
        b.close()
    n = sum(1 for r in rows if r["ok"])
    by = {}
    for r in rows:
        by.setdefault(r["fam"], [0, 0])
        by[r["fam"]][1] += 1
        by[r["fam"]][0] += 1 if r["ok"] else 0
    lines = ["# Pass 240 bench: " + str(n) + " of " + str(len(rows)) + " pass", "",
             "Page: " + os.path.basename(PAGE), "",
             " | ".join(k + " " + str(v[0]) + "/" + str(v[1]) for k, v in by.items()), ""]
    for r in rows:
        lines.append("- **" + ("pass" if r["ok"] else "FAIL") + "** [" + r["fam"] + "] " + r["text"])
        lines.append("  - wants: " + r["want"])
        lines.append("  - read as: " + "; ".join(r.get("said") or []))
        if r.get("not"):
            lines.append("  - not used: " + "; ".join(r["not"]))
        if not r["ok"]:
            lines.append("  - got: " + json.dumps(r.get("got"))[:400])
    if errs:
        lines += ["", "Page errors: " + json.dumps(errs[:8])[:1500]]
    io.open(os.path.join(REPORT_DIR, "prompt240-report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("%d of %d pass  %s" % (n, len(rows), " ".join(k + " " + str(v[0]) + "/" + str(v[1]) for k, v in by.items())))
    sys.exit(0 if n == len(rows) else 1)


if __name__ == "__main__":
    main()
