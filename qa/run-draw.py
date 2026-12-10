# -*- coding: utf-8 -*-
"""Bench for the text-to-picture step.

The tool asks Claude (through the page's `sample` capability) to DRAW a described scene as a
greyscale SVG, which becomes the tone field a tile or perforated panel carries. That call
cannot be made from a headless browser, so this bench takes the SVG as a file — written by a
person, or by the `pattern-studio-draw` agent standing in for the model — pushes it through
the tool's own pipeline (ombCleanSVG -> ombFromSVG -> ombGenerate) and measures what comes out:

  toneSpread   how much of black-to-white the drawing uses (under 0.45 it will not read)
  fidelity     correlation between the tone each tile was asked for and the tone it returns
  darkest spot where the darkest 2% of tiles sit (u,v in 0..1) — for the gondola brief this
               should be in the upper-left quadrant, where the cabin and the cables are
  brightest    spot where the brightest 2% of tiles sit — for the waves brief this is the foam,
               which the brief puts low in the panel
  skyTop       mean tone of the top band — the brief asks for a bright sky
  forestBR     mean tone of the lower-right quadrant — the brief asks for a dark forested flank
  skyBand      mean tone of the upper 60% of the panel (the waves brief's open sky)
  waveBand     mean tone of the lower 40% (the waves brief's surf, which must read darker)

and writes a PNG of the resulting tile panel next to the SVG, so the agent can look at it. Each
brief is drawn at its own panel size (BRIEF_DIMS) — the waves brief is a 3000x1200 mm perforated
screen, so pass --perf for it.

    python qa/run-draw.py path/to/drawing.svg [--brief gondola|waves] [--perf]

Exit 0 when every criterion for the named brief passes, 1 otherwise, 2 if the tool did not
boot or the SVG was refused.
"""
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGE = os.path.join(ROOT, "pattern-studio.html")
CH = os.environ.get("QA_CHROME") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# What a drawing of each default brief must do to count as reading. Numbers, not taste.
CRITERIA = {
    "gondola": {
        "toneSpreadMin": 0.5,
        "fidelityMin": 0.85,
        "darkestInUpperLeft": True,   # the cabin: darkest marks, upper-left quadrant
        "skyTopMin": 0.62,            # bright sky across the top band
        "forestBRMax": 0.42,          # dark forest, lower right
        "contrastSkyForestMin": 0.3,  # the two must be far apart
    },
    "waves": {
        "toneSpreadMin": 0.5,
        "fidelityMin": 0.8,
        "brightestInLowerThird": True,   # foam: brightest marks, low in the panel
        "skyBandMin": 0.55,              # open sky, upper 60% of the panel, must be bright
        "contrastSkyWaveMin": 0.12,      # the surf band must read darker than the sky above it
    },
}

# Real panel size (mm) each brief is drawn for; the default bench panel is the gondola's.
BRIEF_DIMS = {"gondola": (1800, 1350), "waves": (3000, 1200)}

JS = r"""
<script>
window.__r={ok:false};
window.addEventListener('error',function(e){window.__r.boot='error: '+e.message;});
setTimeout(async function(){
  try{
    var T=window.__draw;
    var svg=%s;
    T.S.omb.on=%s;T.S.perf.on=%s;T.S.width=%s;T.S.height=%s;T.S.arr='single';
    if(T.S.perf.on)T.S.perf.back=%s;
    T.S.omb.tileD=12.7;T.S.omb.pitch=16;T.S.omb.detail=0.4;T.S.omb.contrast=1.3;
    await T.ombFromSVG(svg);
    T.S.omb.src='prompt';T.S.omb.label='bench drawing';
    var G=T.generate(T.S);T.setG(G);
    var want=[],got=[],n=0,sumTop=0,nTop=0,sumBR=0,nBR=0,sumSky=0,nSky=0,sumWave=0,nWave=0,dark=[],bright=[];
    var items=G.omb?G.tiles:G.holes;
    var L=T.ombLight(T.S,T.S.omb.designAz,T.S.omb.designEl),V={x:0,y:0,z:1};
    for(var i=0;i<items.length;i++){var it=items[i];
      var x,y,t;
      if(G.omb){x=it.x;y=it.y;t=it.t;}
      else{var cx=0,cy=0;for(var k=0;k<it.pts.length;k++){cx+=it.pts[k].x;cy+=it.pts[k].y;}x=cx/it.pts.length;y=cy/it.pts.length;t=it.d;}
      var u=x/G.W,v=1-y/G.H;
      var tone=T.ombSample(u,v);
      want.push(tone);got.push(G.omb?(function(){var sh=T.ombShade(T.tileNormal(it.th,it.tilt),L,V,T.S.light,T.S.omb.spec);return Math.min(1,sh.d*0.6+sh.s);})():t);
      if(v<0.18){sumTop+=tone;nTop++;}
      if(u>0.55&&v>0.55){sumBR+=tone;nBR++;}
      if(v<0.6){sumSky+=tone;nSky++;}else{sumWave+=tone;nWave++;}
      dark.push([tone,u,v]);bright.push([tone,u,v]);}
    dark.sort(function(a,b){return a[0]-b[0];});
    bright.sort(function(a,b){return b[0]-a[0];});
    var k2=Math.max(1,Math.floor(dark.length*0.02)),du=0,dv=0;
    for(var j=0;j<k2;j++){du+=dark[j][1];dv+=dark[j][2];}du/=k2;dv/=k2;
    var k3=Math.max(1,Math.floor(bright.length*0.02)),bu=0,bv=0;
    for(var j2=0;j2<k3;j2++){bu+=bright[j2][1];bv+=bright[j2][2];}bu/=k3;bv/=k3;
    var lo=1,hi=0;for(var q=0;q<want.length;q++){if(want[q]<lo)lo=want[q];if(want[q]>hi)hi=want[q];}
    function corr(a,b){var n=a.length,ma=0,mb=0,i;for(i=0;i<n;i++){ma+=a[i];mb+=b[i];}ma/=n;mb/=n;var sab=0,saa=0,sbb=0;for(i=0;i<n;i++){var x=a[i]-ma,y=b[i]-mb;sab+=x*y;saa+=x*x;sbb+=y*y;}return (saa&&sbb)?sab/Math.sqrt(saa*sbb):0;}
    window.__r={ok:true,count:items.length,toneSpread:+(hi-lo).toFixed(3),fidelity:+corr(want,got).toFixed(3),
      darkest:{u:+du.toFixed(3),v:+dv.toFixed(3)},brightest:{u:+bu.toFixed(3),v:+bv.toFixed(3)},
      skyTop:+(nTop?sumTop/nTop:0).toFixed(3),forestBR:+(nBR?sumBR/nBR:0).toFixed(3),
      skyBand:+(nSky?sumSky/nSky:0).toFixed(3),waveBand:+(nWave?sumWave/nWave:0).toFixed(3)};
    T.render2D();
  }catch(e){window.__r={ok:false,boot:'threw: '+e.message};}
  document.title='DRAW'+JSON.stringify(window.__r);
},1300);
</script>
"""

EXPOSE = """window.__draw={S:S,generate:generate,ombFromSVG:ombFromSVG,ombSample:ombSample,ombLight:ombLight,ombShade:ombShade,
  tileNormal:tileNormal,render2D:render2D,setG:function(g){G=g;}};"""


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    svg_path = args[0]
    brief = args[args.index("--brief") + 1] if "--brief" in args else "gondola"
    perf = "--perf" in args
    svg = io.open(svg_path, encoding="utf-8").read()

    src = io.open(PAGE, encoding="utf-8").read()
    marker = "showTab('Pattern');\n})();"
    assert src.count(marker) == 1, "the tool's last lines changed; update EXPOSE in run-draw.py"
    src = src.replace(marker, "showTab('Pattern');\n" + EXPOSE + "\n})();")
    src = src.replace('<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>', "")
    w, h = BRIEF_DIMS.get(brief, (1800, 1350))
    back = "'backlit'" if (perf and brief == "waves") else "'none'"
    src = src.replace("\n</body></html>", (JS % (json.dumps(svg), "false" if perf else "true", "true" if perf else "false", w, h, back)) + "\n</body></html>")
    build = os.path.join(HERE, "_build")
    if not os.path.isdir(build):
        os.makedirs(build)
    page = os.path.join(build, "draw.html")
    io.open(page, "w", encoding="utf-8", newline="").write(src)

    png = os.path.abspath(os.path.splitext(svg_path)[0] + "-panel.png")
    prof = os.path.join(tempfile.gettempdir(), "ps-draw-profile")
    # one pass for the numbers (dump-dom), one for the picture (screenshot)
    r = subprocess.run([CH, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run",
                        "--user-data-dir=" + prof, "--virtual-time-budget=9000", "--dump-dom",
                        pathlib.Path(page).as_uri()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    m = re.search(r"<title>DRAW(.*?)</title>", r.stdout or "", re.S)
    if not m:
        print("the page never reported; run with the built page qa/_build/draw.html open by hand")
        sys.exit(2)
    res = json.loads(m.group(1))
    if not res.get("ok"):
        print("refused:", res.get("boot"))
        sys.exit(2)
    subprocess.run([CH, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run",
                    "--user-data-dir=" + prof + "-shot", "--virtual-time-budget=9000", "--window-size=1500,940",
                    "--screenshot=" + png, pathlib.Path(page).as_uri()],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=240)

    c = CRITERIA.get(brief, {})
    bad = []
    if res["toneSpread"] < c.get("toneSpreadMin", 0):
        bad.append("toneSpread %.2f < %.2f: the drawing is too flat to read" % (res["toneSpread"], c["toneSpreadMin"]))
    if abs(res["fidelity"]) < c.get("fidelityMin", 0):
        bad.append("fidelity %.2f: the panel does not reproduce the drawing" % res["fidelity"])
    if c.get("darkestInUpperLeft") and not (res["darkest"]["u"] < 0.55 and res["darkest"]["v"] < 0.55):
        bad.append("darkest marks at u=%.2f v=%.2f, not upper-left: the cabin is not where the brief put it" % (res["darkest"]["u"], res["darkest"]["v"]))
    if res["skyTop"] < c.get("skyTopMin", 0):
        bad.append("sky band tone %.2f < %.2f: the sky is not bright" % (res["skyTop"], c["skyTopMin"]))
    if res["forestBR"] > c.get("forestBRMax", 1):
        bad.append("lower-right tone %.2f > %.2f: the forest is not dark" % (res["forestBR"], c["forestBRMax"]))
    if res["skyTop"] - res["forestBR"] < c.get("contrastSkyForestMin", 0):
        bad.append("sky-forest contrast %.2f too small" % (res["skyTop"] - res["forestBR"]))
    if c.get("brightestInLowerThird") and not (res["brightest"]["v"] > 0.6):
        bad.append("brightest marks at v=%.2f, not low in the panel: the foam is not where the brief put it" % res["brightest"]["v"])
    if res["skyBand"] < c.get("skyBandMin", 0):
        bad.append("sky band tone %.2f < %.2f: the sky is not bright" % (res["skyBand"], c["skyBandMin"]))
    if res["skyBand"] - res["waveBand"] < c.get("contrastSkyWaveMin", 0):
        bad.append("sky-wave contrast %.2f too small" % (res["skyBand"] - res["waveBand"]))

    print(json.dumps(res))
    print("panel image ->", png)
    for b in bad:
        print("  FAIL", b)
    if not bad:
        print("  PASS: the drawing reads as the %s brief" % brief)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
