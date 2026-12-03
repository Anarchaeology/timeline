# The whole site, in the order its steps depend on one another, stopping at the first that fails (code review, 2 Dec 2026:
# run out of order, threads and their links to the timeline went missing without a word).
#   python -I build_all.py HARVEST SITE            the site: threads, articles, timeline, forum, search index
#   python -I build_all.py HARVEST SITE --notes    the notes, their line ids and tags first (after a change to them)
import sys, os, subprocess, shutil
harvest, site = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from inputs import need
need(harvest, 'downloads', 'forum_harvest', 'archive', *(() if '--notes' in sys.argv else ('tags',)), npx=True)
def run(*cmd):
    print('>', *cmd, flush=True)
    if subprocess.run(cmd).returncode: sys.exit(f'build_all.py: stopped, {cmd[2] if cmd[0] == sys.executable else cmd[0]} failed')
def tool(name, *args): run(sys.executable, '-I', os.path.join(here, name), *args)
if '--notes' in sys.argv:
    tool('extract_notes.py', harvest, os.path.join(harvest, '..', '..', 'ao_forum_harvest', 'threads.jsonl.gz'), os.path.join(harvest, 'notes'))
    tool('note_lines.py', harvest)
    tool('tags_merge.py', harvest)
    tool('build_site.py', harvest, site)            # the version pages thread_links.py places threads on
tool('thread_links.py', harvest, site)
tool('dev_letters.py', harvest, site)
tool('build_site.py', harvest, site)
tool('forum_lists.py', site)                        # after build_site.py: it reads the version pages
shutil.rmtree(os.path.join(site, 'forum', 'pagefind'), ignore_errors=True)
run(shutil.which('npx') or 'npx', '--no-install', 'pagefind@1.3.0', '--site', site, '--glob', 't/*.html', '--output-subdir', 'forum/pagefind')
print('built', site)
