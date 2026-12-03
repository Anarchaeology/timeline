# What a hosted forum post or Funcom article may hold (thread_links.clean uses it). The HTML is players', from old forums,
# and goes out on this site, so nothing of it is passed on as it came: it is read the way a browser's tokenizer reads
# HTML, and every tag allowed is written again from its parsed attributes, escaped (code review, 2 Dec 2026: passing tags
# through byte for byte let script in wherever the reading here and a browser's differed).
#   - allowed tags and attributes only; anything else loses the tag and keeps its text; script, style and the like go
#     whole; comments go; every other "<" is text
#   - links: web, mail, ftp, in-page and relative addresses; pictures: only this site's own (the forum's smilies); one on
#     another site is a link to it (owner, 2 Dec 2026: 186 loaded from about 40 sites, most old); players: YouTube only;
#     styles: a list of text properties with plain values
#   - a post can't reach out of its box: a closing tag is written only for an element a browser still has open, and
#     what is left open is closed at the end (one post's unclosed black text ran into the next five)
#   - personal e-mail addresses are masked (owner, 2 Dec 2026); Funcom's own stay
import re, html, codecs
# Saved forum pages are ISO-8859-1 / Windows-1252 (the forum's own charset), not UTF-8: read as UTF-8 their curly quotes and
# dashes came out as U+FFFD. UTF-8 if the bytes are, else Windows-1252, with the five bytes it leaves undefined taken as
# Latin-1.
codecs.register_error('latin1_fallback', lambda e: (e.object[e.start:e.end].decode('latin-1'), e.end))
def read_page(path):
    b = open(path, 'rb').read()
    try: s = b.decode('utf-8')
    except UnicodeDecodeError: s = b.decode('cp1252', errors='latin1_fallback')
    return repair(s)
PAIR = re.compile(r'&#(5[56]\d{3});&#(5[67]\d{3});')
def _pair(m):
    hi, lo = int(m.group(1)), int(m.group(2))
    return chr(0x10000 + (hi - 0xD800 << 10) + lo - 0xDC00) if hi < 0xDC00 <= lo < 0xE000 else m.group(0)
def _win(m): return bytes([ord(m.group(0)) | 0x80]).decode('cp1252', errors='latin1_fallback')
def repair(s):
    """Text Funcom's pages hold malformed (forum review B7, 2 Dec 2026): an emoji as two half-characters; the same emoji as
    two U+FFFD where the post was quoted (the page's one emoji, if it has just one); Windows punctuation with its top bit
    lost (0x12 for 0x92, the 2001 news pages) or as U+0080-009F; stray control characters."""
    s = PAIR.sub(_pair, s)
    if '&#65533;&#65533;' in s:
        e = set(re.findall('[\U00010000-\U0010ffff]', s))
        if len(e) == 1: s = s.replace('&#65533;&#65533;', e.pop())
    s = re.sub('[\x05\x11-\x14\x16\x17\x80-\x9f]', _win, s)
    return re.sub('[\x00-\x08\x0b\x0e-\x1f]', '', s)
WS = ' \t\n\f\r'
VOID = {'br', 'hr', 'img', 'col'}
ALLOW_TAGS = set('a abbr acronym address aside b big blockquote br caption center cite code col colgroup dd del dfn div dl dt em '
                 'font h1 h2 h3 h4 h5 h6 hr i iframe img ins kbd li ol p pre q s samp small span strike strong sub sup '
                 'table tbody td tfoot th thead tr tt u ul var'.split())
ALLOW_ATTRS = set('align alt border cellpadding cellspacing class color cols colspan face frameborder height lang '
                  'rel rows rowspan size start summary target title type valign value width'.split())
# gone with everything in them; a browser reads what's inside them as plain text, as another language, or not at all
WHOLE = set('script style noscript template object embed applet xmp noembed noframes textarea title plaintext select svg math'.split())
# the site's own class names, which a post may not borrow
OWN_CLASS = {'post', 'thead', 'tborder', 'tcat', 'tfoot', 'alt1', 'alt2', 'bigusername', 'added', 'by', 'find', 'navbar'}
STYLE_PROPS = re.compile(r'(?:color|background-color|text-align|text-indent|text-decoration|line-height|vertical-align|white-space'
                         r'|font-(?:family|size|style|weight|variant)|(?:margin|padding)(?:-(?:top|right|bottom|left))?|border)$')
FORMAT = set('a b big code em font i s small strike strong tt u'.split())       # the parser's "formatting elements"
SPECIAL = set('address aside blockquote center col colgroup dd div dl dt h1 h2 h3 h4 h5 h6 li ol p pre table tbody td tfoot th '
              'thead tr ul caption'.split())
HEADS = {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}
INTABLE = {'caption', 'colgroup', 'col', 'tbody', 'thead', 'tfoot', 'tr', 'td', 'th'}
SCOPE = {'table', 'td', 'th', 'caption'}

EMAIL = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+')
MASKED = '[e-mail address removed]'
# not a person's address: a file name (a virus page, "w32.sircam.worm@mm.html"), a role-play address in the game's
# world ("...@eco.omni-tech.com.rk") or a placeholder ("null@null.null"); as the forum archive's BuildForum.cs
NOT_ADDRESS = re.compile(r'\.(?:s?html?|php\d?|aspx?|jsp|cgi|jpe?g|gif|png|bmp|txt|exe|zip|rk|atlantean|null|xxx)$', re.I)
def own_mail(a):
    """Funcom's addresses (and a shop's desk for Funcom), not a person's."""
    who, _, dom = a.lower().rstrip('.').partition('@')
    return re.search(r'(?:^|\.)(?:funcom\.\w+|anarchy-?online\.com|ageofconan\.com)$', dom) is not None or who in ('support', 'funcom')
def mask(t):
    """Personal e-mail addresses in a piece of text (raw HTML text: entities are left as they are)."""
    if '@' not in t and '&#' not in t and '&commat' not in t: return t
    if '@' not in t:                                     # "@" written as an entity
        u = re.sub(r'&(?:#64|#[xX]40|commat);', '@', t)
        return mask(u) if EMAIL.search(u) else t
    return EMAIL.sub(lambda m: m.group(0) if own_mail(m.group(0)) or NOT_ADDRESS.search(m.group(0)) else MASKED, t)

# as in an attribute: an entity without its ";" stays ("?id=1&copy=2")
def unesc(v): return re.sub(r'&(?:#\d+;?|#[xX][0-9a-fA-F]+;?|\w+;)', lambda m: html.unescape(m.group(0)), v)
def _attrs(h, i):
    """A tag's attributes from position i, as HTML's tokenizer reads them: ([(name, value)], position after ">"), or None."""
    out, seen, n = [], set(), len(h)
    while True:
        while i < n and (h[i] in WS or h[i] == '/'): i += 1
        if i >= n: return None
        if h[i] == '>': return out, i + 1
        j = i + 1                                         # (a name may start with "=")
        while j < n and h[j] not in WS and h[j] not in '/>=': j += 1
        name, i = h[i:j].lower(), j
        while i < n and h[i] in WS: i += 1
        val = ''
        if i < n and h[i] == '=':
            i += 1
            while i < n and h[i] in WS: i += 1
            if i >= n: return None
            if h[i] in '"\'':
                e = h.find(h[i], i + 1)
                if e < 0: return None
                val, i = h[i + 1:e], e + 1
            else:
                j = i
                while j < n and h[j] not in WS and h[j] != '>': j += 1
                val, i = h[i:j], j
        if name not in seen: seen.add(name); out.append((name, unesc(val)))

def _tokens(h):
    """('text', s) | ('start', name, attrs) | ('end', name)"""
    i, n, start = 0, len(h), 0
    while True:
        k = h.find('<', i)
        if k < 0: break
        c = h[k + 1:k + 2]
        tok = after = None
        if c.isascii() and c.isalpha() or (c == '/' and h[k + 2:k + 3].isascii() and h[k + 2:k + 3].isalpha()):
            end = c == '/'
            j = b = k + (2 if end else 1)
            while j < n and h[j] not in WS and h[j] not in '/>': j += 1
            a = _attrs(h, j)
            if a:
                name = h[b:j].lower()
                tok, after = (('end', name) if end else ('start', name, a[0])), a[1]
                if not end and (name in WHOLE or name == 'iframe'):       # with what's inside
                    m = re.compile(r'</' + re.escape(name) + r'[ \t\n\f\r/>]', re.I).search(h, after)
                    if m and name != 'embed': after = h.find('>', m.start()) + 1 or n
        elif h.startswith('<!--', k):
            m = re.compile(r'-->|--!>').search(h, k + 4)
            if h.startswith('>', k + 4): after = k + 5
            elif h.startswith('->', k + 4): after = k + 6
            elif m: after = m.end()
        elif c in ('!', '?', '/') and c:
            e = h.find('>', k)
            after = e + 1 if e >= 0 else None
        if after is None: i = k + 1; continue              # no tag: the "<" is text
        if k > start: yield ('text', h[start:k])
        if tok: yield tok
        i = start = after
    if start < n: yield ('text', h[start:])

def _url(u): return re.sub(r'[\x00-\x20\x7f]+', '', u)
def _link_ok(u):
    u = _url(u).lower()
    return re.match(r'(?:https?:|mailto:|ftp:)', u) is not None or not re.match(r'[^/?#]*:', u)
def _pic_ok(u):
    u = _url(u).lower()
    return re.match(r'(?:https?:)?//', u) is not None or (u.startswith('../forum/img/') and '..' not in u[3:])
def _style(v):
    out = []
    for d in v.split(';'):
        p, _, x = d.partition(':')
        p, x = p.strip().lower(), x.strip()
        if not STYLE_PROPS.fullmatch(p) or not re.fullmatch(r"[\w\s#.,%'+-]{1,80}", x): continue
        if '-' in re.sub(r'[a-z]-[a-z]', '', x.lower()) and p != 'text-indent': continue        # no negative margins
        out.append(f'{p}: {x}')
    return '; '.join(out)

def sanitize(h, smiley=lambda name: None, item_link=lambda url: None):
    """smiley(file name) gives the address of the forum's own copy of a smiley, or None; item_link(address) an address to
    use instead, or None."""
    h = repair(h).replace('\r\n', '\n')
    out, stack = [], []                                    # stack: the elements written and not closed
    def find(name, stop=()):
        for k in range(len(stack) - 1, -1, -1):
            if stack[k] == name: return k
            if stack[k] in stop: return -1
        return -1
    def close_to(k):
        """A browser closes everything above an element with it; formatting (bold, colours) carries on after it."""
        kept = [x for x in stack[k + 1:] if x in FORMAT]
        del stack[k:]
        stack.extend(kept)
    def in_table(): return next((x for x in reversed(stack) if x in SCOPE or x in ('tr', 'tbody', 'thead', 'tfoot', 'colgroup')), None)
    for t in _tokens(h):
        if t[0] == 'text':
            out.append(mask(t[1]).replace('<', '&lt;'))
            continue
        name = t[1]
        if name not in ALLOW_TAGS: continue
        if t[0] == 'end':
            if name in VOID: continue
            if name in FORMAT:
                k = find(name, SCOPE)
                if k >= 0: del stack[k]; out.append(f'</{name}>')
            elif name in HEADS:
                k = next((k for k in range(len(stack) - 1, -1, -1) if stack[k] in HEADS or stack[k] in SCOPE), -1)
                if k >= 0 and stack[k] in HEADS: out.append(f'</{stack[k]}>'); close_to(k)
            elif name in INTABLE:
                k = find(name, {'table'} if name not in ('td', 'th') else {'table', 'td', 'th'} - {name})
                if k >= 0: close_to(k); out.append(f'</{name}>')
            elif name in SPECIAL:
                # </li> looks no further than the nearest list, as a browser does (code review, 2 Dec 2026: it closed
                # across a <ul> and left the post's own elements open)
                k = find(name, (SCOPE | {'ul', 'ol'}) if name == 'li' else SCOPE - {name})
                if k >= 0: close_to(k); out.append(f'</{name}>')
            else:                                          # span, sub...: up to the nearest block
                k = find(name, SPECIAL)
                if k >= 0: close_to(k); out.append(f'</{name}>')
            continue
        if name in INTABLE and in_table() is None: continue
        a, cls = [], None
        src = ''
        for an, v in t[2]:
            v = v.replace('\x00', '')
            if an in ('href', 'src'):
                if an == 'src' and name in ('img', 'iframe'):
                    if name == 'iframe':
                        # YouTube's privacy-enhanced address: no cookies until the video is played (owner, 2 Dec 2026)
                        m = re.match(r'(?:https?:)?//(?:www\.)?youtube(?:-nocookie)?\.com/(embed/[\w-]+(?:[?][\w=&;.-]*)?)$', _url(v), re.I)
                        if m: src = 'https://www.youtube-nocookie.com/' + m.group(1)
                        continue
                    m = re.search(r'/images/smilies/([\w-]+\.gif)$', v)
                    if m: v = smiley(m.group(1)) or ''
                    if v and _pic_ok(v): src = v
                    continue
                if an == 'href' and name == 'a' and _link_ok(re.sub(r'^\s*email:', 'mailto:', v, flags=re.I)):
                    v = re.sub(r'^\s*email:', 'mailto:', v, flags=re.I)
                    if re.match(r'\s*mailto:', v, re.I) and mask(v) != v: continue          # a person's: the text is masked too
                    a.append(('href', item_link(v) or mask_query(v)))
                continue
            if an == 'name' and name == 'a' and re.fullmatch(r'[\w.:-]+', v): a.append((an, v)); continue
            if an == 'style':
                st = '' if name == 'pre' else _style(v)        # code boxes came with a fixed height and a scrollbar
                if st: a.append((an, st))
                continue
            if an == 'class':
                cls = [c for c in v.split() if c not in OWN_CLASS and not c.startswith(('tf-', 'pagefind'))]
                if cls: a.append((an, ' '.join(cls)))
                continue
            if an in ALLOW_ATTRS: a.append((an, mask(v)))
        if name in ('img', 'iframe'):
            if not src: continue
            a.insert(0, ('src', src))
        if name == 'img' and not src.startswith('../'):
            out.append(outside(src, dict(a), find('a') >= 0))
            continue
        text = ''.join(f' {an}="{html.escape(v)}"' for an, v in a)
        if name == 'iframe': out.append(f'<iframe loading="lazy"{text}></iframe>'); continue
        if name == 'img': out.append(f'<img loading="lazy"{text}>'); continue
        if name == 'hr':                                   # a rule ends an open paragraph too
            k = find('p', SCOPE)
            if k >= 0: close_to(k)
        if name in VOID: out.append(f'<{name}{text}>'); continue
        # what a browser closes by itself when this starts
        if name == 'li':
            for k in range(len(stack) - 1, -1, -1):
                if stack[k] == 'li': close_to(k); break
                if stack[k] in SPECIAL and stack[k] not in ('address', 'div', 'p'): break
        elif name in ('dd', 'dt'):
            for k in range(len(stack) - 1, -1, -1):
                if stack[k] in ('dd', 'dt'): close_to(k); break
                if stack[k] in SPECIAL and stack[k] not in ('address', 'div', 'p'): break
        elif name in INTABLE:
            stop = {'td': ('tr', 'table'), 'th': ('tr', 'table'), 'tr': ('tbody', 'thead', 'tfoot', 'table')}.get(name, ('table',))
            k = max(i for i, x in enumerate(stack) if x in stop)
            stack[k + 1:] = [x for x in stack[k + 1:] if x in FORMAT]      # formatting carries on, as in close_to
        elif name == 'table' and in_table() not in (None, 'td', 'th', 'caption'):
            close_to(max(i for i, x in enumerate(stack) if x == 'table'))
        if name in SPECIAL and name not in INTABLE:        # a block ends an open paragraph
            k = find('p', SCOPE)
            if k >= 0: close_to(k)
        if name == 'a':                                    # a link ends an open link
            k = find('a', SCOPE)
            if k >= 0: del stack[k]
        out.append(f'<{name}{text}>')
        stack.append(name)
    while stack: out.append(f'</{stack.pop()}>')
    return ''.join(out)
def outside(src, a, linked):
    """A picture on another site: a link to it, or inside a link just its words. Emoji give their name; Discourse's small
    portraits beside quotes and the forum's own icons go."""
    cls, alt = a.get('class', '').split(), a.get('alt', '').strip()
    text = html.escape(alt)
    if 'avatar' in cls: return ''
    if 'emoji' in cls: return text
    if 'inlineimg' in cls or '/images/attach/' in src: return text if linked else ''
    words = f'[picture: {text}]' if alt and not re.match(r'https?:|\S+\.\w{3,4}$', alt, re.I) else '[picture]'
    return words if linked else f'<a href="{html.escape(mask_query(src))}" rel="nofollow">{words}</a>'
def mask_query(u):
    """A link's address with a person's e-mail address in it (a search, a form): masked too."""
    return EMAIL.sub(lambda m: m.group(0) if own_mail(m.group(0)) or NOT_ADDRESS.search(m.group(0)) else 'removed', u) if '@' in u and not re.match(r'\s*mailto:', u, re.I) else u
