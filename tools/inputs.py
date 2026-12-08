# What the build reads that git doesn't hold, and where each comes from (owner, 2 Dec 2026: on a new computer the build
# should stop and say what is missing, not quietly write a timeline without its tags, letters or forum threads).
# README.md, "Setting up on a new computer", says how to get each.
import os, sys, shutil

BACKUP = "unzip the latest timeline-rebuild-inputs zip into the folder holding this repo (README.md, Setting up on a new computer)"
FAMILIES = ('professions', 'breeds', 'side', 'weapons', 'specials', 'armor', 'utilities', 'implants', 'perks', 'pets',
            'bosses', 'pvp', 'tradeskills', 'research', 'mechanics')
# name: ([paths, from HARVEST], where it comes from)
NEEDS = {
    'tags': ([f'tags/{f}.tsv' for f in FAMILIES] + ['tags/lines.tsv'],
             'rebuild them from files in git: python -I tools/note_lines.py harvest, then python -I tools/tags_merge.py harvest'),
    'downloads': (['forum/done.tsv', 'forum_retry/done.tsv', 'later/articles/done.tsv', 'later/grey_articles.tsv',
                   'later/pages/done.tsv', 'events/beast', 'events/belt/pages', 'events/slayer/pages', 'events/grass', 'events/aou',
                   'events/gm2011', 'events/staff', 'events/twink', 'events/players', 'events/collector', 'events/funcomlinks', 'funcomforum/topics', 'announcements/topics', 'teal/assets/files',
                   'avatars'], BACKUP),
    'forum_harvest': (['../../ao_forum_harvest/threads.jsonl.gz'],
                      BACKUP),
    'archive': (['../../anarchaeology-forums/thread', '../../anarchaeology-forums/images'],
                'clone github.com/Anarchaeology/forums into a folder anarchaeology-forums beside this repo'),
}

def need(harvest, *names, npx=False):
    """Stop with one message listing every missing input among NEEDS[names], and where each comes from."""
    out = []
    for n in names:
        paths, source = NEEDS[n]
        gone = [p for p in paths if not os.path.exists(os.path.join(harvest, p))]
        if gone: out.append(f'  {", ".join(os.path.normpath(os.path.join(harvest, p)) for p in gone)}\n    {source}')
    if npx and not shutil.which('npx'):
        out.append('  npx (for Pagefind, the forum search)\n    install Node.js, then run npx pagefind@1.3.0 --version once')
    if out: sys.exit(f'{os.path.basename(sys.argv[0])}: stopped, these are missing:\n' + '\n'.join(out))
