#!/usr/bin/env python3
"""Cut the Atlas down to a free sample: A.1, A.2, A.3 only.

Works on the data, not the UI -- the themes and subtopics that are left out
are removed from the file, so the sample does not carry the rest of the course
around inside it.
"""
import io, re, sys

KEEP_SUBTOPICS = {'A.1', 'A.2', 'A.3'}
KEEP_THEMES    = {'A'}

# name -> how to decide whether an element stays
PLAN = {
    'ya': 'theme_id',      # the five themes
    'r2': 'subtopic',      # Theme A subtopic content
    'n2': 'empty', 'i2': 'empty', 's2': 'empty', 'o2': 'empty',   # themes B-E content
    'fr': 'subtopic',      # interactive labs (one per subtopic)
    'm2': 'topic', 'p2': 'topic',                                  # Theme A questions
    'f2': 'empty', 'g2': 'empty', '$2': 'empty', 'v2': 'empty',
    'y2': 'empty', 'x2': 'empty', 'b2': 'empty', 'w2': 'empty',    # themes B-E questions
    'k2': 'topic',         # Paper 1B data-skills sets
}


def match_bracket(s, i):
    depth, j, n = 0, i, len(s)
    while j < n:
        c = s[j]
        if c in '"\'`':
            q = c; j += 1
            while j < n:
                if s[j] == '\\': j += 2; continue
                if s[j] == q: break
                j += 1
        elif c in '[{(': depth += 1
        elif c in ']})':
            depth -= 1
            if depth == 0: return j
        j += 1
    raise ValueError('unbalanced at %d' % i)


def elements(s, i, j):
    """Top-level elements of the array literal s[i..j]."""
    out, k = [], i + 1
    while k < j:
        while k < j and s[k] in ', \n\t': k += 1
        if k >= j: break
        if s[k] != '{':
            raise ValueError('unexpected element start %r' % s[k:k+40])
        e = match_bracket(s, k)
        out.append((k, e))
        k = e + 1
    return out


def keeps(el, mode):
    head = el[:260]
    if mode == 'theme_id':
        m = re.search(r'\{id:"([A-E])"', head)
        return bool(m) and m.group(1) in KEEP_THEMES
    if mode == 'subtopic':
        m = re.search(r'\{id:"([A-E]\.\d+)"', head)
        return bool(m) and m.group(1) in KEEP_SUBTOPICS
    if mode == 'topic':
        m = re.search(r'topicId:"([A-E]\.\d+)"', head)
        return bool(m) and m.group(1) in KEEP_SUBTOPICS
    return False


def run(src, dest):
    s = io.open(src, encoding='utf-8').read()
    before = len(s)
    report = []

    # Work right-to-left so earlier offsets stay valid.
    spans = []
    for name, mode in PLAN.items():
        pat = re.escape(name) + r'\s*=\s*\[\{'
        hits = [m for m in re.finditer(pat, s)]
        if len(hits) != 1:
            raise SystemExit(f'{name}: expected 1 array literal, found {len(hits)}')
        i = s.index('[', hits[0].end() - 2)
        j = match_bracket(s, i)
        spans.append((i, j, name, mode))

    for i, j, name, mode in sorted(spans, reverse=True):
        if mode == 'empty':
            kept, total = 0, len(elements(s, i, j))
            new = '[]'
        else:
            els = elements(s, i, j)
            total = len(els)
            keep = [s[a:b+1] for a, b in els if keeps(s[a:b+1], mode)]
            kept = len(keep)
            new = '[' + ','.join(keep) + ']'
        report.append((name, kept, total, (j - i + 1) - len(new)))
        s = s[:i] + new + s[j+1:]

    io.open(dest, 'w', encoding='utf-8').write(s)
    return before, len(s), report



# --- flashcards: built by a factory call, ke(id, topicId, ...) -------------

def filter_flashcards(s):
    m = re.search(r'\bpl=\[', s)
    if not m:
        raise SystemExit('flashcard array (pl) not found')
    i = s.index('[', m.start())
    j = match_bracket(s, i)
    body = s[i+1:j]

    els, depth, start, k = [], 0, 0, 0
    while k < len(body):
        c = body[k]
        if c in '"\'`':
            q = c; k += 1
            while k < len(body):
                if body[k] == '\\': k += 2; continue
                if body[k] == q: break
                k += 1
        elif c in '[{(': depth += 1
        elif c in ']})': depth -= 1
        elif c == ',' and depth == 0:
            els.append(body[start:k]); start = k + 1
        k += 1
    els.append(body[start:])

    keep = [e.strip() for e in els
            if (lambda mm: mm and mm.group(1) in KEEP_SUBTOPICS)(
                re.match(r'\s*ke\("[^"]*","([^"]+)"', e))]
    return s[:i] + '[' + ','.join(keep) + ']' + s[j+1:], len(keep), len(els)


# --- notes & stories: object literals keyed by subtopic, not arrays -------
#
# PLAN above only ever matched array literals (`name = [{`). The per-subtopic
# notes and stories live in OBJECT literals (`name = {"B.1":{story:{...`), so
# it walked straight past them and Themes B-E shipped inside the public
# sample. Match them by shape, never by minified name -- those names are
# regenerated on every build, which is what made this silent.

def entries(s, i, j):
    """Top-level "key":value pairs of the object literal s[i..j]."""
    out, k = [], i + 1
    while k < j:
        while k < j and s[k] in ', \n\t': k += 1
        if k >= j: break
        if s[k] != '"':
            raise ValueError('unexpected key start %r' % s[k:k+40])
        e = k + 1
        while s[e] != '"':
            if s[e] == '\\': e += 2; continue
            e += 1
        key = s[k+1:e]
        c = e + 1
        while s[c] in ' \n\t': c += 1
        if s[c] != ':':
            raise ValueError('expected : after key %r' % key)
        v = c + 1
        while s[v] in ' \n\t': v += 1
        if s[v] not in '[{':
            raise ValueError('expected object/array value for %r' % key)
        vend = match_bracket(s, v)
        out.append((key, k, vend))
        k = vend + 1
    return out


STORY_MAP = re.compile(r'=\s*\{"[A-E]\.\d":\{story:\{')


def filter_story_maps(s):
    """Drop every subtopic outside KEEP_SUBTOPICS from the notes/story maps."""
    report, pos = [], 0
    while True:
        m = STORY_MAP.search(s, pos)
        if not m:
            break
        i = s.index('{', m.end() - len(m.group(0)) + m.group(0).index('{'))
        j = match_bracket(s, i)
        els = entries(s, i, j)
        keep = [s[a:b+1] for k, a, b in els if k in KEEP_SUBTOPICS]
        dropped = [k for k, _, _ in els if k not in KEEP_SUBTOPICS]
        new = '{' + ','.join(keep) + '}'
        report.append((len(keep), len(els), dropped, (j - i + 1) - len(new)))
        s = s[:i] + new + s[j+1:]
        pos = i + len(new)
    return s, report


def assert_clean(s):
    """Refuse to write a sample that still carries locked content.

    The file got 320 KB lighter last time and still held every locked
    subtopic, so size is not evidence. Check for the content itself.
    """
    leaks = sorted({m for m in re.findall(r'"([A-E]\.\d)":\{story:\{', s)
                    if m not in KEEP_SUBTOPICS})
    if leaks:
        raise SystemExit('REFUSING TO WRITE: locked subtopics still present: '
                         + ', '.join(leaks))
    return len(re.findall(r'"([A-E]\.\d)":\{story:\{', s))


# --- copy written for the full course, rewritten for the sample -----------

COPY = [
    ('"25 Labs"', '"3 Labs"'),
    ('"Browse All 25 Interactive Labs"', '"Browse the Sample Labs"'),
    ('n.jsx("h2",{children:"Five Themes of IB Physics (2025)"})',
     'n.jsx("h2",{children:"Theme A \u2014 Space, Time and Motion"})'),
    ('"Every single subtopic has its own live HTML5 lab \u2014 plus a Paper 1B error-bar & max/min gradient workbench."',
     '"Each subtopic in this sample has its own live HTML5 lab. The full Atlas has one for all 24."'),
    ('heroLead:"A complete, shareable study atlas for both Standard Level and Higher Level. '
     'Every subtopic from A.1 to E.5 opens with a fun historical story, continues with '
     'handwritten-style IB notes, ATL & ATT profiles, real-time interactive simulations, '
     'an annotated 2025 Data Booklet, and practice across Papers 1A, 1B, and 2."',
     'heroLead:"A free sample of the IB Physics Atlas \u2014 the first three subtopics of '
     'Theme A, open to everyone. Each one opens with a historical story, continues with '
     'handwritten-style IB notes, ATL & ATT profiles, a real-time interactive lab, the '
     'annotated 2025 Data Booklet, and exam-style practice. The complete Atlas covers all 24 '
     'subtopics from A.1 to E.5; ask Mr. Gamal for access."'),
    ('const F=" (Student Edition)";document.title=`${e.siteTitle}${F} | ${e.teacherName} \u00b7 ${e.schoolName}`',
     'const F=" \u2014 Free Sample (Theme A)";document.title=`${e.siteTitle}${F} | ${e.teacherName}`'),
    ('<title>IB Physics Atlas (Student Edition) \u2014 Mr. Mohamed Gamal | International School of Egypt</title>',
     '<title>IB Physics Atlas \u2014 Free Sample (Theme A) | Mr. Mohamed Gamal</title>'),
    # This page is the one that gets shared, so the link preview has to
    # describe the sample rather than the whole course.
    ('content="IB Diploma Physics (SL & HL, First Assessment 2025) by Mr. Mohamed Gamal, '
     'Physics Teacher at International School of Egypt: 24 handwritten-style subtopics with '
     'story intros, ATL & ATT, 25 interactive HTML5 labs, 139 exam-style questions '
     '(205 graded items), and annotated Data Booklet."',
     'content="A free sample of the IB Physics Atlas by Mr. Mohamed Gamal, Physics Teacher at '
     'the International School of Egypt \u2014 Theme A subtopics A.1 Kinematics, A.2 Forces and '
     'Momentum and A.3 Work, Energy and Power, with handwritten-style IB notes, three '
     'interactive HTML5 labs, exam-style questions and the annotated 2025 Data Booklet. '
     'SL & HL, First Assessment 2025."'),
]


def rewrite_copy(s):
    for old, new in COPY:
        n = s.count(old)
        if n != 1:
            raise SystemExit(f'copy edit matched {n} times, expected 1: {old[:70]}')
        s = s.replace(old, new, 1)
    # the sample is meant to be findable; the locked editions are not
    s = s.replace('<meta name="robots" content="noindex,nofollow,noarchive,noimageindex" />\n', '', 1)

    og = ('<meta property="og:type" content="website" />\n'
          '    <meta property="og:title" content="IB Physics Atlas \u2014 Free Sample (Theme A)" />\n'
          '    <meta property="og:description" content="Three IB Physics subtopics, free: '
          'Kinematics, Forces and Momentum, and Work, Energy and Power \u2014 notes, '
          'interactive labs and exam questions." />\n'
          '    <title>')
    s = s.replace('<title>', og, 1)
    return s


if __name__ == '__main__':
    before, after, report = run(sys.argv[1], sys.argv[2])
    s = io.open(sys.argv[2], encoding='utf-8').read()
    s, fk, ft = filter_flashcards(s)
    s, smap = filter_story_maps(s)
    s = rewrite_copy(s)
    kept_subtopics = assert_clean(s)
    io.open(sys.argv[2], 'w', encoding='utf-8').write(s)

    for name, kept, total, saved in sorted(report):
        print(f'  {name:>3}: kept {kept}/{total:<3} (-{saved:,} bytes)')
    print(f'   pl: kept {fk}/{ft} flashcards')
    for kept, total, dropped, saved in smap:
        print(f'  map: kept {kept}/{total:<3} (-{saved:,} bytes)'
              + (f'  dropped {", ".join(dropped)}' if dropped else ''))
    print(f'  notes/story subtopics remaining: {kept_subtopics}')
    print(f'\n{before:,} -> {len(s):,} bytes ({100*(before-len(s))/before:.0f}% removed)')
