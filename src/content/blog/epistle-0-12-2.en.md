---
urlSlug: epistle-0-12-2
locale: en
title: "epistle 0.12.2"
description: "Sign in and tenant boundary gaps closed, plus JMAP Sieve scripts."
date: 2026-10-20
kind: release
project: epistle
---

## Before you update

- Every sign-in method now applies the account rules: disabled accounts are refused, and SCRAM refuses accounts with TOTP.
- Keys confined with `--domain` see only their tenant. If you issued such keys, rotate them.
- Sieve scripts that require an unknown extension keep running but cannot be saved until fixed. Some script names are no longer listed, an account with more than 50 scripts cannot add one, header matching treats runs of blanks as one space, and mail with more than 9,900 header fields is refused.
- IMAP, POP3, ManageSieve and HTTP cap the connections of one client, and close one that has not signed in after 60 seconds. Behind a proxy or NAT, raise the caps with `epistle limits`.

## New

JMAP Sieve scripts, learning from mail you move into and out of Junk, `epistle dns provider check` and default limits. The server removes trust headers a sender brings.
