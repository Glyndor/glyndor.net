---
urlSlug: epistle-0-19-2
locale: en
title: "epistle 0.19.2"
description: "Sessions end when credentials change, and removals archive mail under retention first."
date: 2026-12-28
kind: release
project: epistle
---

## Before you update

- A password, second factor or app password change, or a suspension, now ends every session opened with the old credential, so clients sign in again. API keys do not change, and LDAP password changes are not seen.
- An `[antispam_llm]` endpoint must be `https` or loopback `http`; private network `http` needs `allow_private_endpoint = true`. The next minor release will not start otherwise.
- With retention set, a failed archive stops the removal.

## New

`epistle account sign-out NAME` ends the sessions kept by the server. The DNSBL URL screen reads decoded text parts. Security fixes: old sessions and tokens no longer stay valid, and the classifier no longer sends its key over plain `http` to any address.
