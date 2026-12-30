---
urlSlug: podup-8-2-0
locale: en
title: "podup 8.2.0"
description: "New x-podup-ingress: a filter container in front of a service."
date: 2026-12-28
kind: release
project: podup
---

## Before you update

The networks `egress-in-<service>` and `egress-out-<service>` belong to podup. A container that names one of them, or shares the network namespace of an egress proxy, is now refused: remove that network name from your file.

## New

`x-podup-ingress` puts a filter in front of a service and forwards only the requests its policy allows; packs choose the rules. Autostart no longer touches another project's old update timer, and two Windows errors now say what went wrong.
