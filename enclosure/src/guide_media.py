"""Makes the files that go with the assembly guide, out of the guide itself: three PDF files and the draft film.

uv run --with playwright python enclosure/src/guide_media.py paper                          parts, missing measurements and fit report as PDF
uv run --with playwright --with av --with pillow python enclosure/src/guide_media.py film   the draft film, 1920 x 1080, as MP4. Takes some minutes
   --jobs 4      how many pictures are made at the same time
   --only 14 18  only these steps, as a test. Written beside the film as draft_steps.mp4

It opens assembly_guide.html in Edge without a window. Nothing goes to the internet. Run guide_build.py first.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from fractions import Fraction
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "out/07_assembly_guide"
PAGE = OUT / "assembly_guide.html"
PAPERS = {"parts": ("parts_inventory.pdf", "All parts with their numbers"), "measure": ("missing_measurements.pdf", "What we still need from you"), "report": ("fit_report.pdf", "Fit and clearance report")}
FILM = OUT / "assembly_film_draft.mp4"
WIDE, HIGH, FPS = 1920, 1080, 30


def browser(p):
    return p.chromium.launch(channel="msedge", headless=True, args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])


def opened(b, query, size, guide=PAGE):
    """The guide in a page. Errors of the page stop the work."""
    page = b.new_context(viewport={"width": size[0], "height": size[1]}).new_page()
    wrong = []
    page.on("pageerror", lambda e: wrong.append(str(e)))
    page.goto(guide.as_uri() + query)
    page.wait_for_selector("body.ready", state="attached", timeout=60000)
    return page, wrong


def paper():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = browser(p)
        for which, (name, head) in PAPERS.items():
            page, wrong = opened(b, f"?paper={which}", (1100, 800))
            page.wait_for_selector("body.printed", state="attached", timeout=60000)
            foot = f'<div style="width:100%;font:8px Segoe UI,sans-serif;color:#5b6675;padding:0 12mm;display:flex;justify-content:space-between"><span>HIL bench box · {head}</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
            page.pdf(path=str(OUT / name), format="A4", print_background=True, display_header_footer=True, header_template="<span></span>", footer_template=foot, margin={"top": "13mm", "bottom": "15mm", "left": "12mm", "right": "12mm"})
            assert not wrong, wrong
            print(f"wrote {(OUT / name).name}: {(OUT / name).stat().st_size / 1e6:.1f} MB", flush=True)
        b.close()


def piece(first, last, target, guide):
    """Pictures first to last - 1 of the film as one H.264 file. Equal moments are drawn only once."""
    import base64
    import io
    import av
    from PIL import Image
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = browser(p)
        page, wrong = opened(b, "?film=1", (WIDE, HIGH), guide)
        page.wait_for_timeout(1200)                                         # the photos on the boards need a moment
        cdp, old, frame, drawn = page.context.new_cdp_session(page), None, None, 0
        box = av.open(str(target), "w")
        s = box.add_stream("libx264", rate=FPS, options={"crf": "20", "preset": "veryfast", "tune": "animation"})
        c = s.codec_context
        c.width, c.height, c.pix_fmt = WIDE, HIGH, "yuv420p"
        for i in range(first, last):
            sign = page.evaluate("t => film.frame(t)", i / FPS)
            if sign != old:
                old, drawn = sign, drawn + 1
                raw = base64.b64decode(cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 95})["data"])
                frame = Image.open(io.BytesIO(raw)).convert("RGB")
            q = av.VideoFrame.from_image(frame)
            q.pts = i - first
            box.mux(s.encode(q))
        box.mux(s.encode())
        box.close()
        b.close()
        assert not wrong, wrong
    print(f"pictures {first} to {last - 1}: {drawn} drawn", flush=True)


def length():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = browser(p)
        page, _ = opened(b, "?film=1", (WIDE, HIGH))
        out = page.evaluate("() => ({long: film.long, chapters: film.chapters})")
        b.close()
    return out


def film(jobs, only):
    import av
    start, plan = time.time(), length()                                     # all pieces read the same copy of the guide, so it may be built anew meanwhile
    marks = plan["chapters"] + [[plan["long"], ""]]
    steps = [(marks[n - 1][0], marks[n][0], marks[n - 1][1]) for n in (only or range(1, len(marks)))]
    spans = [q[:2] for q in steps] if only else [(0, plan["long"])]
    parts = []                                                              # pieces of about 12 seconds, so that all jobs are busy to the end
    for a, z in spans:
        i, end = round(a * FPS), round(z * FPS)
        while i < end:
            j = min(i + 12 * FPS, end)
            parts.append((i, end if end - j < 3 * FPS else j))
            i = parts[-1][1]
    target = OUT / "draft_steps.mp4" if only else FILM
    with tempfile.TemporaryDirectory() as folder:
        guide = Path(folder) / "guide.html"
        shutil.copyfile(PAGE, guide)
        files, waiting, running = [Path(folder) / f"{k:04d}.mp4" for k in range(len(parts))], list(range(len(parts))), {}
        while waiting or running:
            while waiting and len(running) < jobs:
                k = waiting.pop(0)
                running[k] = subprocess.Popen([sys.executable, __file__, "piece", str(parts[k][0]), str(parts[k][1]), str(files[k]), str(guide)])
            for k, job in list(running.items()):
                if job.poll() is not None:
                    assert job.returncode == 0, f"piece {k} failed"
                    del running[k]
            time.sleep(0.1)
        with av.open(str(target), "w", options={"movflags": "+faststart"}) as out:
            stream, at, names, t = None, 0, [], 0.0                          # one chapter for each step: VLC and others can jump to it
            for i, (a, z, words) in enumerate(steps):
                names.append({"id": i, "start": round(t * 1000), "end": round((t + z - a) * 1000), "time_base": Fraction(1, 1000), "metadata": {"title": words}})
                t += z - a
            out.set_chapters(names)
            for k, f in enumerate(files):
                with av.open(str(f)) as q:
                    src = q.streams.video[0]
                    if stream is None:
                        stream = out.add_stream_from_template(src)
                    step = int(src.time_base.denominator / src.time_base.numerator / FPS)
                    for packet in q.demux(src):
                        if packet.dts is None:
                            continue
                        packet.pts += at * step
                        packet.dts += at * step
                        packet.stream = stream
                        out.mux(packet)
                at += parts[k][1] - parts[k][0]
    print(f"wrote {target.name}: {at / FPS:.0f} s, {target.stat().st_size / 1e6:.1f} MB, made in {time.time() - start:.0f} s")


if __name__ == "__main__":
    if sys.argv[1:2] == ["piece"]:
        piece(int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]))
    else:
        q = argparse.ArgumentParser()
        q.add_argument("what", choices=["paper", "film"])
        q.add_argument("--jobs", type=int, default=4)
        q.add_argument("--only", type=int, nargs="*", default=[])
        a = q.parse_args()
        paper() if a.what == "paper" else film(a.jobs, a.only)
