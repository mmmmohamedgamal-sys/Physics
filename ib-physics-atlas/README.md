# IB Physics Atlas — website

IB Diploma Physics (SL & HL, First Assessment 2025)
Mr. Mohamed Gamal · Physics Teacher · International School of Egypt

A static site that publishes both Atlas editions. Same hosting pattern as the
Physics Studio site: GitHub for the source, Firebase Hosting for the serving,
Firestore for student feedback.

---

## What students get

| Page | Path | Who it is for |
|---|---|---|
| Atlas hub — intro, what's inside, how to use it, feedback form | `/` | Everyone |
| **Student Edition** | `/student/` | Students |
| Teacher Edition (gradebook, overrides, answer keys, exports) | `/teacher-1e0faa4b505b/` | You only |
| Student feedback reader + Excel export | `/teacher-1e0faa4b505b/feedback.html` | You only |

### The teacher path is deliberately unguessable

The Teacher Edition contains answer keys and the gradebook, and a static host
cannot keep a logged-out visitor out of a file it serves. So the folder name
carries 12 random hex characters, the pages send `noindex, nofollow, noarchive`,
`robots.txt` disallows the prefix, and **no page on the public site links to it**.

Bookmark the teacher URL. Do not post it in a class group. If it ever leaks,
rename the folder to a fresh random string and redeploy — that is the reset.

---

## Deploy

The site is pinned to its **own** Firebase Hosting site, `ib-physics-atlas`, so
deploying it cannot overwrite the existing `mrgamalise` default site.

### First time

```bash
cd ib-physics-atlas
firebase login
firebase hosting:sites:create ib-physics-atlas   # one time; leaves your current site alone
firebase deploy --only hosting:atlas
```

Live at **https://ib-physics-atlas.web.app**

### Every time after that

```bash
cd ib-physics-atlas
firebase deploy --only hosting:atlas
```

### Or let GitHub do it

`.github/workflows/deploy-atlas.yml` deploys on every push to `main` that
touches this folder. It needs one repository secret,
`FIREBASE_SERVICE_ACCOUNT_MRGAMALISE` — run `firebase init hosting:github` to
generate and add it. Until the secret exists the job skips silently, so nothing
fails in the meantime.

---

## Updating the content

The Teacher Edition exports an updated Student Edition HTML once you have set
announcements, overrides and gradebook entries. To publish that:

```bash
cp ~/Downloads/<exported-student-file>.html ib-physics-atlas/public/student/index.html
git add -A && git commit -m "Atlas: update Student Edition" && git push
```

Students pick the new version up on their next load — the HTML is served with
`must-revalidate`, so browsers check for a change every visit but re-download
the file only when it has actually changed.

---

## Student feedback

The hub's feedback form writes to the **`feedback`** collection of the
`mrgamalise` Firestore database — the same collection and the same field names
the Physics Studio page uses (`name`, `email`, `topic`, `rating`, `message`,
`createdAt`), plus `source: "atlas-hub"` so you can tell the two sites apart.

Your existing Firestore rules already cover it, so **no rules change is needed
and none is deployed from here** — `firebase.json` declares hosting only.

To read it: open `/teacher-1e0faa4b505b/feedback.html`, sign in with the Google account
named as owner in your rules, then **Load feedback** and **Download as Excel**.

---

## Progress and privacy

Both editions keep student work in that browser's `localStorage`
(`atlas-progress-v1`, `atlas-prefs-v1`, `atlas-student-profile-v1`,
`atlas-report-v1`). Nothing about a student's progress leaves their device
unless they submit it, so there is no personal data to protect server-side and
students must use the same browser each time. The Atlas's own export button is
how they move progress between devices.

The Teacher Edition's optional **Google Apps Script Web App URL** field still
works for one-click live Google Sheet submission if you prefer that route over
the gradebook export.

---

## Layout

```
ib-physics-atlas/
├── firebase.json              hosting only, pinned to site "ib-physics-atlas"
├── .firebaserc                project mrgamalise, target "atlas"
└── public/
    ├── index.html             the hub + feedback form
    ├── robots.txt
    ├── student/index.html     Student Edition
    └── teacher-1e0faa4b505b/
        ├── index.html         Teacher Edition
        └── feedback.html      feedback reader + Excel export
```
