# Changelog

## 0.1.3

- Announce a campaign that is first found by the refresh during setup, for example one published while Home Assistant was stopped or restarting.
- Trigger the new recall event entity for that campaign when the entity is added.
- Fire the `nhtsa_recalls_new_recall` bus event only once Home Assistant has started, so automations are listening.

## 0.1.2

- Add manifest categories and connectivity.
- Document installation through the Home Assistant Marketplace.

## 0.1.1

- Add local brand icons for HACS validation.
- Update CI actions and test dependencies.

## 0.1.0

First release.

- Config flow: one config entry per vehicle (make, model, model year).
- Options flow: polling interval (1 to 168 hours, default 12).
- Recall campaigns sensor (numeric, long-term statistics) with campaign details as attributes.
- Latest recall reported date sensor.
- New recall event entity and `nhtsa_recalls_new_recall` bus event, with a persisted seen list so restarts and fresh installs do not repeat announcements.
- Diagnostics.
