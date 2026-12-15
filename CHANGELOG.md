# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## v0.3.0 (2026-12-15)

### Feat

- set up a rig PC with one command

## v0.2.0 (2026-12-15)

### Feat

- report carried metadata and its schema generation
- read machine paths from a per-machine config and confirm positional pushes
- detect the rig from the MPE computer registry
- add rig registry, discovery, preflight, and operator CLI

### Fix

- read Rig 323 behavior recordings as side-by-side modality folders
- look up the session under the profile's platform
- read carried metadata from the session's metadata-dir
- stage Rig 323 sessions in the transfer service's upload folder
- take the rendezvous window from the rig profile

### Refactor

- leave unknown profile fields to the builder
- move recordings only, generating no metadata
