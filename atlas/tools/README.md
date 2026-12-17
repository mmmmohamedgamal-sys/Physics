# Re-locking the Atlas after an update

The files served from `student/` and `teacher-*/` are **encrypted**. Never
commit a plaintext Atlas export — run it through the gate first.

After the Teacher Edition exports a new Student Edition:

```bash
cd atlas
python3 tools/gate.py '{
  "src":"/path/to/the-export.html",
  "dest":"student/index.html",
  "passphrase":"YOUR-CLASS-PASSCODE",
  "title":"IB Physics Atlas (Student Edition) — Mr. Mohamed Gamal",
  "heading":"Student Edition",
  "subtitle":"Enter the passcode Mr. Gamal gave your class. You only need to do this once on this device.",
  "store":"atlas-student-key-v1"
}'
git add -A && git commit -m "Atlas: update Student Edition" && git push
```

**To change a passcode**, run the same command with a new `passphrase` and bump
`store` (e.g. `atlas-student-key-v2`) so every device is asked again.

Needs `pip install cryptography`.

The passcodes are deliberately not written down anywhere in this repository.
