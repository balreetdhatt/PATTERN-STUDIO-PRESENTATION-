# -*- coding: utf-8 -*-
"""Bench for the Text -> pattern reader.

Runs every brief in qa/prompts.json through the tool's own keyword reader
(heuristic -> validateProposal) inside headless Chrome, and checks it against what the
brief says it should produce. Writes qa/prompt-report.md and qa/prompt-report.json.

This is the no-model path: what a reader without Claude access gets. It is the floor.
The model should beat it, never fall below it, and every case here is also a statement
about what the prompt in schemaText() has to make clear.

    python qa/run-prompts.py            every case
    python qa/run-prompts.py --only 3   one case, by index
    python qa/run-prompts.py --keep     leave the built page to open by hand

Exit 0 all pass, 1 something failed, 2 the tool would not boot.
"""
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGE = os.environ.get("QA_PAGE") or os.path.join(ROOT, "pattern-studio.html")  # QA_PAGE: test a copy of the tool
REPORT_DIR = os.environ.get("QA_REPORT_DIR") or HERE
CASES = os.environ.get("QA_CASES") or os.path.join(HERE, "prompts.json")
BUILD = os.path.join(HERE, "_build")

EXPOSE = """
window.__pq=function(brief){
  var p=validateProposal(heuristic(brief));
  return {mode:p.mode,pattern:p.pattern,material:p.material,element:p.element,
    cell:p.cell,bar:p.bar,width:p.width,height:p.height,
    grad:p.grad&&p.grad.dir,relief:p.relief&&p.relief.style,
    image:(p.omb&&p.omb.image)||null,
    shape:(p.perf&&p.perf.shape)||null,back:(p.perf&&p.perf.back)||null,
    invert:!!((p.perf&&p.perf.invert)||(p.omb&&p.omb.invert)),
    levels:(p.perf&&p.perf.levels)||(p.omb&&p.omb.levels)||0,
    detail:(p.perf&&p.perf.detail)||(p.omb&&p.omb.detail)||0,
    contrast:(p.perf&&p.perf.contrast)||(p.omb&&p.omb.contrast)||0,
    thickness:p.thickness,arr:p.arr,cols:p.cols,rows:p.rows,gap:p.gap,words:(p.omb&&p.omb.words)||'',
    pitch:(p.perf&&p.perf.pitch)||(p.omb&&p.omb.pitch)||0,maxD:(p.perf&&p.perf.maxD)||0,
    patternName:(PATTERNS[p.pattern]||{}).name||p.pattern};
};
"""

RUNNER = """
<script>
window.addEventListener('error',function(e){window.__boot='error: '+e.message+' @'+e.lineno;});
setTimeout(function(){
  var out={ok:false,rows:[],boot:window.__boot||''};
  try{
    if(typeof window.__pq!=='function'){out.boot=out.boot||'the tool never finished booting';}
    else{
      out.ok=true;
      var cases=%s;
      for(var i=0;i<cases.length;i++){
        var got;
        try{got=window.__pq(cases[i]);}catch(e){got={error:e.message};}
        out.rows.push(got);
      }
    }
  }catch(e){out.boot='harness threw: '+e.message;}
  document.title='PROMPTS'+JSON.stringify(out);
},%d);
</script>
"""

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def find_chrome():
    env = os.environ.get("QA_CHROME")
    if env and os.path.exists(env):
        return env
    for c in CHROME_CANDIDATES:
        if os.path.exists(c):
            return c
    found = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("msedge")
    if found:
        return found
    sys.exit("No Chrome or Edge found. Set QA_CHROME to the executable.")


def build(briefs, delay):
    src = io.open(PAGE, encoding="utf-8").read()
    marker = "showTab('Pattern');\n})();"
    if src.count(marker) != 1:
        sys.exit("the tool's last lines changed; update EXPOSE in run-prompts.py")
    src = src.replace(marker, "showTab('Pattern');\n" + EXPOSE + "\n})();")
    src = src.replace("\n</body></html>",
                      (RUNNER % (json.dumps(briefs), delay)) + "\n</body></html>")
    # three.js is irrelevant here and only costs time
    src = src.replace(
        '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>', "")
    if not os.path.isdir(BUILD):
        os.makedirs(BUILD)
    out = os.path.join(BUILD, "prompts.html")
    io.open(out, "w", encoding="utf-8", newline="").write(src)
    return out


def check(expect, got):
    """Return a list of failures. Only keys present in `expect` are checked."""
    bad = []
    if got.get("error"):
        return ["threw: " + got["error"]]

    def eq(key, gotkey=None):
        if key in expect:
            g = got.get(gotkey or key)
            if g != expect[key]:
                bad.append("%s: wanted %r, got %r" % (key, expect[key], g))

    for k in ("mode", "pattern", "material", "element", "grad", "relief", "image", "shape", "back", "invert",
              "arr", "cols", "rows", "words", "pitch", "maxD"):
        eq(k)
    if "patternIn" in expect and got.get("pattern") not in expect["patternIn"]:
        bad.append("pattern: wanted one of %s, got %r" % (expect["patternIn"], got.get("pattern")))
    for key, gotkey, cmp in (
        ("cellMin", "cell", "min"), ("cellMax", "cell", "max"),
        ("barMin", "bar", "min"), ("barMax", "bar", "max"),
        ("widthMin", "width", "min"), ("widthMax", "width", "max"),
        ("heightMin", "height", "min"), ("heightMax", "height", "max"),
        ("thickMin", "thickness", "min"), ("thickMax", "thickness", "max"),
        ("levelsMin", "levels", "min"), ("detailMin", "detail", "min"),
        ("contrastMin", "contrast", "min"),
    ):
        if key in expect:
            g = got.get(gotkey)
            if g is None:
                bad.append("%s: %s was not set" % (key, gotkey))
            elif cmp == "min" and g < expect[key]:
                bad.append("%s: %s is %s, wanted at least %s" % (key, gotkey, g, expect[key]))
            elif cmp == "max" and g > expect[key]:
                bad.append("%s: %s is %s, wanted at most %s" % (key, gotkey, g, expect[key]))
    return bad


def main():
    args = sys.argv[1:]
    keep = "--keep" in args
    only = None
    if "--only" in args:
        only = int(args[args.index("--only") + 1])

    data = json.loads(io.open(CASES, encoding="utf-8").read())
    cases = data["cases"]
    if only is not None:
        cases = [cases[only]]
    briefs = [c["brief"] for c in cases]

    delay = 900
    page = build(briefs, delay)
    chrome = find_chrome()
    prof = os.path.join(tempfile.gettempdir(), "pattern-studio-prompt-profile")
    t0 = time.time()
    proc = subprocess.run(
        [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run",
         "--user-data-dir=" + prof, "--virtual-time-budget=%d" % (delay + 20000),
         "--dump-dom", pathlib.Path(page).as_uri()],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=int(os.environ.get("QA_TIMEOUT", "900")))
    ms = int((time.time() - t0) * 1000)
    if not keep:
        try:
            os.remove(page)
        except OSError:
            pass  # OneDrive keeps handles open; not worth failing over

    m = re.search(r"<title>PROMPTS(.*?)</title>", proc.stdout or "", re.S)
    if not m:
        print("the page never reported. Run with --keep and open qa/_build/prompts.html.")
        sys.exit(2)
    res = json.loads(m.group(1))
    if not res.get("ok"):
        print("the tool would not boot: " + (res.get("boot") or "no reason given"))
        sys.exit(2)

    rows, failed = [], 0
    for c, got in zip(cases, res["rows"]):
        bad = check(c.get("expect", {}), got)
        if bad:
            failed += 1
        rows.append({"brief": c["brief"], "why": c.get("why", ""), "expect": c.get("expect", {}),
                     "got": got, "bad": bad})

    md = ["# Text -> pattern: keyword reader bench", "",
          "%s %d briefs - **%d failed** - %d ms in the browser" % (
              time.strftime("%Y-%m-%d %H:%M"), len(rows), failed, ms),
          "",
          "This is the no-model path. The model should beat it; it must never fall below it.",
          ""]
    if failed:
        md += ["## What is wrong", ""]
        for r in rows:
            if not r["bad"]:
                continue
            md += ["**%s**" % r["brief"], "", "- why this case exists: %s" % r["why"]]
            md += ["- " + b for b in r["bad"]]
            md += ["- it chose: mode `%s`, pattern `%s` (%s), material `%s`, cell %s, bar %s"
                   % (r["got"].get("mode"), r["got"].get("pattern"), r["got"].get("patternName"),
                      r["got"].get("material"), r["got"].get("cell"), r["got"].get("bar")), ""]
    md += ["## Every case", "", "| | brief | mode | pattern | material | notes |", "|---|---|---|---|---|---|"]
    for r in rows:
        g = r["got"]
        md.append("| %s | %s | %s | %s | %s | %s |" % (
            "FAIL" if r["bad"] else "ok", r["brief"][:60].replace("|", "/"),
            g.get("mode"), g.get("pattern"), g.get("material"),
            ("; ".join(r["bad"])[:90] if r["bad"] else r["why"][:60]).replace("|", "/")))
    md.append("")
    io.open(os.path.join(REPORT_DIR, "prompt-report.md"), "w", encoding="utf-8", newline="").write("\n".join(md))
    io.open(os.path.join(REPORT_DIR, "prompt-report.json"), "w", encoding="utf-8", newline="").write(
        json.dumps({"failed": failed, "total": len(rows), "ms": ms, "rows": rows}, indent=1))

    print("%d briefs, %d failed  ->  %s" % (len(rows), failed, os.path.join(REPORT_DIR, "prompt-report.md")))
    for r in rows:
        if r["bad"]:
            print("  FAIL  %s" % r["brief"][:70])
            for b in r["bad"]:
                print("          %s" % b)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
