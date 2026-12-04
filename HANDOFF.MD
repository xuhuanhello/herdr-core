# Core fork releases

## Legacy fork packages

- Core builds from this fork report `+fork.xuhuanhello.N` in both `hc --version` and the protocol handshake. The App uses that version to distinguish a Core that is already running from the executable it found.
- The two archive URLs are tied to the GitHub release tag and verified against the manifest's SHA-256 before extraction. Use an isolated session and state directories to verify a Core update.
- An existing Mac bundle must select the bundled executable from release archives even when it is installed outside the home directory. The updater cannot replace a bundle with a standalone executable.
- Keep macOS test socket paths short. The Core test harness accepts `HC_TEST_TMPDIR=/tmp` and creates its own isolated subdirectories.

## Standard versions and installation

- The fork uses Cargo's version in the executable, protocol and manifest. GitHub's latest release and the `fork-v<version>` tag serve the standard release data.
- The release includes Core's usual installers with this fork's default address. The standard CLI and state layout let SSH clients find this Core and let new builds take over existing sessions.

## Mac release signing

- The fork's default-branch release uses the five Apple credentials in [macOS signing](distribution/macos-signing.md) in the GitHub `release` environment. Restrict that environment to the default branch. Use the same signing team as the App fork and keep the identifier `dev.herdr.core` stable.
- The macOS release notarizes both the bundle and the standalone executable before packing the archive. The first Developer ID release can require reauthorizing the bundle, and existing terminals keep their original holder during the transition.
- Use the same `APPLE_TEAM_ID` in both release environments. The release uses the value to verify the signed Core bundle. Use the fork installer for the first signed transition and verify it over an older ad hoc install.
- GitHub canceled the first signed Core build before it acquired a `macos-26` runner. The fork uses upstream's `macos-15` Apple Silicon image with the same signing, notarization, and release checks.

## Terminal backports in 0.1.24

- Keep the OpenRPC schema and `hc --skill` in sync with the new `hc read` completeness reason. Regenerate the schema when bumping the Core version so its `info.version` matches `hc schema`. The `stitch`, `viewer_activity`, and `m7` tests cover the image and disconnected-wait regressions in isolated sessions.
- The remote Windows installer test uses a fixture URL ending in `/releases`, so place its manifest under `download/fork-v<version>` like the fork's real releases.
