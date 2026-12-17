# IB Physics Atlas — website

IB Diploma Physics (SL & HL, First Assessment 2025)
Mr. Mohamed Gamal · Physics Teacher · International School of Egypt

Same setup as the Physics Studio site: **GitHub Pages serves the pages,
Firebase handles student feedback.** Pushing to `main` publishes it — there is
no build step and nothing to run.

---

## Live links

| Page | URL | Who it is for |
|---|---|---|
| **Atlas hub** — what's inside, how to use it, feedback form | [https://mmmmohamedgamal-sys.github.io/Physics/atlas/](https://mmmmohamedgamal-sys.github.io/Physics/atlas/) | Everyone |
| **Free sample — Theme A** (A.1–A.3, no passcode) | [https://mmmmohamedgamal-sys.github.io/Physics/atlas/free/](https://mmmmohamedgamal-sys.github.io/Physics/atlas/free/) | Anyone |
| **Student Edition** | [https://mmmmohamedgamal-sys.github.io/Physics/atlas/student/](https://mmmmohamedgamal-sys.github.io/Physics/atlas/student/) | Students |
| Teacher Edition — gradebook, overrides, answer keys, exports | `https://mmmmohamedgamal-sys.github.io/Physics/atlas/teacher-1e0faa4b505b/` | You only |
| Feedback reader + Excel export | `https://mmmmohamedgamal-sys.github.io/Physics/atlas/teacher-1e0faa4b505b/feedback.html` | You only |

### The free sample

`free/` holds A.1, A.2 and A.3 only, open to anyone with no passcode. It is a
real cut, not a hidden one: `tools/make_free.py` filters the data arrays, so
Themes B–E, A.4 and A.5 — their notes, labs, questions and flashcards — are
**not in that file at all**. Counts, the syllabus sidebar and the question bank
all recompute from what is left (3 subtopics, 3 labs, 17 questions, 1 Paper 1B
set, 8 flashcards), and the hero text points readers to you for the full Atlas.
The script also rewrites the copy and the page title, so re-running it
reproduces exactly what is published — no hand edits afterwards.

To rebuild it after updating the Student Edition:

```bash
cd atlas
python3 tools/make_free.py /path/to/plain-student-export.html free/index.html
```

Edit `KEEP_SUBTOPICS` at the top of that script to change which subtopics are
free. The lab *simulation code* for other topics still sits in the bundle —
that is shared program code, not teaching content — but there is no data to
reach it with.

### The content is encrypted

`student/` and `teacher-*/` are **not** plain HTML any more. Each is AES-256-GCM
ciphertext wrapped in a small passcode page. Opening either one asks for a
passcode; the browser derives the key with PBKDF2 (200,000 rounds) and decrypts
in memory. Get it wrong and there is nothing readable in the file — view-source
shows a base64 blob.

The two editions use **different** passcodes, so the class code does not open
the answer keys. Each device is asked once, then remembers.

The passcodes are not written down in this repository. See `tools/README.md` for
how to re-lock the file after an update, and how to change a passcode.

What this does **not** do: a student you let in can still save their copy of the
page. The passcode controls who gets in, not what they do afterwards.

### Kept out of search

Every page sends `noindex, nofollow, noarchive, noimageindex` and `robots.txt`
disallows the whole folder, so the Atlas should not turn up in Google or Bing.
That hides it from strangers who are *searching*. The passcode above is what
stops anyone who is simply handed the link.

**Give students the hub link.** It is the one page that explains how the Atlas
works before they dive in, and the feedback form lives there.

### Why the teacher path looks like that

The Teacher Edition holds answer keys and the gradebook, and GitHub Pages
cannot keep a visitor out of a file it serves — there is no login layer to add.
So the protection is obscurity, applied properly:

- the folder name carries 12 random hex characters
- the pages send `noindex, nofollow, noarchive`
- `robots.txt` disallows the `/teacher-` prefix
- **no public page links to it**

Bookmark it. Don't paste it into a class group or a shared doc. If it ever
leaks, rename the folder to a fresh random string and push — that is the reset.

---

## Updating the Atlas

The Teacher Edition exports an updated Student Edition once you have set
announcements, overrides and gradebook entries. To publish that export:

```bash
cp ~/Downloads/<exported-student-file>.html atlas/student/index.html
git add -A && git commit -m "Atlas: update Student Edition" && git push
```

Students see it on their next load. GitHub Pages takes a minute or two to
rebuild, and the HTML is served `must-revalidate`, so browsers check for a new
version every visit but only re-download the 1.8 MB file when it has actually
changed.

---

## Student feedback

The hub's form writes to the **`feedback`** collection of the `mrgamalise`
Firestore database, using the **exact same eight fields** the Physics Studio
page already writes (`name`, `topic`, `rating`, `message`, `sent`, `uid`,
`email`, `createdAt`) — so whatever your current Firestore rules validate, they
accept these too. Messages from the Atlas are marked in the `topic` value
(`Atlas · Theme C`, `Atlas · Something is broken`), which keeps the schema
identical while still telling the two sites apart at a glance.

If a message can't be sent, it is kept in that browser under
`atlas-feedback-outbox-v1` and the student is told, so nothing is silently
lost.

**No Firestore rules change is needed and none is deployed from here.** Your
existing rules already cover this collection, and `firebase.json` declares
hosting only, so nothing about your Firebase project is overwritten by this
folder.

To read it: open `teacher-1e0faa4b505b/feedback.html`, sign in with the Google account
named as owner in your rules, then **Load feedback** and **Download as Excel**.
Any other Google account is refused by the rules.

---

## Optional: also serve it from Firebase Hosting

Not required — Pages already serves it. If you want the
`ib-physics-atlas.web.app` URL as well:

```bash
cd atlas
firebase login
firebase hosting:sites:create ib-physics-atlas   # a NEW site; your current one is untouched
firebase deploy --only hosting:atlas
```

`.github/workflows/deploy-atlas.yml` then keeps it in sync automatically once
you add the `FIREBASE_SERVICE_ACCOUNT_MRGAMALISE` repository secret
(`firebase init hosting:github` generates it). Until that secret exists the
deploy step is skipped and the run still passes.

---

## Progress and privacy

Both editions keep student work in that browser's `localStorage`
(`atlas-progress-v1`, `atlas-prefs-v1`, `atlas-student-profile-v1`,
`atlas-report-v1`). No progress data leaves a student's device unless they
submit it, so there is nothing personal to protect server-side — and students
must use the same browser each time. The Atlas's own export button is how they
carry progress between a phone and a laptop.

The Teacher Edition's optional **Google Apps Script Web App URL** field still
works if you prefer one-click submission to a live Google Sheet over the
gradebook export.

---

## Layout

```
atlas/
├── index.html                 the hub + feedback form
├── robots.txt
├── firebase.json              optional Firebase Hosting, pinned to site "ib-physics-atlas"
├── .firebaserc                project mrgamalise, target "atlas"
├── student/index.html         Student Edition
└── teacher-1e0faa4b505b/
    ├── index.html             Teacher Edition
    └── feedback.html          feedback reader + Excel export
```
