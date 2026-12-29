# Releasing Pocket Buddies on Google Play

On Google Play the Android build of Buddy Studio Desktop is **Pocket Buddies: Virtual Pet**
(`com.friendlyuser.pocketbuddies`, named **Pocket Buddies** under the phone's icon).

`.github/workflows/google-play.yml` (**Google Play release**) tests the project, stamps a fresh
build number, exports and verifies the signed Android App Bundle (`.aab`) and companion `.apk`
with Godot 4.8 stable, saves them in the run's Artifacts, and publishes the bundle through the
Google Play Developer API (`tools/android/publish_play.mjs`).

Everything inside the app itself remains 100% offline: only the release script in CI talks to
Google's API.

## Two levels in one workflow

| Level | Secrets set | What happens |
| --- | --- | --- |
| **Signed bundle** | `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` *(already set on this repository)* | Runs the test suite, builds and signs `.aab` + `.apk` with your upload key, verifies the signature and manifest, and keeps them in the run's Artifacts for 30 days. |
| **Full Google Play upload** | The three signing secrets **plus** `PLAY_SERVICE_ACCOUNT_JSON` | Everything above, **plus** automatic upload and commit to Google Play (`internal`, `alpha`, `beta` or `production`, with optional staged rollout and "What's new" notes). |

If `PLAY_SERVICE_ACCOUNT_JSON` is not set yet, the workflow still succeeds and leaves the signed
`.aab` ready to download and drop into Google Play Console by hand.

## Versioning

- **`versionName`** (what people see, such as `1.5.1`):
  1. `version_name` typed into **Run workflow**, if given;
  2. otherwise the pushed tag without its leading `v` (tag `v1.5.1` → `1.5.1`);
  3. otherwise `application/config/version` in `project.godot` (currently `1.5.0`).
- **`versionCode`** (the whole number Google Play orders builds by):
  1. `version_code` typed into **Run workflow**, if given;
  2. otherwise the UTC date and hour as `YYMMDDHH` (for example `26122914`).
  Google Play only accepts a `versionCode` strictly higher than every earlier upload, and never
  lets a number be reused. Because `export_presets.cfg` is at `version/code=5`, `YYMMDDHH` is
  always higher and rises every hour without a commit having to bump `export_presets.cfg` first.
  (The workflow checks that `versionCode` is above `export_presets.cfg`'s `version/code` before
  building.)

## One-time setup for automatic Google Play upload

`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD` and `ANDROID_KEY_ALIAS` are already
configured on `FriendlyUser/deskpet_godot`. Ensure they hold the **same upload key** that signed
the earlier release of `com.friendlyuser.pocketbuddies` on Google Play (Play App Signing checks
the upload certificate on every update).

To turn on automatic uploads, connect a Google Cloud service account (if you already created one
for another app on the same Play Console developer account, such as Meridian, you can grant that
same service account access to **Pocket Buddies: Virtual Pet** instead of creating a second one):

1. **Google Cloud Console**:
   - Enable the **Google Play Android Developer API** in your Google Cloud project.
   - Under **IAM & Admin > Service Accounts**, create a service account (or pick your existing
     Play publisher service account) and download a JSON key, kept **outside** this repository.
2. **Google Play Console**:
   - Open **Users and permissions > Invite new users** (or edit the existing service account
     user's permissions).
   - Add **Pocket Buddies: Virtual Pet** (`com.friendlyuser.pocketbuddies`) under **App
     permissions** and grant **Release manager** access (or account-wide release permissions),
     covering releases to testing and production tracks.
3. **GitHub repository secret** (**Settings > Secrets and variables > Actions**):

   ```bash
   gh secret set PLAY_SERVICE_ACCOUNT_JSON -R FriendlyUser/deskpet_godot < /path/to/service-account.json
   ```

   (`tools/android/publish_play.mjs` accepts either the raw JSON file contents or base64-encoded
   JSON in `PLAY_SERVICE_ACCOUNT_JSON`.)

## Cutting a release

### 1. Push a version tag (automatic → `production` at 100%)

```bash
git tag v1.5.1
git push origin v1.5.1
```

Pushing a `v*` tag triggers both:
- **Build** (`.github/workflows/build.yml`): desktop, web, character packs and APK on the GitHub
  Release;
- **Google Play release** (`.github/workflows/google-play.yml`): signed `.aab` uploaded straight
  to Google Play's `production` track at 100% rollout.

### 2. Run by hand from GitHub Actions (choose track, rollout or notes)

Open **Actions > Google Play release > Run workflow** and pick:

- **`track`**: `production` (default), `beta`, `alpha` or `internal`;
- **`rollout`**: `1` for everyone, or a fraction such as `0.1` for a 10% staged rollout;
- **`release_notes`**: optional short "What's new" note (`en-US`, up to 500 characters);
- **`version_name`** / **`version_code`**: leave blank for the defaults above, or type explicit
  values;
- **`characters`**: leave blank to ship all buddies, or name folder ids (for example
  `kori lark mochi`);
- **`publish`**: untick to build, sign and save the `.aab` artifact without calling Google Play.

### 3. Upload a signed bundle from your own computer

`tools/android/publish_play.mjs` has no npm dependencies (Node 18+ built-in `node:crypto` and
`fetch`). You can validate or upload a local `.aab` with a service-account file kept outside the
repository:

```bash
# Offline check (signs a test JWT and checks the bundle header, without calling Google):
node tools/android/publish_play.mjs PocketBuddies-1.5.1-26122914.aab 26122914 internal \
  --service-account-file ~/.android-release/play-service-account.json --dry-run

# Upload to internal testing:
node tools/android/publish_play.mjs PocketBuddies-1.5.1-26122914.aab 26122914 internal \
  --service-account-file ~/.android-release/play-service-account.json

# Upload to production at a 10% staged rollout with release notes:
node tools/android/publish_play.mjs PocketBuddies-1.5.1-26122914.aab 26122914 production \
  --rollout 0.1 --notes "Faster battery-friendly floating mate and reminder fixes." \
  --service-account-file ~/.android-release/play-service-account.json
```

If Play Console says an app is still in draft state (`Only releases with status draft may be
created on draft app`), pass `--draft` to upload the bundle as a draft release first.

## Rollouts and rollbacks

- To halt a staged rollout, use **Halt rollout** on the release in Google Play Console, or raise
  it to 100% there once crash reports look clean.
- Google Play never lowers or reuses a `versionCode`. To roll back a full release, ship a new
  release with the fix (its `YYMMDDHH` `versionCode` will automatically be higher).
