"""Turn writing/medium-article.md into a page whose text can be copied into Medium with its formatting.
Usage: python writing/make_html.py"""
import html
import re
from pathlib import Path

HERE = Path(__file__).parent
src = (HERE / "medium-article.md").read_text(encoding="utf-8")
out, kind, code = [], None, False


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"<em>\1</em>", t)
    return re.sub(r"(https?://[^\s<]+)", r'<a href="\1">\1</a>', t)


def close():
    global kind
    if kind:
        out.append(f"</{kind}>")
        kind = None


for line in src.split("\n"):
    if line.startswith("```"):
        close()
        out.append("</pre>" if code else "<pre>")
        code = not code
        continue
    if code:
        out.append(html.escape(line, quote=False))
        continue
    numbered = re.match(r"\d+\. (.*)", line)
    if line.startswith("# "):
        close(); out.append(f"<h1>{inline(line[2:])}</h1>")
    elif line.startswith("## "):
        close(); out.append(f"<h2>{inline(line[3:])}</h2>")
    elif line.startswith("- ") or numbered:
        want = "ol" if numbered else "ul"
        if kind != want:
            close(); out.append(f"<{want}>"); kind = want
        out.append(f"<li>{inline(numbered.group(1) if numbered else line[2:])}</li>")
    elif line.startswith("> "):
        close(); out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
    elif line.strip():
        close(); out.append(f"<p>{inline(line)}</p>")
    else:
        close()
close()

page = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Heist article for Medium</title>
<style>
body{margin:0;background:#fff;color:#111;font:19px/1.6 Georgia,"Times New Roman",serif}
#help{position:sticky;top:0;background:#111;color:#fff;font:15px/1.4 "Segoe UI",Arial,sans-serif;padding:12px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap;user-select:none;-webkit-user-select:none}
#help button{font:600 15px "Segoe UI",Arial,sans-serif;padding:8px 16px;border:0;background:#ee4423;color:#fff;cursor:pointer}
#help button:focus-visible{outline:3px solid #fff;outline-offset:2px}
article{max-width:720px;margin:32px auto 80px;padding:0 20px}
h1{font:700 34px/1.2 Georgia,serif}h2{font:700 24px/1.3 Georgia,serif;margin-top:38px}
pre{background:#f3f3f3;padding:14px;overflow-x:auto;font:14px/1.5 Consolas,monospace}
blockquote{border-left:3px solid #111;margin:0;padding-left:18px;font-style:italic}a{color:inherit}
</style></head><body>
<div id="help"><button id="copy" type="button">Copy the whole article</button><span id="say">Then click in a new Medium story and press Ctrl+V. Or press Ctrl+A, then Ctrl+C: this bar is left out of the copy.</span></div>
<article id="article">
BODY
</article>
<script>
document.getElementById("copy").addEventListener("click", async () => {
  const el = document.getElementById("article"), say = document.getElementById("say");
  try {
    await navigator.clipboard.write([new ClipboardItem({ "text/html": new Blob([el.innerHTML], { type: "text/html" }), "text/plain": new Blob([el.innerText], { type: "text/plain" }) })]);
    say.textContent = "Copied. Click in a new Medium story and press Ctrl+V.";
  } catch (e) {
    const range = document.createRange(); range.selectNodeContents(el); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(range);
    say.textContent = document.execCommand("copy") ? "Copied. Click in a new Medium story and press Ctrl+V." : "The article is selected. Press Ctrl+C, then paste into Medium with Ctrl+V.";
  }
});
</script>
</body></html>
""".replace("BODY", "\n".join(out))
(HERE / "medium-article.html").write_text(page, encoding="utf-8", newline="\n")
print("written", len(page), "bytes;", src.count("\n## "), "sections")
