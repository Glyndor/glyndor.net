---
urlSlug: epistle-0-8-0
locale: en
title: "epistle 0.8.0"
description: "S3 blob storage, tenant limits and protections that become mandatory."
date: 2026-09-03
kind: release
project: epistle
---

## Before you update

- A database over TCP must use `sslmode=require` or stronger.
- Every served domain needs `postmaster@`.
- Forwarding needs `srs_secret`.
- DKIM rotation is mandatory with `[dns]`, and `rotate_days` is no longer a setting.
- PostgreSQL older than 14 is refused.
- Domains are normalised to lowercase A-labels, and confusable names are refused.

## New

A pluggable blob backend with S3, per tenant limits, per domain submission rate limits and a package that creates its own isolated user. A full disk now refuses mail with `452` instead of losing it.
