# D3S Nagios Plugins change log

All notable changes to D3S Nagios Plugins will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Fixed

### Added

### Changed

* Various CI updates (@dependabot, @vhotspur)


## v3.1.0 - 2026-12-21

### Added

* Plugin API: allow switches via `add_switch()` (@vhotspur)
* `check_os_updates`: add `--maintained-release-is-ok` to not warn on maintained releases (@vhotspur)


## v3.0.0 - 2026-12-18

### Fixed

* Performance data respect Nagios format (Claude driven, @vhotspur reviewed)

### Added

* `check_package_versions` reports versions of kernel, glibc, OpenSSL and other notable packages (Claude driven, @vhotspur reviewed)
* Extra (non-performance) data are reported as long output (Claude driven, @vhotspur reviewed)
* `check_memory`, `check_os_updates`: warning/critical limits in performance data (Claude driven, @vhotspur reviewed)
* `check_systemd_service`: report memory usage in bytes (Claude driven, @vhotspur reviewed)
* `nagios_d3s_status_dat_to_json` reports the times of the last and next check (Claude driven, @vhotspur reviewed)
* `AGENTS.md` with some basic rules (Claude driven, @vhotspur reviewed)

### Changed

* Plugin API: split performance data from extra
  (`add_perf_data()` and `add_extra_data`) (Claude driven, @vhotspur reviewed)


## v2.2.0 - 2026-11-19

### Added

* `nagios_d3s_status_dat_to_json` utility for converting `status.dat` to JSON


## v2.1.0 - 2026-09-22

### Fixed

* Prevent interactive commands from running inside the plugin

### Added

* `check_sssd` for checking SSSD domain status


## v2.0.1 - 2026-08-13

### Fixed

* `os_updates`: correctly print amount of updatable packages


## v2.0.0 - 2026-08-13

### Added

* Add basic unit tests
* Argument processing for plugins
* `os_updates`: support for CentOS
* `os_updates`: parameters for limits
* `os_updates`: set status based on amount of security updates
* CI: run pytest suite

### Changed

* Get Fedora EOL from endoflife.date API
* `os_updates` can trigger earlier (when security updates are available)


## v1.0.4 - 2025-08-01

### Added

* SPEC file for RPM packages
* Add setup.py for backwards compatibility

## v1.0.3 - 2025-08-01

* Testing release

## v1.0.2 - 2025-08-01

* Testing release

## v1.0.1 - 2024-03-20

### Fixed

* Release script (@vhotspur)

## v1.0.0 - 2024-03-20

### Changed

* Packaging setup (@vhotspur)
* Move changelog to a more structured format (@vhotspur)

### Added

* Automated releases (@vhotspur)
