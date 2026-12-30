---
urlSlug: epistle-0-19-0
locale: en
title: "epistle 0.19.0"
description: "Narrows what management keys, OAuth tokens and sessions reach, and fixes mail handling; some settings need a check before updating."
date: 2026-12-25
kind: release
ownPage: true
project: epistle
---

epistle is a mail server for your own domains, in one statically linked binary. It runs SMTP, IMAP, POP3 and JMAP, and it has no web interface: you drive it from its CLI and its API. The supported setup runs it as a container on rootless Podman, and podup runs that container.

## What 0.19.0 brings

This release narrows what management keys, OAuth tokens and sessions can reach, and fixes mail handling.

Security:

- A key holds only the scopes it was given, and a key made by another key is never wider than its maker.
- An account named in `[api] admins` is created, deleted, re-addressed or changed only by an unrestricted key. A domain-confined key cannot change a suspended account's password, display name or TOTP, nor resume, re-address or delete it.
- A revoked token opens neither IMAP nor SMTP AUTH.
- Submission removes the `Return-Path`, `Delivered-To`, `Received-SPF` and `X-Spam-*` fields a client wrote.

Mail:

- Mail failing DMARC under `p=quarantine` is filed in Junk instead of refused.
- Outbound delivery fails 8-bit content permanently, before any data is sent, when the remote server does not offer `8BITMIME`.
- IMAP and JMAP previews are built from decoded text, and Sieve `header` tests compare the decoded value.

## Before you update

These changes apply only to some deployments:

- An identity provider on a private, loopback or other non-global address stops the server from starting, unless `allow_private_jwks = true` is set in `[oauth]`. This applies when keys come from a `discovery_url`, because they are fetched at start-up. Set the option first if the provider is on such an address.
- Automation that manages an administrator or suspended account with a domain-confined key gets `403`. Use an unrestricted key for those accounts.
- OAuth clients need the mail scopes to open IMAP, and `send` for SMTP AUTH.
- `account forward add` refuses a domain with no SRS secret. Set `srs_secret`, or add a `[[srs_domain]]` entry for that domain.
- Direct delivery connects only to global addresses of a recipient's mail exchanger. An internal exchanger reached through your own DNS must be named as a relay.
- The `[otel]` section no longer exports traces, and `serve` warns that it is ignored.
- A key that opens both management and mail is flagged by `epistle status`, and 0.20.0 refuses a stack that still has one. Split it with `epistle api-key set LABEL --scope manage:read --scope manage:write`, and with the two `mail:` scopes for the mail half.
- Mail failing DMARC under `p=quarantine` is not forwarded, answered or run through Sieve.

No configuration key is added or removed. Retention rules and blob partitions gain an account identifier at the next start, and no blob moves.

Going back to 0.18.1 after this release has run has two effects. 0.18.1 drops the identifier from a retention rule when it next saves the policy, and deleting an account name removes its whole partition, marker included.

## How to update

New servers install with:

```sh
curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh
```

On an existing Debian or Ubuntu server, `apt upgrade` keeps epistle current. The rpm package runs no install script, so after installing or upgrading it, run `sudo /usr/lib/epistle/setup`.