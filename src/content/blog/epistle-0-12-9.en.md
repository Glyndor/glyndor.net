---
urlSlug: epistle-0-12-9
locale: en
title: "epistle 0.12.9"
description: "Per account send and receive switches and roles for each domain."
date: 2026-11-13
kind: release
project: epistle
---

## Before you update

Key and answers files that others can read are refused: make them `0600`. An API key that lacks the scope of a route now gets `403` instead of `401`.

## New

Switches for sending and receiving, a role per domain (`full`, `send-only` or `receive-only`), a wider `dns lockdown`, `--no-restart` with `epistle stack apply`, and limits on what IMAP, WebDAV, the API and remote servers can consume.
