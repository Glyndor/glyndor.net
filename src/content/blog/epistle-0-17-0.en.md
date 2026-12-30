---
urlSlug: epistle-0-17-0
locale: en
title: "epistle 0.17.0"
description: "See which alias each message came through, and read queue reports in plain language."
date: 2026-12-02
kind: release
project: epistle
---

## Before you update

`POST /api/v1/send` now answers `422` for a request field the server does not know. A client that sends an extra field has to remove it.

## New

A copy delivered through an alias says which alias it used. Queue failure and delay reports are explained in plain language, automatic suppressions expire after 90 days, and `stack update` restarts only the services that mount the host binary.
