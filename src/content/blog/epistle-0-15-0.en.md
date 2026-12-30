---
urlSlug: epistle-0-15-0
locale: en
title: "epistle 0.15.0"
description: "API key scopes split into management and mail."
date: 2026-11-27
kind: release
project: epistle
---

## Before you update

- Key scopes are now `manage:read`, `manage:write`, `mail:read` and `mail:write`; old keys keep what they reached. `stack update` will refuse a stack still using `read` or `write` from 0.17.0: split them with `epistle api-key set`.
- Rolling back to 0.14.0: keys that 0.14.0 cannot express are refused there until you return to 0.15.0. If 0.14.0 changes the key file meanwhile, make those keys again. A stack that uses a `jmap`, `scim` or `oauth` listener or `[api] surfaces` is not rolled back until you remove them.
- Removing an account with its queue drops the messages that account submitted, not those that only name its address as sender.
- An empty message is refused with `400`.
- JMAP submissions are checked like API sends.
- A submission is refused when the new recipient cap cannot be checked.

## New

New routes cover DNS records, the delivery queue, bans and health checks. JMAP, SCIM and the OAuth grants can listen on their own ports, and credentials are checked again after request bodies arrive.
