---
urlSlug: install-podman-6
locale: en
title: "Install Podman 6: Debian, Ubuntu, Fedora, openSUSE"
description: "Install Podman 6 on Debian 13, Ubuntu 24.04 and 26.04, Fedora, openSUSE Leap or Arch: one command, how to check it, update it and go back."
date: 2026-12-29
project: podman
kind: guide
---

To install Podman 6 on Debian 13 or Ubuntu, run one command from Glyndor's repository, which packages the newest stable Podman. Fedora, openSUSE and Arch have their own line below.

```sh
curl -fsSL https://apt.glyndor.net/install/podman | sudo sh
```

*Versions checked on 29 December 2026.*

## See what your system ships

| System | Distribution's Podman | Glyndor's Podman |
|---|---|---|
| Debian 13 | 5.4.2 | 6.2.1+r9 |
| Ubuntu 24.04 | 4.9.3 | 6.2.1+r9 |
| Ubuntu 26.04 | 5.7.0 | 6.2.1+r9 |
| Fedora 44 | 5.8.11 | 6.2.1+r9 |
| Fedora 45 | 6.2.1 | 6.2.1+r9 |
| openSUSE Leap 16.1 | 5.8.2 | 6.2.1+r9 |
| openSUSE Tumbleweed | 6.2.1 | 6.2.1+r9 |
| Arch Linux | 6.2.1 | 6.2.1+r9 |

`+r9` is Glyndor's packaging revision.

## Decide if it is worth it

Switch if you need Podman 6 and your row shows 4 or 5, for example to run Compose projects with [podup](https://github.com/Glyndor/podup), which needs 6.2.0 or newer.

On Fedora 45, Tumbleweed and Arch you already have 6.2.1, so you gain little. If your version does what you need, keep it: it comes from your distribution, with no extra repository to trust.

One thing to look at first. The new netavark works only with nftables. If your `containers.conf` has `firewall_driver = "iptables"`, containers on a bridge network will stop with `Must provide a valid firewall backend, got iptables`. Delete that line or change it to `nftables`.

## If you already have containers

Going from Podman 4 or 5 to 6 changes things under your containers. According to the [6.0 release notes](https://github.com/containers/podman/releases/tag/v6.0.0), Podman tries to move an old BoltDB database to SQLite when it starts, and support for CNI networking, iptables and cgroups v1 is gone. Look before you change anything:

```sh
podman info --format '{{.Host.DatabaseBackend}}'
podman info --format '{{.Host.NetworkBackend}}'
podman info --format '{{.Host.CgroupsVersion}}'
```

Podman 6 expects `sqlite`, `netavark` and `v2`. `boltdb` is the one it tries to migrate by itself. With `cni` or `v1`, sort that out first.

Then copy the volumes that matter, using your own volume names:

```sh
podman volume ls
podman volume export shop_redis-data -o shop_redis-data.tar
```

## Install on Debian 13 and Ubuntu 24.04 or 26.04

```sh
curl -fsSL https://apt.glyndor.net/install/podman | sudo sh
```

The script adds the Glyndor apt repository, checks the signing key against its published fingerprint and installs the package. If the distribution's Podman is there, it is replaced, and apt removes its `netavark`, `aardvark-dns`, `passt`, `podman-remote` and `golang-github-containers-common` packages, because the new package covers them.

The script needs `curl` and `ca-certificates`. A minimal container has neither, and no `sudo`. As root there, install them first and then run the command without `sudo`:

```sh
apt-get update && apt-get install -y ca-certificates curl
```

Ubuntu 22.04 and Debian 12 are refused: their C library is too old.

## Install on Fedora

```sh
curl -fsSL https://rpm.glyndor.net/install/podman | sudo sh
```

This works on a clean system and on one that already has Fedora's Podman. In the second case the installed Podman is replaced, and `netavark` and `aardvark-dns` are removed because the new package includes them.

The same installer also serves the RHEL family and Amazon Linux; see the [rpm repository](/install#rpm).

## Install on openSUSE Leap 16.1 or Tumbleweed

```sh
curl -fsSL https://rpm.glyndor.net/install/podman | sudo sh
```

It adds a repository called `glyndor`, installs Podman over the distribution's one and removes its `netavark` and `aardvark-dns` packages.

## Install on Arch Linux

```sh
curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podman | sudo sh
```

Keep the `--user-agent` option, or the repository will not answer. Know this before you press Enter: the script runs `pacman -Syu`, so it **upgrades your whole system**, not only Podman. It also adds a `[glyndor]` block to `/etc/pacman.conf` and keeps a copy of the old file. You can read the script and do the same steps by hand from the [pacman repository page](/install#pacman).

## Read the script first, if you like

Piping a script into `sudo sh` asks for trust. You can download it, read it and then run it. On Fedora and openSUSE:

```sh
curl -fsSL https://rpm.glyndor.net/install/podman -o install-podman.sh
less install-podman.sh
sudo sh install-podman.sh
```

Packages are published for Intel/AMD 64-bit and ARM 64-bit on Debian, Ubuntu and the rpm systems, and for `x86_64` only on Arch. For Debian and Ubuntu, the [apt repository page](/install#apt) shows how to check the signing key by hand.

## Check what you have now

```sh
podman --version
```

You should see `podman version 6.2.1`. To see which package it came from, on Debian and Ubuntu:

```sh
apt-cache policy podman
```

On Fedora and openSUSE, look for `glyndor` in the release part of the name:

```sh
rpm -q podman
```

On Arch, expect `6.2.1+r9-1`:

```sh
pacman -Q podman
```

On Arch, `pacman -Q netavark` also answers with the `podman` package, which provides it. That is not a leftover.

## Keep it updated

On Debian and Ubuntu, a normal upgrade brings new versions:

```sh
sudo apt-get update && sudo apt-get upgrade
```

On machines with systemd there is also a daily timer that upgrades only Glyndor's packages. To turn it off:

```sh
sudo systemctl disable --now glyndor-upgrade.timer
```

On Fedora:

```sh
sudo dnf upgrade --refresh podman
```

On openSUSE:

```sh
sudo zypper refresh glyndor
sudo zypper update podman
```

On Arch, `sudo pacman -Syu` covers it.

## Go back to your distribution's Podman

Removing the repository is not enough: the newer package stays installed until you ask for the older one.

### Debian and Ubuntu

```sh
sudo rm /etc/apt/sources.list.d/glyndor.sources /usr/share/keyrings/glyndor.gpg
sudo apt-get update
apt-cache madison podman
```

Then install the exact version that the last command shows. On Ubuntu 26.04:

```sh
sudo apt-get install --allow-downgrades podman=5.7.0+ds2-3build1
```

Without `=version`, apt reports nothing to do and keeps 6.2.1.

### Fedora

```sh
sudo rm /etc/yum.repos.d/glyndor.repo /etc/pki/rpm-gpg/RPM-GPG-KEY-glyndor
sudo dnf distro-sync podman
```

On Fedora 44 this brings back 5.8.11, with its `netavark` and `aardvark-dns`.

### openSUSE Leap

```sh
sudo zypper removerepo glyndor
zypper search -s -x podman
sudo zypper install --oldpackage podman=5.8.2-160100.2.3
sudo rm /etc/zypp/vendors.d/glyndor /etc/pki/rpm-gpg/RPM-GPG-KEY-glyndor
```

Use the version the search shows for the openSUSE repository.

### openSUSE Tumbleweed

```sh
sudo rm /etc/zypp/repos.d/glyndor.repo /etc/zypp/vendors.d/glyndor /etc/pki/rpm-gpg/RPM-GPG-KEY-glyndor
sudo zypper install --allow-downgrade --allow-vendor-change podman netavark aardvark-dns
```

### Arch

First delete the `[glyndor]` block from `/etc/pacman.conf` by hand. The installer left `/etc/pacman.conf.glyndor-backup`, the file as it was before; restore it only if you have changed nothing else since. Then:

```sh
sudo pacman -Sy podman netavark aardvark-dns
sudo pacman -Rns glyndor-keyring
sudo pacman-key -d 4C48E135D4C0454F2399CB3A0707655C657AF921
```

You end up on Arch's own 6.2.1-1.
