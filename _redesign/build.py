#!/usr/bin/env python3
"""Build the Hella Hacks redesign from this repo's posts, pages and images.

Usage: python _redesign/build.py [OUTPUT_DIR]   (default: _site_new)

Reads _config.yml, _posts/, _pages/, index.md and assets/ from the repo root and
writes a plain static site. Nothing in the repo is changed. See _redesign/README.md.
"""
import html, json, math, os, re, shutil, sys
from datetime import date
from xml.sax.saxutils import escape as xesc
import markdown, yaml

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SRC, "_site_new"))
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT + "/p")
shutil.copytree(SRC + "/assets", OUT + "/assets")
jf = OUT + "/assets/images/silk.jfif"
if os.path.exists(jf):  # .jfif is a JPEG; give it the usual extension
    shutil.copy(jf, OUT + "/assets/images/silk.jpg"); os.remove(jf)
shutil.copy(HERE + "/site.css", OUT + "/assets/site.css")
shutil.copy(HERE + "/site.js", OUT + "/assets/site.js")
DOMAIN = ""
if os.path.exists(SRC + "/CNAME"):
    shutil.copy(SRC + "/CNAME", OUT + "/CNAME")
    DOMAIN = open(SRC + "/CNAME").read().strip()
SITE = "https://" + (DOMAIN or "freshprinceofhacking.github.io")

cfg = yaml.safe_load(open(SRC + "/_config.yml"))
A = cfg["author"]
EMAIL = next((l["url"][7:] for l in A["links"] if l["url"].startswith("mailto:")), "")
esc = lambda s: html.escape(str(s))


def split_fm(t):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", t, re.S)
    return (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else ({}, t)


def slugify(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower() or "post"


# Reading order. A post's id is its file name without the date, lowercased, with
# runs of other characters turned into "-": 2020-04-19-What-Is-A-VPN.md -> what-is-a-vpn.
# A post left out of every track still gets a page, under "Off track".
TRACKS = [
    ("start-here", "Start here", "Everyone", "Who's writing, the ground rules, and what this blog is about.",
     ["welcome", "disclaimer", "what-the-hell-is-what-the-hack"]),
    ("the-basics", "The basics", "Beginner", "How the internet's plumbing works: ports, VPNs, encryption, torrents, the dark web and ransomware.",
     ["ports-protocols", "what-is-a-vpn", "what-is-encryption", "what-is-bittorrent", "what-is-the-dark-web", "what-is-ransomware"]),
    ("stay-safe", "Stay safe", "Beginner", "Lock down your own accounts and devices: passwords, two-factor, email, phones and antivirus.",
     ["how-safe-is-my-password", "2fa", "email-security", "mobile-security", "are-antivirus-programs-obsolete"]),
    ("build-a-lab", "Build a lab", "Intermediate", "Set up a safe practice lab with VirtualBox and Kali Linux, then meet the tools.",
     ["intro-requirements", "setting-up-your-environment", "kali-tools"]),
    ("hack-it", "Hack it", "Intermediate", "Hands-on demos for your lab: Google dorks, phishing, packet sniffing, Wi-Fi cracking and Log4shell.",
     ["google-hacking", "phishing-for-credentials", "wireshark-password", "hacking-wifi", "log4shell-vulnerability", "exploiting-log4shell"]),
]
COVER = ["log4shell-vulnerability", "exploiting-log4shell"]  # home page cover story, part 1 and part 2
COVER_IMG = "assets/images/log4j_attack.png"

# ---------- load posts ----------
posts = {}
for fn in os.listdir(SRC + "/_posts"):
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})-(.*)\.(?:md|markdown)$", fn)
    if not m:
        continue
    fm, body = split_fm(open(f"{SRC}/_posts/{fn}", encoding="utf-8").read())
    if fm.get("published") is False:
        continue
    s = slugify(m[4])
    cats = fm.get("categories") or []
    cats = [cats] if isinstance(cats, str) else cats
    posts[s] = dict(slug=s, orig=m[4], fm=fm, body=body, title=fm.get("title", m[4]),
                    date=date(int(m[1]), int(m[2]), int(m[3])), cats=[str(c).strip() for c in cats],
                    img=((fm.get("header") or {}).get("image") or "").lstrip("/"), track=None, pos=None)
by_date = sorted(posts.values(), key=lambda p: p["date"], reverse=True)
missing = [s for t in TRACKS for s in t[4] if s not in posts]
if missing:
    sys.exit("TRACKS names posts that don't exist: " + ", ".join(missing))
for ti, t in enumerate(TRACKS):
    for i, s in enumerate(t[4]):
        posts[s].update(track=ti, pos=i)
track_name = lambda p: TRACKS[p["track"]][1] if p["track"] is not None else "Off track"


def local_link(url, root):
    m = re.match(r"https?://(?:www\.)?freshprinceofhacking\.(?:com|github\.io)/([^/]+)/([^/#?]+)/?", url)
    if m and slugify(m[2]) in posts:
        return f"{root}p/{slugify(m[2])}.html"
    return None


def render(body, root):
    body = body.replace("{{ site.url }}{{ site.baseurl }}/", root).replace("{{ site.url }}{{ site.baseurl }}", root.rstrip("/"))
    body = re.sub(r"\{:\s*(\.[\w\-]+)\}[ \t]+$", r"{: \1}", body, flags=re.M)
    body = re.sub(r"\{%.*?%\}", "", body)
    body = re.sub(r"^\{:\s*refdef.*?\}\s*$", "", body, flags=re.M)
    if re.search(r"^# ", body, re.M):  # content h1s become h2s; the page title is the only h1
        body = re.sub(r"^(#{1,5}) ", r"#\1 ", body, flags=re.M)
    md = markdown.Markdown(extensions=["extra", "attr_list", "sane_lists", "toc"], output_format="html5",
                           extension_configs={"toc": {"toc_depth": "2-3"}})
    out = md.convert(body).replace("silk.jfif", "silk.jpg")
    out = re.sub(r'href="(https?://(?:www\.)?freshprinceofhacking\.(?:com|github\.io)/[^"]*)"',
                 lambda m: f'href="{local_link(html.unescape(m[1]), root) or m[1]}"', out)
    out = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" rel="noopener"', out)
    out = out.replace("<img ", '<img loading="lazy" ')
    out = re.sub(r"(<table>.*?</table>)", r'<div class="scroll">\1</div>', out, flags=re.S)
    return out, md.toc_tokens


def text_of(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def clip(s, n):
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


search = []
for p in posts.values():
    h, toc = render(p["body"], "../")
    p["html"], p["toc"] = h, toc
    txt = text_of(h)
    p["mins"] = max(1, round(len(txt.split()) / 220))
    paras = [text_of(x) for x in re.findall(r"<p>(.*?)</p>", h, re.S)]
    paras = [x for x in paras if len(x) > 30]
    p["ex"] = clip(paras[0] if paras else txt, 150)
    search.append(dict(t=p["title"], u=f"p/{p['slug']}.html", k=track_name(p), x=txt))
json.dump(search, open(OUT + "/search.json", "w"), ensure_ascii=False, separators=(",", ":"))
N = len(posts)

# ---------- shared chrome ----------
I_SEARCH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
I_MOON = '<svg class="i-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>'
I_SUN = '<svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
FONTS = "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap"
NAV = [("Tracks", "tracks.html"), ("Archive", "posts.html"), ("About", "about.html")]
CURRENT = ' aria-current="page"'


def links_html(cls="links"):
    out = []
    for l in A["links"]:
        if l["url"].startswith("mailto:"):
            out.append(f'<a href="{esc(l["url"])}">{esc(l["label"])}</a><span class="mail">{esc(EMAIL)}</span>')
        else:
            out.append(f'<a href="{esc(l["url"])}" rel="noopener">{esc(l["label"])}</a>')
    return f'<div class="{cls}">{"".join(out)}</div>'


def page(title, desc, main, root="", cur=""):
    nav = "".join(f'<a href="{root}{u}"{CURRENT if cur == u else ""}>{t}</a>' for t, u in NAV)
    foot = "".join(f'<a href="{esc(l["url"])}" rel="noopener">{esc(l["label"])}</a>' for l in cfg["footer"]["links"])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="claude:search" content="{esc(desc)}">
<meta name="description" content="{esc(desc)}">
<script>try{{var t=localStorage.getItem('hh-theme');if(t)document.documentElement.dataset.hh=JSON.parse(t)}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="{root}assets/site.css">
<link rel="alternate" type="application/atom+xml" title="Hella Hacks" href="{root}feed.xml">
</head><body data-root="{root}">
<header class="top"><div class="wrap">
<a class="logo" href="{root}index.html" aria-label="Hella Hacks home"><b>~/</b>hella-hacks<span class="cur" aria-hidden="true"></span></a>
<nav class="nav" aria-label="Main">{nav}</nav>
<div class="tools"><button class="ib" id="searchbtn" type="button" aria-label="Search posts">{I_SEARCH}<span class="lbl">Search</span><kbd>/</kbd></button><button class="ib" id="theme" type="button" aria-label="Switch theme">{I_MOON}{I_SUN}</button></div>
</div></header>
{main}
<footer class="foot"><div class="wrap"><span>&copy; {esc(A['name'])} &middot; Hella Hacks, a cyber security blog from the {esc(A['location'])}</span><nav aria-label="Elsewhere">{foot}</nav></div></footer>
<div class="search" id="search" hidden role="dialog" aria-modal="true" aria-label="Search posts"><div class="sbox">
<div class="sin"><label for="q">$ grep -i</label><input id="q" type="search" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="wifi"><button class="ib sx" id="sclose" type="button" aria-label="Close search">esc</button></div>
<div class="sres" id="results"></div></div></div>
<script src="{root}assets/site.js"></script>
</body></html>"""


def w(path, s):
    os.makedirs(os.path.dirname(f"{OUT}/{path}"), exist_ok=True)
    open(f"{OUT}/{path}", "w", encoding="utf-8").write(s)


fmt = lambda d: d.strftime("%b ") + str(d.day) + d.strftime(", %Y")
track_attr = lambda t: " ".join(t[4])


def toc_html(tokens):
    if not tokens:
        return ""
    return "<ul>" + "".join(f'<li><a href="#{t["id"]}">{text_of(t["name"])}</a>{toc_html(t["children"])}</li>' for t in tokens) + "</ul>"


def count(tokens):
    return sum(1 + count(t["children"]) for t in tokens)


# ---------- post pages ----------
for p in posts.values():
    R = "../"
    t = TRACKS[p["track"]] if p["track"] is not None else None
    if t:
        seq = t[4]
        prev = posts[seq[p["pos"] - 1]] if p["pos"] > 0 else None
        nxt = posts[seq[p["pos"] + 1]] if p["pos"] + 1 < len(seq) else None
        nlabel = f"Next in {t[1]}"
        if not nxt and p["track"] + 1 < len(TRACKS):
            nt = TRACKS[p["track"] + 1]; nxt = posts[nt[4][0]]; nlabel = f"Next track: {nt[1]}"
        plabel = f"Previous in {t[1]}"
        crumbs = f'<a href="{R}index.html"><b>~/</b></a><a href="{R}tracks.html">tracks/</a><a href="{R}tracks.html#{t[0]}">{t[0]}/</a>{p["slug"]}'
        lvl = f'<span class="lv">{t[2]} &middot; {p["pos"] + 1} of {len(seq)} in {t[1]}</span>'
    else:
        i = by_date.index(p)
        prev = by_date[i + 1] if i + 1 < len(by_date) else None
        nxt = by_date[i - 1] if i > 0 else None
        nlabel, plabel = "Newer post", "Older post"
        crumbs = f'<a href="{R}index.html"><b>~/</b></a><a href="{R}posts.html">posts/</a>{p["slug"]}'
        lvl = '<span class="lv">Off track</span>'
    toc = toc_html(p["toc"]) if count(p["toc"]) >= 3 else ""
    hero = f'<img class="lead-img" src="{R}{esc(p["img"])}" alt="">' if p["img"] else ""
    side = ""
    if toc:
        side += f'<nav class="toc toc-s" aria-label="On this page"><h2>On this page</h2>{toc}</nav>'
    if t:
        side += f'<nav class="side-track" aria-label="{esc(t[1])} track" data-track="{track_attr(t)}"><h2>{esc(t[1])} track</h2><ol>' + "".join(
            f'<li data-slug="{s}"><a href="{s}.html"{CURRENT if s == p["slug"] else ""}><span class="dot"></span><span>{esc(posts[s]["title"])}</span></a></li>'
            for s in t[4]) + '</ol><div class="bar"><i></i></div><span class="cnt" data-long="1"></span></nav>'
    np = ""
    if prev:
        np += f'<a href="{prev["slug"]}.html"><span class="l">← {plabel}</span><span class="t">{esc(prev["title"])}</span></a>'
    if nxt:
        np += f'<a class="nx" href="{nxt["slug"]}.html"><span class="l">{nlabel} →</span><span class="t">{esc(nxt["title"])}</span></a>'
    toc_m = f'<details class="toc-m"><summary>On this page</summary><nav class="toc">{toc}</nav></details>' if toc else ""
    main = f"""<div class="wrap phead"><p class="path">{crumbs}</p>
<h1 class="ptitle">{esc(p['title'])}</h1>
<div class="pmeta"><span>{fmt(p['date'])}</span><span>{p['mins']} min read</span>{lvl}</div>{hero}</div>
<div class="wrap post"><article>
{toc_m}
<div class="content">{p['html']}</div>
<div class="endbar"><button class="btn" id="markread" type="button" data-s="{p['slug']}" aria-pressed="false">Mark as read</button><small>Ticks are saved in this browser only.</small></div>
<nav class="np" aria-label="More posts">{np}</nav>
<div class="author"><img src="{R}{A['avatar'].lstrip('/')}" alt=""><div><b>{esc(A['name'])}</b><p>{esc(A['bio'])} {esc(A['location'])}.</p>{links_html()}</div></div>
</article><aside class="side">{side}</aside></div>"""
    desc = (f"{p['title']}: a post from Hella Hacks, a beginner-friendly cyber security blog. "
            f"{clip(p['ex'], 260)} Laid out like a magazine article with terminal-style details and a reading track.")
    w(f"p/{p['slug']}.html", page(f"{p['title']} | Hella Hacks", desc, main, R))

# ---------- home ----------
sp_fm, _ = split_fm(open(SRC + "/_pages/splash-page.md", encoding="utf-8").read())
qparts = sp_fm["intro"][0]["excerpt"].split("<br>")
quote_txt = qparts[0].strip()
quote_cite = markdown.markdown(qparts[1].strip().lstrip("―").strip())[3:-4] if len(qparts) > 1 else ""
_, idx_body = split_fm(open(SRC + "/index.md", encoding="utf-8").read())
me_paras = [l.strip() for l in idx_body.splitlines() if l.strip() and not l.strip().startswith(("{", "!"))]
order = [[s, posts[s]["title"], f"p/{s}.html"] for t in TRACKS for s in t[4]]

rows = "".join(
    f'<div class="trow" data-track="{track_attr(t)}"><a href="tracks.html#{t[0]}">{t[0]}<span>/</span></a>'
    f'<span class="blocks" aria-hidden="true">{"<b></b>" * len(t[4])}</span><span class="cnt">0/{len(t[4])}</span></div>' for t in TRACKS)
cmd1, cmd2 = "ls tracks/", "./next"
first = order[0]
L1, L2 = posts[COVER[0]], posts[COVER[1]]
wth_intro = posts.get("what-the-hell-is-what-the-hack")
wth = [p for p in sorted(posts.values(), key=lambda p: p["date"]) if "What The Hack" in p["cats"] and p is not wth_intro]
wth_paras = [text_of(x) for x in re.findall(r"<p>(.*?)</p>", wth_intro["html"], re.S) if text_of(x)] if wth_intro else []
entries = "".join(
    f'<a class="entry" href="p/{p["slug"]}.html" data-slug="{p["slug"]}"><div><h3>{esc(p["title"])}</h3><span class="r">{fmt(p["date"])} &middot; {p["mins"]} min</span></div><p>{esc(p["ex"])}</p></a>'
    for p in wth)
recent = "".join(
    f'<a href="p/{p["slug"]}.html" data-slug="{p["slug"]}"><span class="d">{p["date"].isoformat()}</span><span class="t">{esc(p["title"])}</span><span class="k">{esc(track_name(p))}</span></a>'
    for p in by_date[:6])
intro_link = f'<p><a class="more" href="p/{wth_intro["slug"]}.html">Read the intro →</a></p>' if wth_intro else ""
main = f"""<main>
<section class="hero"><div class="wrap">
<div class="hl"><h1>Hella Hacks</h1>
<p class="lede">A cyber security blog from the {esc(A['location'])}, written for people who want to know how it actually works.</p>
<div class="acts"><a class="btn" id="startbtn" href="{first[2]}">Start reading</a><a class="btn ghost" href="tracks.html">See all tracks</a></div></div>
<div class="term" role="group" aria-label="Reading tracks and your progress"><div class="term-bar"><i></i><i></i><i></i><span>taylor@yay-area: ~/hella-hacks</span></div>
<div class="term-body"><div><span class="ps">taylor@yay-area<b>:~$</b></span> <span class="cmd typed" style="--w:{len(cmd1)}ch;--n:{len(cmd1)}">{cmd1}</span></div>
<div class="trows out">{rows}</div>
<div class="out2"><span class="ps">taylor@yay-area<b>:~$</b></span> <span class="cmd">{cmd2}</span></div>
<div class="out2">→ <a id="nextup" href="{first[2]}">{esc(first[1])}</a></div></div></div>
<blockquote class="quote"><p>{esc(quote_txt)}</p><cite>― {quote_cite}</cite></blockquote>
</div></section>

<section class="band"><div class="wrap">
<h2 class="sh">Cover story</h2><p class="sub">The bug that had the whole industry scrambling in December 2021, in two parts.</p>
<div class="cov"><a class="cov-img" href="p/{L1['slug']}.html"><img src="{COVER_IMG}" alt="Diagram of a Log4shell attack, from a crafted user agent string to remote code execution" width="1204" height="814"></a>
<div class="cov-txt"><h3><a href="p/{L1['slug']}.html">{esc(L1['title'])}</a></h3><p>{esc(L1['ex'])}</p>
<ol class="parts"><li data-slug="{L1['slug']}"><a href="p/{L1['slug']}.html"><span class="n">Part 1</span><span class="t">{esc(L1['title'])}</span><span class="r">{L1['mins']} min</span></a></li>
<li data-slug="{L2['slug']}"><a href="p/{L2['slug']}.html"><span class="n">Part 2</span><span class="t">{esc(L2['title'])}</span><span class="r">{L2['mins']} min</span></a></li></ol></div></div>
</div></section>

<section class="band fog"><div class="wrap col">
<div class="col-intro"><h2 class="sh">What The Hack</h2><img src="assets/images/nickyoung.jpg" alt="Confused face meme" loading="lazy">
{''.join(f'<p>{esc(x)}</p>' for x in wth_paras[:2])}{intro_link}</div>
<div class="entries">{entries}</div>
</div></section>

<section class="band"><div class="wrap duo">
<div><h2 class="sh">Recently</h2><p class="prompt"><b>$</b> ls -t posts/ | head -6</p><div class="ls">{recent}</div>
<p style="margin-top:18px"><a class="btn ghost" href="posts.html">All {N} posts</a></p></div>
<div class="me"><h2 class="sh">Hey, I'm Taylor</h2>
<div class="who"><img src="{A['avatar'].lstrip('/')}" alt="{esc(A['name'])}"><div><h3>{esc(A['name'])}</h3><p>{esc(A['bio'])} {esc(A['location'])}.</p></div></div>
{''.join(f'<p>{esc(x)}</p>' for x in me_paras)}
<img class="gif" src="assets/images/ed2.gif" alt="Animated character waving" loading="lazy">
{links_html()}</div>
</div></section>
</main>
<script>window.HH_ORDER={json.dumps(order)};</script>"""
HOME_DESC = (f"Hella Hacks is a beginner-friendly cyber security blog with {N} posts on VPNs, encryption, passwords, phishing, "
             "Wi-Fi hacking and Log4shell, sorted into five learning tracks. It looks like a magazine with terminal details: "
             "a city-skyline hero with a shell window that tracks reading progress, a cover story and a column. "
             "It has search and a light and dark theme.")
w("index.html", page("Hella Hacks", HOME_DESC, main))

# ---------- tracks ----------
secs = ""
for t in TRACKS:
    items = "".join(
        f'<li data-slug="{s}"><a href="p/{s}.html"><span class="n">{i + 1}</span><span class="tt">{esc(posts[s]["title"])}</span><span class="rt">{posts[s]["mins"]} min</span><span class="ex">{esc(posts[s]["ex"])}</span></a></li>'
        for i, s in enumerate(t[4]))
    secs += f"""<section class="track" id="{t[0]}" data-track="{track_attr(t)}"><div class="th"><p class="path">~/tracks/{t[0]}/</p>
<h2>{esc(t[1])}</h2><p>{esc(t[3])}</p><span class="lvl">{t[2]} &middot; {len(t[4])} posts &middot; {sum(posts[s]['mins'] for s in t[4])} min</span>
<div class="bar"><i></i></div><span class="cnt" data-long="1">0/{len(t[4])} read</span></div><ol class="tl">{items}</ol></section>"""
jump = "".join(f'<a href="#{t[0]}">{t[0]}/</a>' for t in TRACKS)
main = f"""<main class="wrap page"><p class="path"><a href="index.html"><b>~/</b></a>tracks/</p><h1 class="ph">Learning tracks</h1>
<p class="intro">Every post in reading order, from the basics to hands-on hacks. Start at the top or jump to what you need. Ticks are saved in this browser only.</p>
<nav class="jump" aria-label="Tracks">{jump}</nav>{secs}</main>"""
w("tracks.html", page("Learning Tracks | Hella Hacks",
                       "The Hella Hacks learning tracks: five ordered reading lists, from start here and the basics to staying safe, building a lab and hands-on hacking. Each post shows its reading time, a short summary and a tick once read. Like a course syllabus for a cyber security blog.",
                       main, "", "tracks.html"))

# ---------- archive ----------
years = {}
for p in by_date:
    years.setdefault(p["date"].year, []).append(p)
secs = "".join(
    f'<h2 class="yr">{y}</h2><div class="ls">' + "".join(
        f'<a href="p/{p["slug"]}.html" data-slug="{p["slug"]}"><span class="d">{p["date"].strftime("%m-%d")}</span><span class="t">{esc(p["title"])}</span><span class="k">{esc(track_name(p))} · {p["mins"]} min</span></a>'
        for p in ps) + "</div>" for y, ps in years.items())
main = f"""<main class="wrap page"><p class="path"><a href="index.html"><b>~/</b></a>posts/</p><h1 class="ph">Archive</h1>
<p class="prompt"><b>$</b> ls -lt posts/ &nbsp;# {N} posts, newest first</p>{secs}</main>"""
w("posts.html", page("Archive | Hella Hacks",
                      f"The Hella Hacks archive lists all {N} cyber security posts by year, newest first, with date, track and reading time. It reads like a terminal directory listing in a clean magazine layout.",
                      main, "", "posts.html"))

# ---------- about ----------
_, ab = split_fm(open(SRC + "/_pages/about.md", encoding="utf-8").read())
ab_html, _ = render(ab, "")
main = f"""<main class="wrap page"><p class="path"><a href="index.html"><b>~/</b></a>about</p><h1 class="ph">About</h1>
<div class="about"><div class="card"><img class="av" src="{A['avatar'].lstrip('/')}" alt="{esc(A['name'])}"><h2>{esc(A['name'])}</h2><p>{esc(A['bio'])} {esc(A['location'])}.</p>{links_html()}</div>
<div class="content">{ab_html}</div></div></main>"""
w("about.html", page("About | Hella Hacks",
                      "About page for the Hella Hacks cyber security blog: who writes it, why it exists and how to get in touch, with a photo and contact links.",
                      main, "", "about.html"))

# ---------- only for the live website (not used by the Claude copy) ----------
# 404 page: GitHub Pages serves /404.html for any missing address, so its links start at the site root.
main = """<main class="wrap page"><p class="path"><a href="/index.html"><b>~/</b></a>404</p><h1 class="ph">Page not found</h1>
<p class="intro">That page doesn't exist, or it moved when the site was redesigned. Try search, or start from one of these.</p>
<p class="acts" style="display:flex;flex-wrap:wrap;gap:12px"><a class="btn" href="/index.html">Home</a><a class="btn ghost" href="/tracks.html">Learning tracks</a><a class="btn ghost" href="/posts.html">Archive</a></p></main>"""
w("404.html", page("Page Not Found | Hella Hacks", "A page-not-found message for the Hella Hacks cyber security blog, with links to the home page, the learning tracks and the archive.", main, "/"))


def redirect(path, target):
    """A page at an old Jekyll address that sends visitors to the new one."""
    t = esc(target)
    w(path.strip("/") + "/index.html", f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Moved | Hella Hacks</title>
<link rel="canonical" href="{esc(SITE + target)}"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={t}">
<script>location.replace({json.dumps(target)} + location.hash)</script></head>
<body><p>This page moved to <a href="{t}">{t}</a>.</p></body></html>""")


# Old post addresses were /<categories, lowercased>/<title>/ (permalink: /:categories/:title/), where Jekyll
# made the title from the file name: letters, digits and ._~!$&'()+,;=@ kept, anything else turned into "-",
# and "-" trimmed from both ends ("What-Is-A-VPN?" -> "What-Is-A-VPN").
jekyll_title = lambda s: re.sub(r"[^0-9A-Za-zÀ-￿._~!$&'()+,;=@]+", "-", s).strip("-")
for p in posts.values():
    redirect("/".join(c.lower() for c in p["cats"]) + "/" + jekyll_title(p["orig"]), f"/p/{p['slug']}.html")
for old, new in [("categories", "/tracks.html"), ("posts", "/posts.html"), ("_pages/about", "/about.html"),
                 ("about", "/about.html"), ("_pages/splash-page", "/")]:
    redirect(old, new)
for n in range(2, math.ceil(N / (cfg.get("paginate") or 5)) + 1):  # the old home page's /page2/, /page3/ ...
    redirect(f"page{n}", "/posts.html")

# Atom feed at the old address, so anyone subscribed keeps getting posts.
entries = "".join(f"""<entry><title>{xesc(p['title'])}</title><link href="{SITE}/p/{p['slug']}.html"/><id>{SITE}/p/{p['slug']}.html</id>
<updated>{p['date'].isoformat()}T00:00:00Z</updated><summary>{xesc(p['ex'])}</summary></entry>""" for p in by_date)
w("feed.xml", f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Hella Hacks</title><link href="{SITE}/"/><link rel="self" href="{SITE}/feed.xml"/>
<id>{SITE}/</id><updated>{by_date[0]['date'].isoformat()}T00:00:00Z</updated><author><name>{xesc(A['name'])}</name></author>{entries}</feed>""")

print(f"Built {N} posts into {OUT}")
