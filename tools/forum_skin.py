# The Timeline forum's look: Funcom's official Anarchy Online forum as it looked in 2005-06 (vBulletin 3, "Anarchy Theme":
# a starfield, the logo and the "Official Bulletin Board" header, dark teal tables, yellow links), rebuilt from the
# forum's own saved stylesheet and graphics (HARVEST/teal; owner, 2 Dec 2026). Without the forum's members, post counts
# and profiles: thread lists, threads and search.
#   used by thread_links.py (thread pages), dev_letters.py (Funcom's articles) and forum_lists.py (lists, search)
import os, re, shutil, html, urllib.parse
esc = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))

# the forum's graphics, earliest saved copy of each (none from after the forum was defaced in 2012)
ASSETS = {
    'stars.gif': 'images_anarchytheme3_stars.gif', 'top_tile.gif': 'images_anarchytheme3_top_background_tile.gif',
    'top.gif': 'images_anarchytheme3_top_background.gif', 'logo.gif': 'images_anarchytheme3_ao_logo.gif',
    'navbits_start.gif': 'images_anarchytheme3_misc_navbits_start.gif',
    'navbits_finallink.gif': 'images_anarchytheme3_misc_navbits_finallink.gif',
    'post_old.gif': 'images_anarchytheme3_statusicon_post_old.gif', 'forum_old.gif': 'images_anarchytheme3_statusicon_forum_old.gif',
    'forum_new.gif': 'images_anarchytheme3_statusicon_forum_new.gif', 'lastpost.gif': 'images_anarchytheme3_buttons_lastpost.gif',
    'multipage.gif': 'images_anarchytheme3_misc_multipage.gif', 'bullet.gif': 'images_vb_bullet.gif',
}
def install(harvest, site):
    """The graphics into SITE/forum/img, the 2001-03 forum's smilies beside them, the avatars into SITE/forum/avatars."""
    src = os.path.join(harvest, 'teal', 'assets', 'files')
    first = {}
    for f in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        m = re.match(r'forums\.anarchy-online\.com_(.+?)__(\d{14})\.\w+$', f)
        if m and m.group(2) < '2012' and m.group(1) not in first: first[m.group(1)] = os.path.join(src, f)
    img = os.path.join(site, 'forum', 'img'); os.makedirs(os.path.join(img, 'smilies'), exist_ok=True)
    for name, key in ASSETS.items():
        if key in first: shutil.copyfile(first[key], os.path.join(img, name))
    for key, path in first.items():            # the 2005 forum's smilies
        m = re.fullmatch(r'images_smilies_(\w+\.gif)', key)
        if m: shutil.copyfile(path, os.path.join(img, 'smilies', m.group(1)))
    arch = os.path.join(harvest, '..', '..', 'anarchaeology-forums', 'images')
    for sub in ('smilies', 'icons'):            # the 2001-03 forum's, for the threads copied from the forum archive
        d = os.path.join(arch, sub)
        if os.path.isdir(d): shutil.copytree(d, os.path.join(img, 'archive', sub), dirs_exist_ok=True)
    av = os.path.join(site, 'forum', 'avatars'); os.makedirs(av, exist_ok=True)
    n = 0
    for d in (os.path.join(arch, 'avatars'), os.path.join(harvest, 'avatars')):       # the same forum's avatars, by file name
        for f in os.listdir(d) if os.path.isdir(d) else []:
            if re.fullmatch(r'[\w.-]+\.(gif|jpe?g|png)', f, re.I):
                shutil.copyfile(os.path.join(d, f), os.path.join(av, f.lower())); n += 1
    for f in ('forum.css', 'mark.js', 'search.js'): shutil.copyfile(os.path.join(HERE, f), os.path.join(site, 'forum', f))
    return n
def has_avatar(site, f):
    return bool(f) and os.path.exists(os.path.join(site, 'forum', 'avatars', f.lower()))

TAGLINE = 'The history of Anarchy Online told through its patch notes and major events.'
# The card's stripe (theme-color), on every page of the section, the timeline's (build_site.py reads it from here) and the
# forum's: the bright edge of the lower flame in the site's icon (owner, 8 Dec 2026: the site's --amber, tried first,
# looked too light beside the icon's rusted orange). A phone's browser may tint its address bar with it too, which the
# owner was fine with
CARD_COLOR = '#c46a2c'
def preview(title, site='Anarchaeology / Timeline forum', desc=TAGLINE):
    """What a shared link shows (owner, 2 Dec 2026), as the timeline's own pages (build_site.py): the small line names
    where in the site it is, the title the page, the description what it is (owner, 3 Dec 2026: a thread's facts)."""
    return (f'<meta name="description" content="{esc(desc)}"><meta property="og:type" content="website">'
            f'<meta property="og:site_name" content="{esc(site)}"><meta property="og:title" content="{esc(title)}">'
            f'<meta property="og:description" content="{esc(desc)}"><meta property="og:image" content="https://anarchaeology.github.io/logo.png">'
            f'<meta name="twitter:card" content="summary"><meta name="theme-color" content="{CARD_COLOR}">')
# a post can run no script and load nothing from elsewhere, whatever it held (code review): every page tells the
# browser what it may load. Scripts: none, a thread's page this site's own (mark.js, which marks what a search found;
# owner, 2 Dec 2026), the search page Pagefind's. Pictures, styles and the rest from this site only (the main site's
# for a hand-added picture; data: for Pagefind's search icon, never a post's: post_html.py drops data: addresses);
# frames only YouTube's privacy-enhanced player (post_html.py writes every video so).
POLICY = ('<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'none\'; '
          'img-src \'self\' data: https://anarchaeology.github.io; style-src \'self\' \'unsafe-inline\'; object-src \'none\'; '
          'base-uri \'none\'; frame-src https://www.youtube-nocookie.com; form-action \'self\'">')
def page(title, up, crumbs, body, head_extra='', search=True, thread=False, desc=TAGLINE):
    """A whole page. up: the path from the page to SITE ('../' for SITE/t and SITE/forum). crumbs: [(label, href)], the
    last one the page itself (no link)."""
    nav = ' &gt; '.join(f'<a href="{esc(h)}">{esc(l)}</a>' if h else f'<strong>{esc(l)}</strong>' for l, h in crumbs[:-1])
    last = crumbs[-1][0]
    find = (f'<form class="find" action="{up}forum/search.html" role="search"><input type="search" name="q" '
            f'placeholder="Search the forum" aria-label="Search the forum"><button type="submit">Go</button></form>') if search else ''
    policy = POLICY.replace("script-src 'none'", "script-src 'self'") if thread else POLICY
    # the search page: Pagefind's scripts and its WebAssembly, from this site (code review, 2 Dec 2026: it had no policy)
    if not search: policy = POLICY.replace("script-src 'none'", "script-src 'self' 'wasm-unsafe-eval'")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title) + " - " if title != "Timeline forum" else ""}Timeline forum - Anarchaeology</title>'
            f'{policy}{preview(title, "Anarchaeology / Timeline" if len(crumbs) == 1 else "Anarchaeology / Timeline forum", desc)}<link rel="icon" type="image/gif" href="{up}forum/img/bullet.gif"><link rel="stylesheet" href="{up}forum/forum.css">{head_extra}'
            + (f'<script src="{up}forum/mark.js" defer></script>' if thread else '') + f'</head>'
            f'<body class="tf"><a id="top"></a>'
            f'<header class="tf-top"><a class="tf-logo" href="{up}forum/index.html"><img src="{up}forum/img/logo.gif" alt="Timeline forum" width="220" height="70"></a>'
            f'<span class="tf-board" aria-hidden="true"></span></header>'
            f'<div class="tf-frame"><nav class="tborder tf-nav"><div class="tf-crumbs">'
            f'<img src="{up}forum/img/navbits_start.gif" alt="" width="15" height="15"> <span class="navbar">'
            f'<a href="https://anarchaeology.github.io/">Anarchaeology</a> &gt; <a href="{up}index.html">Timeline</a>'
            # the forum's own front page: one line, ending in its name in bold, as vBulletin 3's front page did (owner,
            # 3 Dec 2026); every other page: the way there on the first line, the page itself on the second
            + ((' &gt; ' + nav if nav else '') + f'</span><br><img src="{up}forum/img/navbits_finallink.gif" alt="" width="30" height="15"> '
               f'<strong class="tf-here">{esc(last)}</strong>' if len(crumbs) > 1 else f' &gt; <strong class="tf-here">{esc(last)}</strong></span>')
            + f'</div>{find}</nav>'
            f'<main class="tf-main">{body}</main>'
            f'<footer class="tfoot tf-foot"><a href="{up}forum/index.html">Timeline forum</a> - <a href="{up}index.html">Timeline</a> - '
            f'<a href="https://anarchaeology.github.io/">Anarchaeology</a> - <a href="#top">Top</a></footer></div>'
            f'<p class="tf-credit">Threads from Funcom\'s Anarchy Online forums, rebuilt from copies saved by the Internet Archive\'s Wayback Machine.<br>'
            f'Not affiliated with Funcom. Anarchy Online is a trademark of Funcom. The posts are their writers\' own. If you wrote something here '
            f'and want it taken down, please <a href="https://github.com/Anarchaeology/timeline/issues">open an issue</a>.</p></body></html>')

def thread_head(title):
    """The thread's title row, as the forum's "tcat" bar."""
    return f'<div class="tborder tf-thread-head"><h1 class="tcat">{esc(title)}</h1></div>'

def post(n, who, role, when, body, pid='', avatar='', up='../', title=''):
    """One post as the 2005 forum showed it: the poster's column (name, title, avatar) and the message, the date bar
    under them with the post's number. No join date, post count or profile (owner, 2 Dec 2026)."""
    av = f'<img class="tf-avatar" src="{up}forum/avatars/{esc(avatar.lower())}" alt="{esc(who)}\'s avatar" loading="lazy">' if avatar else ''
    anchor = f' id="p{esc(pid)}"' if pid else ''
    num = f'<a href="#p{esc(pid)}">#{n}</a>' if pid else f'#{n}'
    t = f'<div class="smallfont tf-ptitle"><strong>{esc(title)}</strong></div><hr>' if title else ''
    # the name is gold and underlined, as on the forum (its link to a profile beat the theme's white); here it searches
    # the forum for the name (in quotation marks: Pagefind then looks for it as written), close to the forum's "Find more posts by" (owner, 2 Dec 2026)
    name = (f'<a class="bigusername" href="{up}forum/search.html?q={urllib.parse.quote(chr(34) + who + chr(34))}" title="Search the forum for {esc(who)}">{esc(who)}</a>'
            if who and who != '?' else f'<span class="bigusername">{esc(who)}</span>')
    # the name is a heading with an id of its own, so a search lists a thread's matching posts and opens at them
    # (Pagefind cuts a page only at headings; search.html turns the h into the post's own p). It weighs as plain text.
    if pid: name = f'<h3 class="tf-name" id="h{esc(pid)}" data-pagefind-weight="1">{name}</h3>'
    return (f'<article class="tborder post"{anchor}><div class="alt2 tf-who">{name}'
            + (f'<div class="smallfont" data-pagefind-ignore>{esc(role)}</div>' if role else '') + av + '</div>'
            f'<div class="alt1 tf-msg">{t}<div class="message">{body}</div></div>'
            f'<div class="thead tf-when" data-pagefind-ignore><span><img src="{up}forum/img/post_old.gif" alt="" width="15" height="15"> {esc(when)}</span>'
            f'<span class="tf-num">{num}</span></div></article>')

def pager(key, n, cur, up=''):
    if n <= 1: return ''
    links = ' '.join(f'<strong>{i}</strong>' if i == cur else f'<a href="{up}{key}{"" if i == 1 else f"-{i}"}.html">{i}</a>' for i in range(1, n + 1))
    return f'<nav class="tborder tf-pages smallfont"><span class="alt1">Page {cur} of {n}</span> <span class="alt2">{links}</span></nav>'
