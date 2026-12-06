# The cleaned notes (HARVEST/notes/clean/<version>.md, kept by hand) as rows, and which lines the site leaves out.
# Shared by plain_pages.py (the pages) and tags_merge.py (the tags), so the two can't disagree about a line (code
# review of #20). A cleaned file: "## 1  title shown: ..." starts a set; then one row per line: its id ("1/23"; a part
# of a line shown as several items "1/29.2"; lines that were one sentence "1/12+1/13"), its kind (h heading, p
# paragraph, - bullet, -- one level in, x not shown) and its text.
import re, collections

def load_clean(path):
    sets, cur = {}, None
    for l in open(path, encoding='utf-8').read().split('\n'):
        m = re.match(r'^## (\d+)\s+(no title|title shown: (.*)|title not shown: (.*))$', l)
        if m:
            cur = int(m.group(1)); sets[cur] = dict(title=m.group(3) is not None, rows=[]); continue
        m = re.match(r'^(\d+/[\d.]+(?:\+\d+/\d+)*)\s+(h|p|x|-+)\s+(.*)$', l)
        if m and cur is not None:
            ids, kind = m.group(1).split('+'), m.group(2)
            sets[cur]['rows'].append(dict(id=ids[0], also=ids[1:], kind='li' if kind[0] == '-' else kind,
                                          ind=len(kind) - 1 if kind[0] == '-' else 0, text=m.group(3)))
    return sets

def left_out(sets):
    """the ids ("1/23") of the lines the site leaves out: every row holding the line, each of its parts ("1/29.2") and
    any row it was joined into ("1/12+1/13"), is marked x. A line with one part still shown is shown."""
    kinds = collections.defaultdict(set)
    for s in sets.values():
        for r in s['rows']:
            for i in [r['id']] + r['also']:
                kinds[i.split('.')[0]].add(r['kind'])
    return {i for i, ks in kinds.items() if ks == {'x'}}
