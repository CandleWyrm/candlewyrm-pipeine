"""Build desk/index.html, Evan's "what do I upload next" page, from state/channel_state.json.

Each chapter that is "ready to upload" needs a run_url: the Claude run that delivered its files.
Publish the result to the existing artifact (state: upload_desk.slug); never create a second one.
"""
import base64, datetime, html, io, json, pathlib, re
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
state = json.loads((ROOT / "state/channel_state.json").read_text())
esc = html.escape


def details(key):
    text = (ROOT / f"chapters/{key}/youtube_details.txt").read_text()
    parts = re.split(r"^(TITLE|DESCRIPTION|TAGS|SETTINGS)\n", text, flags=re.M)[1:]
    return {parts[i]: parts[i + 1].strip() for i in range(0, len(parts), 2)}


def thumb(key):
    im = Image.open(ROOT / f"assets/{key}/thumbnail.jpg").convert("RGB").resize((960, 540))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=84)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def day(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%b} {d.day}"


def copy_box(key, name, text):
    i = f"{key}-{name.lower()}"
    return (f'<section class="copy"><header><h3>{name}</h3><button data-for="{i}">Copy {name.lower()}</button></header>'
            f'<pre id="{i}">{esc(text)}</pre></section>')


def card(key, c, first):
    d = details(key)
    settings = "".join(f"<li>{esc(s)}</li>" for s in d["SETTINGS"].splitlines() if not s.startswith("Thumbnail"))
    label = "Upload this one next" if first else "Then this one"
    body = f"""<p class="when">Ready since {day(c['built'])}</p>
<ol><li>Open the run and download the video and thumbnail. They are the file cards in the chat.</li>
<li>In YouTube Studio, choose Create, then Upload videos.</li><li>Paste the text below and add the thumbnail.</li></ol>
<p class="go"><a class="main" href="{esc(c['run_url'])}">Get the video files</a><a href="https://studio.youtube.com">Open YouTube Studio</a></p>
{copy_box(key, "Title", d["TITLE"])}{copy_box(key, "Description", d["DESCRIPTION"])}{copy_box(key, "Tags", d["TAGS"])}
<h3>Settings</h3><ul>{settings}</ul>"""
    pic = f'<img src="{thumb(key)}" alt="Thumbnail for {esc(c["title"])}" width="960" height="540">'
    if first:
        return f'<article>{pic}<div class="in"><p class="tag">{label}</p><h2>{esc(c["title"])}</h2>{body}</div></article>'
    return (f'<details><summary>{pic}<span><span class="tag">{label}</span><strong>{esc(c["title"])}</strong>'
            f'<small>Tap for the files and text</small></span></summary><div class="in">{body}</div></details>')


chapters = state["chapters"]
ready = [(k, c) for k, c in chapters.items() if c["status"] == "ready to upload"]
live = [c for c in chapters.values() if c["status"] == "live"]
missing = [k for k, c in ready if not c.get("run_url")]
if missing:
    raise SystemExit(f"run_url missing in state for: {', '.join(missing)}")
n = len(ready)
head = "Nothing to upload" if not n else f"{n} video{'s' * (n > 1)} waiting for you"
cards = "".join(card(k, c, i == 0) for i, (k, c) in enumerate(ready)) or "<p>The next one shows up here when it is built.</p>"
done = "".join(f'<li><a href="https://youtu.be/{esc(c["youtube_id"])}">{esc(c["title"])}</a> ({day(c["published"])})</li>' for c in live)
now = datetime.datetime.now(datetime.timezone.utc).date().isoformat()

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Candlewyrm upload desk</title>
<meta name="claude:search" content="An upload checklist for the Candlewyrm video channel. It shows which finished videos are waiting, links to the run that holds each one's files, and has the YouTube title, description and tags ready to copy. Dark page with gold lettering and painted thumbnails.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel:wght@500&family=EB+Garamond:wght@400;600&display=swap">
<style>:root{{color-scheme:dark;--bg:#171310;--up:#251e19;--ink:#efe6d6;--dim:#b9ab97;--gold:#f8e8c4}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:18px/1.5 "EB Garamond",Georgia,serif;overflow-x:clip}}
main{{max-width:820px;margin:auto;padding:28px 16px 56px}}h1,h2{{font-family:Cinzel,Georgia,serif;font-weight:500;color:var(--gold);line-height:1.15;margin:0}}
h1{{font-size:clamp(30px,6vw,44px);margin-bottom:22px}}h2{{font-size:clamp(23px,4vw,30px)}}h3{{font-size:18px;margin:0}}
article,details{{background:var(--up);border-radius:10px;overflow:hidden;margin-bottom:18px}}img{{display:block;width:100%;height:auto}}
.in{{padding:18px}}.tag{{color:var(--dim);margin:0 0 4px;display:block}}.when{{color:var(--dim);margin:6px 0}}ol,ul{{padding-left:22px}}
.go{{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 24px}}.go a,button{{font:600 17px/1.2 "EB Garamond",Georgia,serif;min-height:44px;padding:12px 18px;border-radius:8px;border:1px solid var(--dim);color:var(--ink);background:none;text-decoration:none;cursor:pointer}}
.go .main{{background:var(--gold);border-color:var(--gold);color:#171310}}a{{color:var(--gold)}}:focus-visible{{outline:3px solid #fff;outline-offset:2px}}
.copy{{margin-bottom:18px}}.copy header{{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:6px}}
pre{{margin:0;padding:12px;background:var(--bg);border-radius:8px;white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;font-size:16px;max-height:220px;overflow-y:auto}}
summary{{display:grid;grid-template-columns:minmax(110px,220px) 1fr;gap:14px;align-items:center;cursor:pointer;padding:12px;list-style:none}}summary::-webkit-details-marker{{display:none}}
summary img{{border-radius:6px}}summary strong{{display:block;font-size:19px;line-height:1.25}}small,footer{{color:var(--dim);font-size:16px}}footer{{margin-top:32px}}</style></head>
<body><main><h1>{head}</h1>{cards}
<footer><h3>Already on YouTube</h3><ul>{done}</ul><p>Last updated {day(now)}. An upload can take up to a day to move off this list.</p></footer></main>
<script>{{document.addEventListener("click",async e=>{{const b=e.target.closest("button[data-for]");if(!b)return;const p=document.getElementById(b.dataset.for),was=b.dataset.was||=b.textContent;
try{{await navigator.clipboard.writeText(p.textContent);b.textContent="Copied"}}catch{{getSelection().selectAllChildren(p);b.textContent="Selected, now copy"}}setTimeout(()=>b.textContent=was,1800)}})}}</script></body></html>"""
out = ROOT / "desk/index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(page)
print(out, len(page), head)
