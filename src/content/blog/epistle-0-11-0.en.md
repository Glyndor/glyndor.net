---
urlSlug: epistle-0-11-0
locale: en
title: "epistle 0.11.0"
description: "One sending path for API and JMAP, safe upgrades and a hardened stack."
date: 2026-10-13
kind: release
project: epistle
---

## Before you update

Namecheap now needs `[dns] client_ip`. PostgreSQL 18 is the minimum; `epistle db upgrade` moves it. Submissions with a `From` the account does not own are refused, and HTTP routes and JMAP enforce key scopes and account state.

## New

JMAP incremental sync and push, upgrades with rollback, a hardened container stack, a consistent `epistle <resource> <action>` CLI with `--json`, and many mail protocol and DNS provider fixes.
