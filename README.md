# anime-games-launcher RPM

[![Copr build status](https://copr.fedorainfracloud.org/coprs/philogag/myfusion/package/anime-games-launcher/status_image/last_build.png)](https://copr.fedorainfracloud.org/coprs/philogag/myfusion/package/anime-games-launcher/)

Fedora packaging for [Anime Games Launcher](https://github.com/an-anime-team/anime-games-launcher),
a community powered games launcher built around Luau scripts and a package
manager.

Built in [COPR](https://copr.fedorainfracloud.org/coprs/philogag/myfusion/) as
`philogag/myfusion`.

## Install

```sh
sudo dnf copr enable philogag/myfusion
sudo dnf install anime-games-launcher
```

The package also ships `anirun`, upstream's CLI for downloading `agl-packages`
packages and running Luau modules against the launcher runtime. It is a
developer tool and no dependency of the launcher.

Since 2.3.0 the optional games sandboxing feature launches games through the
external `bwrap` binary. The package carries `Recommends: bubblewrap`, so a
normal `dnf install` pulls it in; without it the launcher quietly runs games
unsandboxed, exactly as before 2.3.0.

Primary chroot: **Fedora 44**, the release builds target and where new versions
are tested first. **Rawhide** builds alongside it. Fedora 42 and 43 have older
builds but are no longer tracked. Upstream builds with Rust edition 2024 and
binds GTK 4.18 / libadwaita 1.7, so anything older than Fedora 42 (and EPEL)
cannot work at all.

## Why this repository is so small

COPR builds from an SRPM, and an SRPM made from this repository needs three
things: the upstream tarball, a vendor archive of the pinned crates, and the
cargo source-replacement config. Nothing else is worth version controlling, so
the repository holds only the spec and the scripts that regenerate the other two
at SRPM time:

| Path | Purpose |
| --- | --- |
| `anime-games-launcher.spec` | The package. The only file a version bump touches. |
| `.copr/Makefile` | COPR's entry point (`make -f .copr/Makefile srpm outdir=… spec=…`). |
| `scripts/srpm-make.sh` | Downloads Source0, checks the version, builds the SRPM. |
| `scripts/vendor-cargo.sh` | `cargo vendor --locked --versioned-dirs` plus the git-source config. |
| `Makefile` | Local convenience wrapper for the same pipeline. |
| `.github/workflows/upstream-version.yml` | Daily upstream check, self-merging bump PR. |

## Build the SRPM locally

```sh
make srpm        # -> tmp/anime-games-launcher-<version>-1.<dist>.src.rpm
```

Needs `rpm-build`, `cargo`, `rustc`, `curl`, `tar`, `xz` and `git`, plus network
access for the tarball and the crates. Missing tools are installed with `dnf`
unless `SRPM_MAKE_NO_DNF=1` is set.

Then build the package itself, which needs every `BuildRequires` from the spec:

```sh
sudo dnf builddep anime-games-launcher.spec
rpmbuild --rebuild tmp/anime-games-launcher-*.src.rpm
```

### How the SRPM is produced

1. `Source0` is expanded from the spec `URL`/`Name`/`Version`, downloaded, and
   its top-level directory is checked against `<name>-<version>`. Upstream tags
   releases as `v2.2.1`, which GitHub's archive naming strips back to
   `anime-games-launcher-2.2.1`.
2. The pinned `Cargo.lock` is vendored into `vendor/` and packed as
   `<name>-vendor-<version>.tar.xz`; the `[source."git+…"]` tables
   `cargo vendor` prints are kept as `Source2`, because `%cargo_prep -v` only
   replaces crates.io. This upstream pins no git sources, so `Source2` is
   currently empty — the plumbing stays so a future dependency cannot silently
   break the offline build.
3. `rpmbuild -bs` combines the spec, the three sources and nothing else.

Both generated sources are rebuilt on every run and never committed: bumping the
package means editing `Version`, `Release` and `%changelog` in the spec.

The version check in `scripts/vendor-cargo.sh` reads the `[package]` table of the
manifest that declares the package. The upstream root manifest is a virtual
workspace without a version, so the app crate's
`crates/anime-games-launcher/Cargo.toml` is the one that must agree with the
spec.

## Automatic upstream updates

`.github/workflows/upstream-version.yml` runs daily (and on demand). It compares
the spec `Version` with the latest upstream GitHub release and, when a newer one
exists, bumps the spec, opens a pull request and merges it itself. Upstream tags
with a `v` prefix (`v2.2.1`) while the spec carries the bare version, so the
workflow strips it before comparing.

There is deliberately no build verification in that workflow: the pull request
only touches `Version`, `Release` and `%changelog`, and the COPR build that
follows the merge is the safety net.

## Publishing to COPR

```sh
copr-cli create myfusion --chroot fedora-44-x86_64 --chroot fedora-rawhide-x86_64
copr-cli add-package-scm myfusion --name anime-games-launcher \
  --clone-url https://github.com/Philogag/anime-games-launcher-rpm.git \
  --branch main --method make_srpm --spec anime-games-launcher.spec
copr-cli build-package myfusion --name anime-games-launcher
```

Enable the SCM webhook (`--webhook-rebuild on`) to rebuild automatically after
every merge.

## Packaging notes

- The upstream manifest is a virtual workspace with several member crates;
  `%build` selects the two binaries explicitly (`%cargo_build -- -p
  anime-games-launcher -p anirun`, where `--` stops `%cargo_build`'s own
  `-n`/`-a`/`-f` option parsing) instead of building the whole workspace.
- The crate tree is statically linked, so every bundled crate's license is
  enumerated in `cargo-vendor.txt` (generated by `%cargo_vendor_manifest`) and
  shipped as `%license` in both (sub)packages.
- `%global rustflags_debuginfo 1` keeps build memory and `-debuginfo` size
  reasonable for a several-hundred-crate dependency tree while still producing
  debuginfo.
- No `protobuf-compiler` is needed: the runtime's protobuf API is provided by
  `protox`/`prost-reflect`, which are pure Rust. `rusqlite`, `bzip2` and `zstd`
  build their bundled C sources, and rustls' `aws-lc-sys` plus Luau's JIT need
  `cmake`, `perl` and a C/C++ toolchain.
- Upstream ships no AppStream metainfo, so the package installs only the desktop
  file and the icon. The icon is upstream's 1024×1024 PNG installed into
  hicolor's largest indexed size (512×512), because a 1024×1024 directory is not
  part of the theme index and would be ignored by icon lookup; the main package
  therefore requires `hicolor-icon-theme`, which owns those directories.
  `%install` renames the desktop file after the application ID
  (`moe.launcher.anime-games-launcher`), sets `StartupWMClass`, and fixes the
  unterminated `Categories` list; `%check` validates it.
