"""Make the Maybe Reels: 1080x1920 MP4s where the line appears phrase by phrase,
then an end card, with the Maybe Podcast piano underneath.

    python scripts/render_reels.py q031 q033   # these
    python scripts/render_reels.py --upcoming  # every Reel due in the next 21 days that isn't made yet

Video: H.264 30 fps, AAC audio, under Instagram's Reels limits. Text stays inside
the area Instagram doesn't cover with its buttons and caption.
"""
import json, os, re, subprocess, sys, tempfile, pathlib
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_cards import FACES, NAVY, CREAM, RED, ROOT
from schedule import plan, load, DAYS

FPS = 30
AUDIO = ROOT / "audio" / "maybe-theme.mp3"
posts = json.load(open(ROOT / "posts.json"))
BY_ID = {it["id"]: (k, i, it) for k in posts for i, it in enumerate(posts[k], 1)}


def chunks(text):
    """Split a line into short phrases: at punctuation, else every 3–4 words."""
    out = []
    for part in re.split(r"(?<=[,.;:?!—])\s+", text.strip()):
        w = part.split()
        while len(w) > 5:
            out.append(" ".join(w[:4])); w = w[4:]
        if w: out.append(" ".join(w))
    return out


def timeline(phrases):
    t, starts = 1.1, []
    for p in phrases:
        starts.append(t)
        t += max(0.55, 0.27 * len(p.split()))
    hold = 2.6 + 0.06 * sum(len(p.split()) for p in phrases)
    end_at = t + hold
    return starts, end_at, end_at + 3.0  # end card lasts 3 s


def page(kind, n, item, phrases, starts, end_at):
    bg, fg, accent = (NAVY, CREAM, "#E2575C") if n % 2 == 0 or kind != "quote" else (CREAM, NAVY, RED)
    spans = " ".join(f"<span class='ph' data-s='{s:.3f}'>{p}</span>" for p, s in zip(phrases, starts))
    label = item.get("stage") or ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
{FACES}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;background:{bg};color:{fg};overflow:hidden}}
.serif{{font-family:'Zodiak','Fraunces',Georgia,serif}}
.sans{{font-family:'Satoshi','Manrope',Helvetica,Arial,sans-serif}}
#main,#end{{position:absolute;left:96px;right:96px;top:250px;bottom:420px;display:flex;flex-direction:column}}
.word{{font-size:64px;line-height:1;letter-spacing:-.5px}}
.dots{{display:inline-flex;gap:10px;margin-left:10px;transform:translateY(-5px)}}
.dots i{{width:12px;height:12px;border-radius:50%;background:{accent};display:block}}
.mid{{flex:1;display:flex;flex-direction:column;justify-content:center}}
.mark{{font-size:240px;line-height:.6;height:104px;color:{accent}}}
.txt{{font-size:82px;line-height:1.17;letter-spacing:-.4px;text-wrap:pretty}}
.ph{{display:inline;opacity:0}}
.label{{font-weight:700;font-size:24px;letter-spacing:3px;text-transform:uppercase;opacity:.72}}
#end{{align-items:center;justify-content:center;text-align:center;opacity:0}}
#end .word{{font-size:150px}}
#end .dots{{gap:20px;margin-left:18px;transform:translateY(-12px)}}
#end .dots i{{width:24px;height:24px}}
#end .sub{{font-size:46px;margin-top:56px;line-height:1.2}}
#end .url{{font-weight:500;font-size:34px;letter-spacing:1px;margin-top:40px;opacity:.85}}
</style></head><body>
<div id="main">
 <div class="word serif">Maybe<span class="dots"><i></i><i></i><i></i></span></div>
 <div class="mid"><div class="mark serif">“</div><div class="txt serif">{spans}</div></div>
 <div class="label sans">{label}</div>
</div>
<div id="end">
 <div class="word serif">Maybe<span class="dots"><i></i><i></i><i></i></span></div>
 <div class="sub serif">Turn What‑Ifs into<br>Brave Next Steps</div>
 <div class="url sans">maybeproject.com</div>
</div>
<script>
const END={end_at:.3f};
const ease=x=>x<=0?0:x>=1?1:1-Math.pow(1-x,3);
window.fit=()=>{{const mid=document.querySelector('.mid'),t=document.querySelector('.txt');
 document.querySelectorAll('.ph').forEach(p=>p.style.opacity=1);
 let s=parseFloat(getComputedStyle(t).fontSize);
 while(mid.scrollHeight>mid.clientHeight&&s>40){{s-=2;t.style.fontSize=s+'px';}}
 document.querySelectorAll('.ph').forEach(p=>p.style.opacity=0);return s;}};
window.frame=(t)=>{{
 const main=document.getElementById('main'),end=document.getElementById('end');
 const head=ease((t-0.1)/0.6);
 main.querySelector('.word').style.opacity=head;
 main.querySelector('.mark').style.opacity=ease((t-0.4)/0.6);
 main.querySelector('.label').style.opacity=0.72*ease((t-0.7)/0.6);
 document.querySelectorAll('#main .dots i').forEach((d,i)=>{{
   const on=ease((t-0.3-0.18*i)/0.25), pulse=0.55+0.45*Math.abs(Math.sin((t*1.3)-i*0.6));
   d.style.opacity=on*pulse; }});
 document.querySelectorAll('.ph').forEach(p=>{{const k=ease((t-parseFloat(p.dataset.s))/0.45);
   p.style.opacity=k; p.style.position='relative'; p.style.top=((1-k)*18)+'px';}});
 const x=ease((t-END)/0.7);
 main.style.opacity=1-x; end.style.opacity=x;
 document.querySelectorAll('#end .dots i').forEach((d,i)=>{{
   d.style.opacity=ease((t-END-0.4-0.25*i)/0.3);}});
}};
</script></body></html>"""


def render(pid, out_dir):
    kind, n, item = BY_ID[pid]
    phrases = chunks(item["text"])
    starts, end_at, total = timeline(phrases)
    out = out_dir / f"{pid}.mp4"
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        exe = os.environ.get("CHROME_PATH")
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.set_content(page(kind, n, item, phrases, starts, end_at), wait_until="load")
        pg.evaluate("document.fonts.ready.then(() => fit())")
        frames = int(total * FPS)
        for f in range(frames):
            pg.evaluate(f"frame({f / FPS})")
            pg.screenshot(path=f"{tmp}/f{f:05d}.jpg", type="jpeg", quality=92)
        b.close()
        audio = []
        if AUDIO.exists():
            fade = max(0.0, total - 1.6)
            audio = ["-ss", "0", "-t", f"{total:.2f}", "-i", str(AUDIO),
                     "-af", f"afade=t=in:d=0.6,afade=t=out:st={fade:.2f}:d=1.6,volume=0.85",
                     "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.jpg",
                        *audio[:6], "-map", "0:v", *(["-map", "1:a"] if audio else []), *audio[6:],
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-r", str(FPS), "-movflags", "+faststart", str(out)], check=True)
    # cover frame for the grid: the full line, just before the end card
    json.dump({"thumb_ms": int((end_at - 0.3) * 1000), "seconds": round(total, 1)},
              open(out_dir / f"{pid}.json", "w"))
    print(f"{pid}: {total:.1f}s -> {out.relative_to(ROOT)}")
    return out


def keep_ids(days=21, back=7):
    """Reels worth keeping: the last week's (in case a run is late) and the next three weeks'."""
    cfg, ps = load()
    today = date.today()
    out = set()
    for k in range(-back, days):
        d = today + timedelta(k)
        if d >= date.fromisoformat(cfg["start_date"]) and DAYS[d.weekday()] in cfg.get("reel_days", []):
            out.add(plan(d, cfg, ps)["post"]["id"])
    return out


def upcoming(days=21):
    cfg, ps = load()
    today = date.today()
    ids = []
    for k in range(days):
        d = max(today, date.fromisoformat(cfg["start_date"])) + timedelta(k)
        if DAYS[d.weekday()] in cfg.get("reel_days", []):
            pid = plan(d, cfg, ps)["post"]["id"]
            if not (ROOT / "reels" / f"{pid}.mp4").exists(): ids.append(pid)
    return ids


if __name__ == "__main__":
    out_dir = ROOT / "reels"; out_dir.mkdir(exist_ok=True)
    ids = upcoming() if "--upcoming" in sys.argv else [a for a in sys.argv[1:] if not a.startswith("-")]
    if "--prune" in sys.argv:  # drop old videos so the repository doesn't grow forever
        keep = keep_ids()
        for f in out_dir.glob("*.*"):
            if f.stem not in keep: f.unlink(); print(f"removed {f.name}")
    for pid in ids:
        render(pid, out_dir)
    if not ids: print("Nothing to make.")
