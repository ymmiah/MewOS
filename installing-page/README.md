# MewOS Installing page — content pack

Yasin's direction: the installing progress page shows all our programs
and features with animation, and the page is dedicated to our GitHub —
when we publish an update, the pictures there update too.

## What is here
- `slides.json` — pack manifest: schema, version, channel, source repo,
  slides (id, title, plain-English text, media file, type, duration,
  module link, SHA-256, bytes). 10 slides: Welcome (animated cat),
  AutoMoto, MewPaw, Mew Media Player, Document Studio, Developer
  Studio, Backup, apps side by side (honest preview wording), Updates,
  Make it yours. Media about 1.3 MB total, resized copies of our screens.
- `media/` — slide images plus `cat-installing.webp` / `.gif`
  (animated bobbing/blinking cat with progress dots, from branding frames).
- `tools/update_pack.py` — stdlib updater: fetch pack from GitHub,
  verify Ed25519 signature with the registry key and every media
  checksum, cache locally, fall back to the bundled pack offline.
  Newer signed pack replaces pictures with no OS update. Exact counts.
  Pack size cap 25 MB.
- `calamares/show.qml` — slideshow reading slides.json: AnimatedImage
  (WebP/GIF) or still, crossfade, progress bar, plain status.
  Integration: in the ISO build this replaces the static slideshow in
  the branding pack; the branding folder itself is untouched.
- `tests/` — verify, fallback, version and tamper tests.

## GitHub layout (planned repo ymmiah/MewOS)
```
installing-page/
  slides.json          <- manifest, signed as slides.json.sig
  media/               <- pictures and animations
  tools/update_pack.py
  calamares/show.qml
```
Publishing refreshes pictures: edit slides/media in the repo, bump
pack version, tag (Yasin's call) -> CI signs the pack with the release
key and publishes to the registry -> installer fetches the newer signed
pack at install time when online, verifies signature and checksums,
caches it; offline installs use the bundled pack from the ISO. Same
pack serves every install, so pictures are never stale on a new ISO
and update without rebuilding the OS.

## Honest limits
- No MewOS GitHub repo yet; URL is a placeholder (ymmiah/MewOS).
- Prototype registry key signs test fixtures only; production key
  custody is Yasin's decision.
- Animated WebP/GIF support in the installer's Qt build to verify in
  the VM; real video (mp4) codec in installer also to verify — pack
  format allows media_type video when proven.
- Slide pictures are prototype screens, labelled as such; progress
  64/100 in the preview is an example.
- Fetch is manifest-first in the prototype; media download/resume and
  staged rollout come with registry hosting.
