---
urlSlug: epistle-0-18-0
locale: en
title: "epistle 0.18.0"
description: "Every account and tenant gets an identifier that stays with it."
date: 2026-12-04
kind: release
project: epistle
---

## Before you update

- JMAP and SCIM now name accounts by UUID, so clients that stored the old value read it again. IMAP announces a UUID as `MAILBOXID`.
- Access tokens issued before stop working at first start: sign in again.
- Application passwords, masked addresses and API keys of an account whose identifier is replaced stay invalid and must be issued again.
- To go back to 0.17.0, first run `epistle alias rules clear`. The rollback is refused once the evidence chain holds acceptances 0.17.0 cannot read.

## New

A reused account name no longer inherits what the earlier holder left. Allow and deny lists limit who may write to an account and whom it may write to, and names with traces on disk are refused.
