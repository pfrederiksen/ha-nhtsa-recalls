# Development

## Layout

```
custom_components/nhtsa_recalls/
  api.py            NHTSA client and payload parsing
  coordinator.py    polling, seeding and new-campaign detection
  config_flow.py    config flow (one entry per vehicle) and options flow
  sensor.py         recall count and latest-date sensors
  event.py          "new recall" event entity
  diagnostics.py    diagnostics download
tests/              synthetic fixtures only; no network access
```

## Set up

The tests run on the Home Assistant test package, which needs a recent Python (3.14 for HA 2026.12).

```bash
python3.14 -m venv .venv-test
.venv-test/bin/pip install -r requirements_ha_latest.txt -r requirements_test.txt
# Reinstall with the constraints of the installed Home Assistant release so transitive
# dependencies such as habluetooth stay on the versions that release pins.
.venv-test/bin/pip install -c "$(.venv-test/bin/python -c 'import pathlib, homeassistant; print(pathlib.Path(homeassistant.__file__).resolve().parent / "package_constraints.txt")')" -r requirements_ha_latest.txt -r requirements_test.txt
```

## Run the checks

```bash
.venv-test/bin/ruff check .
.venv-test/bin/python -m pytest --cov
```

CI runs the same two commands, plus hassfest and HACS validation.

## Test data

Every vehicle and campaign in the tests is invented (`99V…` campaign numbers, an imaginary manufacturer). Do not commit real VINs or personal information. A live smoke test against NHTSA is easy to run by hand with the client in `api.py` but is deliberately not part of the suite.

## Releasing

1. Update `CHANGELOG.md` and the version in `custom_components/nhtsa_recalls/manifest.json`.
2. Tag `vX.Y.Z` and publish a GitHub release; the Marketplace and HACS read releases.
