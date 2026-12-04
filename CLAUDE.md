This file provides guidance to coding agent when working with code in this repository.

## Project Overview

Ansible role for installing and configuring Redis on Linux systems. Supports two installation methods:
- **Package installation** (default): Installs from OS package repositories
- **Source installation**: Compiles Redis from source with optional TLS support

Supports Ubuntu (22.04, 24.04), Rocky Linux (8, 9), and RHEL (8, 9).

Ansible is pinned to 9.x (ansible-core 2.16) in `pyproject.toml` to support EL8 distros, which ship with Python 3.6. All distros use the same test command.

On EL8, the default `redis` package is Redis 5, which has no TLS support. When `redis_tls_enabled` is true, the package install enables the `redis:6` AppStream module stream first, so the `redis` package resolves to Redis 6.2.

## Testing Commands

Run molecule tests (uses uv for dependency management):
```bash
uv run molecule test                          # package installation (default scenario)
uv run molecule test -s install-from-source   # source installation scenario
uv run molecule test -s tls                   # package installation with TLS
uv run molecule test -s logrotate-disabled    # package and source installation without log rotation
```

The `default` and `install-from-source` scenarios also run `molecule/shared/test_logrotate.py`.

Run tests with specific OS/version:
```bash
MOLECULE_DISTRO=rockylinux9 MOLECULE_REDIS_VERSION=8.0.4 uv run molecule test
```

Environment variables:
- `MOLECULE_DISTRO`: Target OS container (ubuntu2204, ubuntu2404, rockylinux8, rockylinux9, rhel8, rhel9)
- `MOLECULE_REDIS_VERSION`: Redis version to install (default: 7.0.15)
- `MOLECULE_ANSIBLE_VERBOSITY`: 0-3 for ansible output verbosity

Run ansible-lint:
```bash
uv run ansible-lint
```

## Role Architecture

**Entry point**: `tasks/main.yml` orchestrates:
1. `preflight.yml` - OS detection, variable validation
2. `install-source.yml` or `install-package.yml` - based on `redis_install_from_source`
3. `tls_upload.yml` - uploads TLS files from the control machine (when a `redis_tls_*_src` variable is set)
4. `tls_verify.yml` - fails if the Redis user cannot read a TLS file (when `redis_tls_enabled` is true)
5. `configure.yml` - generates config, starts service
6. `logrotate.yml` - installs logrotate and the rule for `redis_logfile` in `/etc/logrotate.d/<redis_service_name>`, which replaces the package's own rule (when `redis_logrotate_enabled` is true, on every play)

**Key variables** (in `defaults/main.yml`):
- `redis_install_from_source`: true/false for installation method
- `redis_force_install`: reinstall even if Redis exists
- `redis_version`: version to compile from source
- `redis_tls_enabled`: serve TLS instead of plain TCP; a source install is compiled with TLS support (requires OpenSSL dev libs). `redis_make_tls` is the deprecated old name
- `redis_logrotate_enabled`, `redis_logrotate_frequency`, `redis_logrotate_rotate`: log rotation for `redis_logfile`

**OS-specific variables**: `vars/Debian.yml`, `vars/RedHat.yml` define package names and dependencies

**Checksums**: `vars/main.yml` contains SHA1/SHA256 checksums for Redis versions (required for source installs)

**Templates**:
- `templates/redis.conf.j2` - Redis configuration
- `templates/redis-server.service.j2` - systemd service unit
- `templates/logrotate.j2` - logrotate rule

## Adding New Redis Versions

When adding support for a new Redis version:
1. Get the checksum from https://github.com/antirez/redis-hashes
2. Add entry to `redis_checksums` in `vars/main.yml`
3. Add version to CI matrix in `.github/workflows/ci.yml`
