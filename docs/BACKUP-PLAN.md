# MewOS Backup: user's own cloud, encrypted

30 December 2026. Yasin's direction: if the user wants, back up
the device to their cloud — OneDrive, Google Drive and similar.

## The rule

Backup is the user's choice, the user's cloud, the user's key.
Mewlith runs no backup server and can never read the backup.
No account with us, no telemetry, works fully offline without it.

## Routes compared

| Route | Cost | Licence | Verdict |
|---|---|---|---|
| Official OneDrive/Google clients | Free with account | Proprietary, no Linux desktop client for OneDrive/Google Drive | Not usable as the engine |
| **rclone engine, our interface** | Free | MIT | **Chosen:** 70+ providers incl. OneDrive, Google Drive, Dropbox, S3, WebDAV, SFTP; client-side encryption of contents and names; only changed files transfer; hash checks |
| restic on top of rclone | Free | BSD-2 | Later option for deduplicated snapshot history |
| Our own cloud | Servers cost money | Ours | Rejected: user already has a cloud; we never hold their data |

## How it works for the user

1. Settings → Backup → **Connect OneDrive** or **Connect Google
   Drive** (also Dropbox, Nextcloud/WebDAV, SFTP, USB drive).
   Sign-in happens in the browser with the provider; MewOS never
   sees the password, only a revocable access token stored in the
   system keyring.
2. Choose what to back up, plain checkboxes, large text:
   - Documents, Pictures, Music, Videos, Desktop
   - MewOS settings: layout, icon pack, theme, AutoMoto name/voice
   - App list and module versions (apps reinstall from registry,
     not from backup)
   - AutoMoto memory, only if the user ticks it
3. Set a **backup password**. Everything is encrypted on the
   device before upload; the cloud only ever sees scrambled
   files with scrambled names. Recovery key shown once to save
   or print. Forgotten password means the backup cannot be
   opened — said plainly before they confirm, no back door.
4. Schedule: automatic daily/weekly, on Wi-Fi only option,
   pause on battery option, bandwidth limit option.
5. Backup runs in the background, progress out of 100, exact
   counts: files checked, changed, uploaded, failed. Failures
   named plainly, never silent.
6. Version history kept in the cloud (keep last N backups,
   user choice), so an accidentally deleted or damaged file can
   come back from yesterday's copy.

## Restore

- **New device / reinstall:** installer offers "Restore from my
  cloud" — sign in, enter backup password, pick a date, files
  and settings come back, modules reinstall from the signed
  registry at the recorded versions.
- **One file:** Backup screen → browse dates → restore that file
  or folder, with undo.
- **Verify:** monthly automatic check reads back hashes; a
  restore test button proves a sample file opens. Backup that
  has never restored is labelled unproven, honestly.

## Centralised, like everything

Backup is its own module (`backup`) with the standard manifest.
It updates alone through the registry, same version same day on
MewOS, Windows, macOS and Linux — so a user moving between
systems keeps one backup format and one password.

## Honest limits

- Provider storage limits are the user's plan: free tiers fill
  up; MewOS warns before, with exact size needed vs free space.
- Google Drive rate limits can slow very large first backups;
  scheduled overnight first backup offered.
- Encryption protects content and names; the provider still
  sees total size and upload times.
- Lost password + lost recovery key = backup unrecoverable.
  That is the price of us never being able to read it.

## Proof gates

1. Connect test account, back up a known folder, exact counts.
2. Cloud copy inspected: contents and names unreadable.
3. Delete local copy, restore, hashes match original.
4. Restore settings on a second install; layout/icons return.
5. Wrong password refused plainly; recovery key works.
6. Interrupted backup resumes; no partial file claimed good.
