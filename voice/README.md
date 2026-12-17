# Cobalt Voice fork

Android ARM64 fork of [TizenTube Cobalt](https://github.com/reisxd/TizenTubeCobalt) with an experimental English → Russian Yandex voice-over. The release APK is non-debuggable and uses a separate signing identity. Translation availability remains governed by Yandex; not all videos receive a track.

## Release pipeline

- Voice module: TizenTube pinned to `f99945a84ff767bf14ad8c1146e8e3fd49a3d628`, with the complete auditable diff in `patches/tizentube-voice.patch`. The app uses a bundled module, not a mutable remote JS payload.
- The scheduled workflow polls the latest non-draft, non-prerelease upstream GitHub release. The native job checks out that release and fails if a fork patch does not apply or build. This repository's release tag is `voice-vX.Y.Z`, and the workflow publishes the exact upstream SHA and APK checksum.
- Set `COBALT_BUILD_RUNNER` to a **dedicated disposable** Linux GitHub Actions runner label with at least 100 GiB of free disk, the operating-system build prerequisites (including `gperf`), Java via Chromium's hooks, and Node.js. Do not register a personal workstation with access to private files or services. Until a runner is configured, release discovery can run but native build is skipped.
- Keep automatic publishing disabled until a working candidate has been tested. For signing, configure secrets `COBALT_SIGNING_KEY_B64` and `COBALT_SIGNING_STORE_PASSWORD`, plus variables `COBALT_SIGNING_ALIAS` and `COBALT_SIGNER_SHA256`. Use a dedicated backed-up key (same store/key password). The upstream compile job never gets those secrets. To enable automatic release publication after verification, set `COBALT_VOICE_AUTO_RELEASE=true`.
- Public forks may require [enabling GitHub Actions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows) before the schedule runs. The resulting app is `io.igorch.cobalt.voice`, signed independently from stock. It can be installed alongside stock before migrating. Android does not permit replacing the original app in place with another signing key; accounts/settings are not migrated automatically.

## Bootstrap a device-verified release

1. Build the production APK for the exact stable upstream tag and sign it with the pinned release certificate. Verify it on Android before staging.
2. Stage a draft called 'voice-vX.Y.Z' at the exact fork commit, with only CobaltVoice-arm64.apk, release-sha256.txt and upstream-revision.txt.
3. Set COBALT_SIGNER_SHA256 to the public Android certificate fingerprint. Dispatch Publish verified staged Cobalt APK with the upstream tag and the tested APK SHA-256. Actions checks the draft, exact upstream SHA, package identity, version, architecture, alignment and signer before publishing. Signing material is not needed for this bootstrap job.
4. Verify the isolated Linux runner before enabling subsequent automatic releases. Leave the automatic native build paused if there is no verified runner. Forked APK updates must keep the same production certificate.

## Attribution and source

Cobalt and TizenTube retain their upstream licensing. Patches to TizenTube are GPL-3.0-only; the pinned source plus the included diff reconstruct the full module. Native Cobalt patches follow the license of the affected upstream files. Playback design references [anddea/revanced-patches](https://github.com/anddea/revanced-patches) (anddea and COOLak; GPLv3). Yandex transport uses [FOSWLY/vot.js](https://github.com/FOSWLY/vot.js), MIT, pinned in the npm lockfile. No account data, keys, or extracted phone APKs are included.
