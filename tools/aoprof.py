# Which of Anarchy Online's professions a forum thread is about, from its title, its board and its opening post.
# Used by prof_candidates.py (the looser bar for the profession threads).
import re, collections

PROF = {
    'Adventurer': r'\badventurers?\b|\badv(?:y|ies|s)?\b|wilderness',
    'Agent': r'\bagents?\b|special operations',
    'Bureaucrat': r'\bbureaucrats?\b|\bcrats?\b|administration',
    'Doctor': r'\bdoctors?\b|\bdocs?\b|medical lab',
    'Enforcer': r'\benforcers?\b|\benfs?\b|\benfos?\b|notum mines',
    'Engineer': r'\bengineers?\b|\bengi(?:e|y)?s?\b|\bengys?\b',
    'Fixer': r'\bfixers?\b',
    'Keeper': r'\bkeepers?\b|stronghold',
    'Martial Artist': r'\bmartial artists?\b|\bmas\b|\bma\'s\b|\bdojo\b|(?<![a-z\'])MA(?![a-z])',
    'Meta-Physicist': r'\bmeta.?physicists?\b|\bmps\b|\bsanctum\b|(?<![a-z])MP(?![a-z])',
    'Nano-Technician': r'\bnano.?technicians?\b|\bnts\b|(?<![a-z])NT(?![a-z])',
    'Shade': r'\bshades?\b',
    'Soldier': r'\bsoldiers?\b|\bsolj(?:a|ah|er)s?\b|boot camp',
    'Trader': r'\btraders?\b',
}
# (MA, MP, NT only in capitals: "ma" and "mp" are common in other words and units)
PROF_RE = {k: re.compile(p, re.I if k not in ('Martial Artist', 'Meta-Physicist', 'Nano-Technician') else 0) for k, p in PROF.items()}

def professions(title, board, post):
    """Professions a thread is about, most likely first: a mention in the title or board counts 3, each mention in
    the opening post 1 (at most 3); 3 or more makes it about that profession."""
    score = collections.Counter()
    for k, r in PROF_RE.items():
        if r.search(title or ''): score[k] += 3
        if r.search(board or ''): score[k] += 3
        score[k] += min(3, len(r.findall(post or '')))
    return [k for k, s in score.most_common() if s >= 3]
