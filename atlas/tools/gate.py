#!/usr/bin/env python3
"""Wrap an HTML file in a passcode gate: AES-256-GCM, PBKDF2-SHA256.

The served file contains only ciphertext. Without the passcode there is
nothing readable in it -- view-source shows a base64 blob.
"""
import base64, io, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITERATIONS = 200_000

TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive,noimageindex">
<title>__TITLE__</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%23141821'/%3E%3Ccircle cx='32' cy='32' r='16' fill='none' stroke='%235B9BFF' stroke-width='4'/%3E%3Cline x1='32' y1='10' x2='32' y2='54' stroke='%23F5B942' stroke-width='4' stroke-linecap='round'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@700&display=swap" rel="stylesheet">
<style>
:root{color-scheme:dark light}
*{box-sizing:border-box}
body{
  margin:0;min-height:100vh;display:grid;place-items:center;padding:1.5rem;
  background:#0b111b;color:#e8eef6;
  font:16px/1.6 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
}
.card{
  width:100%;max-width:26rem;background:#10192a;border:1px solid #22324a;
  border-radius:16px;padding:2rem 1.75rem;text-align:center
}
.logo{margin:0 auto .9rem;display:block}
.hand{font-family:Caveat,cursive;font-size:1.5rem;color:#f5b942;margin:0 0 .15rem}
h1{font-size:1.3rem;margin:0 0 .5rem;letter-spacing:-.01em}
p.sub{color:#8496b0;font-size:.95rem;margin:0 0 1.5rem}
label{display:block;text-align:left;font-weight:650;font-size:.92rem;margin-bottom:.35rem}
input{
  width:100%;font:inherit;font-size:1.05rem;text-align:center;letter-spacing:.02em;
  color:#e8eef6;background:#0b111b;border:1px solid #324766;border-radius:10px;
  padding:.75rem .8rem;margin-bottom:.9rem
}
input:focus-visible,button:focus-visible{outline:2px solid #5b9bff;outline-offset:3px}
button{
  width:100%;font:inherit;font-weight:750;cursor:pointer;min-height:48px;
  border:none;border-radius:10px;background:#5b9bff;color:#07101f;
}
button:disabled{opacity:.55;cursor:not-allowed}
#msg{min-height:1.5em;margin:.9rem 0 0;font-size:.92rem;color:#8496b0}
#msg.err{color:#f87171}
.foot{margin-top:1.5rem;padding-top:1.1rem;border-top:1px solid #22324a;color:#8496b0;font-size:.85rem}
@media (prefers-color-scheme: light){
  body{background:#f6f4ef;color:#141b26}
  .card{background:#fffdf6;border-color:#e2ddd2}
  input{background:#f6f4ef;color:#141b26;border-color:#cdc6b6}
  button{background:#173466;color:#fffdf6}
  .hand{color:#b5710a}
  p.sub,#msg,.foot{color:#667285}
  .foot{border-top-color:#e2ddd2}
}
</style>
</head>
<body>
<main class="card">
  <svg class="logo" width="46" height="46" viewBox="0 0 64 64" aria-hidden="true">
    <rect width="64" height="64" rx="14" fill="#141821"/>
    <circle cx="32" cy="32" r="16" fill="none" stroke="#5B9BFF" stroke-width="4"/>
    <line x1="32" y1="10" x2="32" y2="54" stroke="#F5B942" stroke-width="4" stroke-linecap="round"/>
  </svg>
  <p class="hand">IB Physics Atlas</p>
  <h1>__HEADING__</h1>
  <p class="sub">__SUBTITLE__</p>

  <form id="f">
    <label for="pass">Class passcode</label>
    <input id="pass" name="pass" type="password" autocomplete="current-password"
           autocapitalize="off" autocorrect="off" spellcheck="false" required>
    <button id="go" type="submit">Unlock</button>
  </form>
  <p id="msg" role="status" aria-live="polite"></p>

  <p class="foot">Mr. Mohamed Gamal · Physics<br>International School of Egypt</p>
</main>

<script>
(function () {
  var SALT = "__SALT__", IV = "__IV__", ITER = __ITER__, STORE = "__STORE__";
  var form = document.getElementById('f'),
      pass = document.getElementById('pass'),
      go   = document.getElementById('go'),
      msg  = document.getElementById('msg');

  function b64(s) {
    var raw = atob(s), out = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out;
  }
  function say(t, bad) { msg.textContent = t; msg.className = bad ? 'err' : ''; }

  // Phones like to capitalise the first letter and turn "-" into a long dash.
  // Try what was typed, then a tidied-up version of it.
  function variants(p) {
    var tidy = p.trim().toLowerCase()
                .replace(/[\u2010-\u2015\u2212]/g, '-')
                .replace(/\s+/g, '');
    return tidy === p ? [p] : [p, tidy];
  }

  // The payload element sits after this script, so it is read on demand --
  // not here, where it does not exist yet.
  var payload = null, payloadError = null;
  function getPayload() {
    if (payload) return payload;          // cached once it has been read
    payloadError = null;                  // never latch a failure: retry
    try {
      var el = document.getElementById('payload');
      if (!el) throw new Error('payload element not parsed yet');
      payload = b64(el.textContent.trim());
    } catch (e) {
      payloadError = e;
    }
    return payload;
  }

  async function attempt(phrase) {
    var enc = new TextEncoder();
    var base = await crypto.subtle.importKey('raw', enc.encode(phrase), 'PBKDF2', false, ['deriveKey']);
    var key = await crypto.subtle.deriveKey(
      { name: 'PBKDF2', salt: b64(SALT), iterations: ITER, hash: 'SHA-256' },
      base, { name: 'AES-GCM', length: 256 }, false, ['decrypt']
    );
    return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(IV) }, key, getPayload());
  }

  async function unlock(typed) {
    getPayload();
    if (payloadError) {
      var e = new Error('payload'); e.kind = 'payload'; throw e;
    }
    var list = variants(typed), last = null;
    for (var i = 0; i < list.length; i++) {
      try {
        var plain = await attempt(list[i]);
        var html = new TextDecoder().decode(plain);
        try { localStorage.setItem(STORE, list[i]); } catch (e) {}
        document.open(); document.write(html); document.close();
        return;
      } catch (err) { last = err; }
    }
    // Decryption failing with the tag check is a wrong passcode. Anything
    // else -- out of memory, a half-downloaded page -- is not, and saying
    // "wrong passcode" would send the reader hunting for the wrong problem.
    var wrong = last && (last.name === 'OperationError' || last.name === 'InvalidAccessError');
    var e2 = new Error('fail'); e2.kind = wrong ? 'wrong' : 'other'; e2.cause = last; throw e2;
  }

  function report(err) {
    if (err.kind === 'payload') {
      say('This page did not finish downloading. Reload it and try again.', true);
    } else if (err.kind === 'other') {
      say('Could not unlock on this device (' + ((err.cause && err.cause.name) || 'unknown')
          + '). Try reloading, or a different browser.', true);
    } else {
      say('That passcode is not right. It is two words and a number, all lowercase, '
          + 'joined by dashes. Check it with Mr. Gamal.', true);
    }
  }

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    var typed = pass.value;
    if (!typed.trim()) return;
    go.disabled = true;
    say('Unlocking\u2026 this can take a few seconds on a phone.');
    try {
      await unlock(typed);
    } catch (err) {
      go.disabled = false;
      report(err);
      pass.value = '';
      pass.focus();
    }
  });

  // This script is parsed before the payload element below it, so the
  // saved-code attempt waits for the document to finish. Running it early
  // made it fail, clear the saved code, and leave the reader stuck.
  function resume() {
    var saved = null;
    try { saved = localStorage.getItem(STORE); } catch (e) {}
    if (!saved) { pass.focus(); return; }
    say('Unlocking\u2026');
    unlock(saved).catch(function (err) {
      // Only forget the saved code if it is genuinely the wrong one.
      if (err && err.kind === 'wrong') {
        try { localStorage.removeItem(STORE); } catch (e) {}
        say('');
      } else {
        report(err);
      }
      pass.focus();
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', resume);
  } else {
    resume();
  }

  if (!window.crypto || !crypto.subtle) {
    say('This browser cannot unlock the page. It needs a secure (https) connection '
        + 'and a current browser \u2014 try Chrome, Safari or Firefox.', true);
    go.disabled = true;
  }
})();
</script>
<script id="payload" type="text/plain">__PAYLOAD__</script>
</body>
</html>
'''


def gate(src, dest, passphrase, title, heading, subtitle, store):
    data = io.open(src, 'rb').read()
    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32,
                     salt=salt, iterations=ITERATIONS).derive(passphrase.encode())
    ct = AESGCM(key).encrypt(iv, data, None)

    out = TEMPLATE
    for token, value in (
        ('__TITLE__', title), ('__HEADING__', heading), ('__SUBTITLE__', subtitle),
        ('__SALT__', base64.b64encode(salt).decode()),
        ('__IV__', base64.b64encode(iv).decode()),
        ('__ITER__', str(ITERATIONS)),
        ('__STORE__', store),
        ('__PAYLOAD__', base64.b64encode(ct).decode()),
    ):
        assert token in out, token
        out = out.replace(token, value)

    io.open(dest, 'w', encoding='utf-8').write(out)
    return len(data), len(ct), os.path.getsize(dest)


if __name__ == '__main__':
    cfg = json.loads(sys.argv[1])
    a, b, c = gate(**cfg)
    print(json.dumps({'plain': a, 'cipher': b, 'page': c}))
