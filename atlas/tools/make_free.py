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
    'k2': 'empty',         # Paper 1B sets (all sit outside Theme A)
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


if __name__ == '__main__':
    before, after, report = run(sys.argv[1], sys.argv[2])
    for name, kept, total, saved in sorted(report):
        print(f'  {name:>3}: kept {kept}/{total:<3} (-{saved:,} bytes)')
    print(f'\n{before:,} -> {after:,} bytes ({100*(before-after)/before:.0f}% removed)')
