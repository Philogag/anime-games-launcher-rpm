%global appid            moe.launcher.anime-games-launcher

# The workspace dependency tree is several hundred crates deep; building it with
# full debug info is slow and memory hungry on COPR builders, and produces a
# giant -debuginfo.
%global rustflags_debuginfo 1

Name:           anime-games-launcher
Version:        2.4.0
Release:        1%{?dist}
Summary:        Universal games launcher powered by Luau scripts

License:        GPL-3.0-or-later
# The binary statically links its crate tree; every bundled crate and its
# license files are listed in cargo-vendor.txt, which is shipped as %%license.
URL:            https://github.com/an-anime-team/anime-games-launcher
Source0:        %{url}/archive/v%{version}/%{name}-%{version}.tar.gz

# Both sources below are generated from the upstream tree and its Cargo.lock by
# scripts/srpm-make.sh at SRPM time. They are never committed: the tarball is
# upstream's own archive, the vendor archive and the cargo config are rebuilt
# on every bump, so the committed diff of a version bump stays a few lines.
Source1:        %{name}-vendor-%{version}.tar.xz
Source2:        cargo-config.toml

# Rust build tooling. cargo-rpm-macros is not part of the default buildroot.
BuildRequires:  cargo-rpm-macros >= 25
BuildRequires:  rust
BuildRequires:  cargo

# Native dependencies: the GTK4 / libadwaita frontend (the gtk4 crate enables
# feature v4_18, libadwaita enables v1_7), plus what dependency crates compile
# themselves — aws-lc-sys (rustls' crypto backend) needs CMake and Perl, Luau's
# JIT needs a C++ compiler, and rusqlite/bzip2/zstd build their bundled C
# sources with the plain C compiler.
#
# wayland-devel is needed because rfd enables wayland-backend's client_system
# feature without its dlopen option, so wayland-sys links libwayland-client
# instead of loading it at runtime and its build script runs pkg-config.
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  cmake
BuildRequires:  perl
BuildRequires:  pkgconf-pkg-config
BuildRequires:  gtk4-devel
BuildRequires:  libadwaita-devel
BuildRequires:  glib2-devel
BuildRequires:  wayland-devel
BuildRequires:  desktop-file-utils

# The icon is installed into the hicolor theme, whose subdirectories are owned
# by this package; without it the file would land in an unowned directory.
Requires:       hicolor-icon-theme

# Since 2.3.0 the games sandboxing system shells out to the external bwrap
# binary. Upstream strongly recommends having a sandboxing engine installed, but
# the launcher still runs games without one, so this stays a soft dependency.
Recommends:     bubblewrap

%description
Anime Games Launcher is a fully community powered games launcher. It ships a
packages manager and a Luau scripts runtime that external contributors use to
add games to the launcher.

%package -n anirun
Summary:        CLI utility to run Anime Games Launcher Luau modules

%description -n anirun
Anirun downloads agl-packages packages and runs Luau modules with the launcher's
agl-runtime. Upstream publishes it to simplify developing and debugging Anime
Games Launcher modules; it is not needed to play games.

%prep
%autosetup -n %{name}-%{version} -a1

# The vendor hook replaces crates.io with the vendored sources, but it knows
# nothing about git dependencies pinned in Cargo.lock. Source2 carries the
# exact [source."git+…"] tables printed by `cargo vendor`; upstream currently
# pins none, so the file is empty, but appending it keeps the build correct
# should a dependency start pulling from git.
%cargo_prep -v vendor
cat %{SOURCE2} >> .cargo/config.toml

%build
%cargo_vendor_manifest
# The upstream manifest is a virtual workspace: both binaries are members and
# have to be selected explicitly. The `--` ends the cargo_build macro's own
# option list (-n/-a/-f only), so -p reaches cargo.
%cargo_build -- -p %{name} -p anirun

%install
# The cargo macros link target/release to the profile directory they build into.
install -Dpm 0755 target/release/%{name} %{buildroot}%{_bindir}/%{name}
install -Dpm 0755 target/release/anirun %{buildroot}%{_bindir}/anirun

# hicolor's index lists 512x512 as its largest size, so a 1024x1024 file in a
# 1024x1024 directory would be invisible to icon lookup. Install upstream's
# 1024px PNG in the biggest indexed size instead.
install -Dpm 0644 crates/%{name}/assets/images/icon.png \
    %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/%{appid}.png

# Upstream's desktop file is already named after the binary, but its Categories
# list is not semicolon terminated and it sets no StartupWMClass.
install -Dpm 0644 crates/%{name}/assets/anime-games-launcher.desktop \
    %{buildroot}%{_datadir}/applications/%{appid}.desktop
desktop-file-edit \
    --set-key=Exec --set-value=%{name} \
    --set-key=Icon --set-value=%{appid} \
    --set-key=StartupWMClass --set-value=%{appid} \
    --set-key=Categories --set-value='Game;' \
    %{buildroot}%{_datadir}/applications/%{appid}.desktop

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{appid}.desktop

%files
%doc README.md CHANGELOG.md
%license LICENSE
# Generated by %%cargo_vendor_manifest; also feeds the bundled(crate(...))
# Provides emitted by the Rust dependency generator.
%license cargo-vendor.txt
%{_bindir}/%{name}
%{_datadir}/applications/%{appid}.desktop
%{_datadir}/icons/hicolor/512x512/apps/%{appid}.png

%files -n anirun
%doc crates/anirun/README.md
%license LICENSE
%license cargo-vendor.txt
%{_bindir}/anirun

%changelog
* Sat Jan 02 2027 philogag <[EMAIL_REDACTED]> - 2.4.0-1
- Update to 2.4.0.
* Thu Dec 10 2026 philogag <[EMAIL_REDACTED]> - 2.3.1-1
- Update to 2.3.1.
* Mon Dec 07 2026 philogag <[EMAIL_REDACTED]> - 2.3.0-1
- Update to 2.3.0.

* Tue Dec 01 2026 philogag <[EMAIL_REDACTED]> - 2.2.1-1
- Initial package
