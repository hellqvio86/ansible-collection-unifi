# Changelog

## 0.0.42

### Features
- **`unifi_switch_ports`**: Add new module to manage direct inline `port_overrides` on UniFi switches without `portconf` profiles, supporting merge and `purge` modes, check mode, and per-port `--diff` (contributed by `@rhass` in #59).
- **`unifi_wlan`**: Add UniFi Network 9/10/11 Wi-Fi 7 (`6g` / `wlan_bands`), `mlo_enabled`, `wpa_mode`, WPA3/PMF, DTIM, roaming, and `mcastenhance_enabled` options, make `passphrase` optional on update, send full merged object on `PUT`, and mask sensitive fields in output/diff (contributed by `@rhass` in #58).

### Bug Fixes
- **`unifi_network`**: Preserve `vlan-only` idempotency by omitting `networkgroup` default for `purpose=vlan-only` and preserving integer `vlan` comparisons (contributed by `@rhass` in #60).

## 0.0.41

### Features
- **Transport**: Add `address_family` (`auto`/`ipv4`/`ipv6`), Happy Eyeballs (RFC 8305) dual-stack connection racing, and HTTP Keep-Alive session pooling.

## 0.0.40

### Features
- **`unifi_system_settings`**: Add optional `ips_suppression` parameter (`alerts` with `id`, `category`, `type`, optional `signature`/`tracking`, and `whitelist`) via `PUT /proxy/network/api/s/{site}/set/setting/ips_suppression` with drift detection and check mode.

## 0.0.39

### Features
- **`unifi_network`**: Add optional `ipv6_aliases` parameter (list of IPv6 CIDR strings, e.g. `fd00:60::1/64`) with validation so UniFi gateways can assign stable ULA addresses on VLAN interfaces alongside DHCPv6-PD for cross-VLAN ULA routing.

## 0.0.38

### Features
- **`unifi_network`**: Add optional IPv6 LAN (Prefix Delegation, RA, SLAAC/DHCPv6, RDNSS/DNS) and WAN (DHCPv6-PD, prefix size) parameters with IPv6 DNS validation.
- **`unifi_info`**: Export IPv6 network configuration fields under the `networks` gather subset.

## 0.0.37

### Improvements & New Features
- **`unifi_rsyslog`**: Add optional UniFi OS 5.x SIEM / Syslog Integration support (`siem_enabled`, `include_cef_log`, `network_categories`, `unifi_os_categories`) via `GET /api/system/syslog/settings` and `PATCH /api/system` with drift detection and check mode.
- **`unifi_network`**: Add `dhcp_ntp_enabled`, `dhcp_ntp_1`, `dhcp_ntp_2`, `setting_preference`, and `auto_scale_enabled` options; fix `domain_name` idempotency on UniFi OS 5.x by not setting the unused `dhcpd_domain_name` field.
- **`unifi_info`**: Include live UniFi OS SIEM syslog settings (`rsyslog.siem`) and network DHCP NTP, `domain_name`, `setting_preference`, and `auto_scale_enabled` fields.

## 0.0.36

### Improvements & New Features
- **`unifi_system_settings`**: Add SafeOps and Radio AI configuration blocks (`device_supervision`, `test_and_commit`, `radio_ai`) via `/proxy/network/api/s/{site}/set/setting/{key}` with drift detection and check mode.

## 0.0.35

### Improvements & New Features
- **`unifi_system_settings`**: Add optional `ui_preferences.time_format` (`24h` | `12h`) to manage the authenticated admin's UI clock format via `PUT /proxy/network/api/self` while preserving existing `ui_settings`.
- **`unifi_system_settings`**: Add optional `ips` configuration block (`mode`, `enabled_networks` by name, `enabled_categories`, `advanced_filtering_preference`, `memory_optimized`, `honeypot_enabled`, `endpoint_scanning`, `content_filtering_blocking_page_enabled`) via `PUT /proxy/network/api/s/{site}/set/setting/ips/{_id}`.
- **`unifi_qos_rule`**: New module to manage UniFi v2 QoS / Application Prioritization rules via `/proxy/network/v2/api/site/{site}/qos-rules`, supporting WAN network resolution by name, application ID prioritization, scheduling, and check mode.

## 0.0.34

### Improvements & New Features
- **`unifi_firewall_zone`**: Add optional `networks` parameter (list of UniFi network names) to assign networks/VLANs to firewall zones on creation and update, automatically resolving network names to `network_ids`.
- **`unifi_dhcp_reservation`**: Support pre-creating static DHCP reservations for clients not yet seen by the controller via `POST /proxy/network/api/s/{site}/rest/user`, and make `state=absent` idempotent when the client does not exist.

## 0.0.33

### Bug Fixes
- **`ssl`**: Fix certificate validity window unit tests by generating dynamic relative certificates and adding optional reference timestamp support in `check_cert_dates`.

### CI/CD & Development
- **`ci`**: Enable CI/CD workflow execution on push across all branches.
- **`hooks`**: Add Git pre-push hook (`.githooks/pre-push`, `make hooks`) to automatically run linting and testing prior to `git push`.

### Dependencies
- **`cryptography`**: Bump cryptography dependency requirement to >=50.0.2,<51.0.0.

## 0.0.32

### New Features
- **`unifi_network`**: New module to manage corporate, guest, and Layer-2 VLAN-only networks, subnets, DHCP server options (start/stop ranges, lease time, gateway, DNS overrides), DHCP guarding, mDNS, and IGMP snooping.
- **`unifi_device`**: New module to manage UniFi hardware devices (Access Points, Switches, Gateways): device adoption, naming/alias, LED status override, outdoor mode, management network/VLAN assignment, operational notes, and forget/unmanage.
- **`unifi_login`**: New authentication module to authenticate against a UniFi controller and return reusable session tokens (`session_cookie`, `csrf_token`) and discovered sites (`sites`), eliminating redundant login handshakes across multi-task playbooks.
- **`integration_testing`**: High-fidelity in-memory stateful mock UniFi controller (`tests/integration/mock_server.py`) and comprehensive integration test suite (`tests/integration/test_modules_integration.py`) covering all 20 modules for create, update, delete, idempotency, and check mode.
- **`examples`**: Added runnable playbooks for network & device provisioning (`examples/network_and_devices.yml`) and firewall policies (`examples/firewall_and_security.yml`).

### Improvements & Documentation
- **`documentation`**: Full module documentation generated for all 20 modules in `docs/modules/` with automated CI verification.
- **`readme`**: Expanded README with structured module catalog (20 modules), explicit authentication precedence (`api_key` > `unifi_session_cookie` > user/pass), security hardening notes, and onboarding state dump schema.
- **`attribution`**: Updated author and copyright attribution across all collection modules to **Olof Hellqvist (@hellqvio86)** under MIT license.

## 0.0.31

### Bug Fixes
- **`unifi_nat_rule`**: Align NAT rule API payload and endpoint with UniFi Network v2 Policy Engine (`/proxy/network/v2/api/site/{site}/nat`), using `description`, `source_filter`, `destination_filter`, `out_interface`, `setting_preference: manual`, and `protocol: ALL`.
- **`unifi_ssh_key`**: Add support for UniFi Network controller management settings endpoint (`/proxy/network/api/s/{site}/set/setting/mgmt`), parsing public keys and managing `x_ssh_keys` while preserving legacy `/api/users/self` fallback. Resolves HTTP 405 Method Not Allowed on UniFi OS 4.x / Network 10.6+.
- **`unifi_user_certificate`**: Add standard library fallback (`base64` and `hashlib`) for computing X.509 SHA-1 fingerprints when external `cryptography` library is absent in the execution environment.

## 0.0.30

### Bug Fixes
- **`unifi_firewall_zone`**: Remove `type` and `description` from the API payload (UniFi v2 firewall zone DTO does not recognize `type` or `description`, causing HTTP 400 `Unrecognized field "type"`). Keep zone matching idempotent and support in-place renaming via `id`.
- **`unifi_api`**: Prioritize `SESSION` authentication over `USER_PASS` in `UnifiAuth.auth_mode` when `session_cookie` is present. This prevents repeated `/api/auth/login` calls on every loop iteration, resolving HTTP 429 login rate limiting on controllers.

## 0.0.29

### Bug Fixes
- **`unifi_firewall_zone`**: Wire `type` and `description` parameters into the desired payload and implement drift detection with in-place `PUT` updates via `resource_has_drift`.
- **`unifi_firewall_policy`**: Refactor idempotency comparison to use the shared `resource_has_drift` and `canonical_compare` helpers, supporting int/string coercion (e.g. `index`) and boolean string coercion.

### CI/CD
- **`ci`**: Add dedicated `sanity` job to `.github/workflows/ci.yml` running `make sanity` (`ansible-test sanity`).

## 0.0.28

### Security Fixes
- **`unifi_info`**: Strictly allowlist safe device fields to prevent sensitive device configuration and credential leakage.
- **`security_docs`**: Add formal vulnerability reporting process (`SECURITY.md`) and contribution guidelines (`CONTRIBUTING.md`).

### New Features & Refactoring
- **`ansible-test sanity`**: Integrate full 34-suite `ansible-test sanity` validation (including `validate-modules`, `pep8`, `pylint`, `shebang`, `yamllint`) into `make lint` and CI via `scripts/run_sanity.sh`.
- **`documentation`**: Complete `EXAMPLES` and `RETURN` blocks across all 17 modules and implement automated documentation generation (`scripts/generate_docs.py`) with `--check` CI enforcement.
- **`version_sync`**: Enforce version synchronization between `galaxy.yml` and `README.md` with automated test and CI check (`scripts/check_version_sync.py`).
- **`testing`**: Add mock HTTP integration test suite (`tests/integration/test_transport_integration.py`) verifying authentication cookie extraction, 401 token refresh, 429 retry backoff, and 503 error handling.
- **`code_quality`**: Enforce 120-character line limit in Ruff, eliminate PyLint naming warnings, and align module argument specs with Ansible collection standards.

## 0.0.27

### Security Fixes
- **`defaults`**: Enforce `validate_certs: true` by default across all modules and `UnifiAPI`, with warnings on explicit insecure opt-out.
- **`unifi_api`**: Add API token authentication support (`api_key` parameter and `UNIFI_API_KEY`/`UNIFI_API_TOKEN` environment variables).
- **`unifi_api`**: Strictly sanitize error payloads to redact secrets, tokens, passphrases, and private key content from error messages and play output.
- **`unifi_user_certificate`**: Eliminate broad prefix matching to prevent accidental deletion of similarly named certificates.
- **`unifi_ssl`**: Add pre-flight X.509 certificate and private key pairing validation, enforce safe filesystem permissions (`0o600`), and use atomic SFTP replacement.

### New Features & Refactoring
- **`unifi_api`**: Redesign shared API client into modular internal abstractions: `UnifiTransport`, `UnifiAuth`, `UnifiEndpoints`, and `UnifiAPI`.
- **`unifi_api`**: Add host lock acquisition timeouts (30s) and smooth inter-request rate limiting (50ms) to protect UniFi controller hardware from overload.
- **`unifi_api`**: Add retry backoff with jitter and respect controller `Retry-After` headers.
- **`unifi_api`**: Protect non-idempotent `POST` mutations from blind retries on 5xx errors to prevent duplicate resource creation.
- **`unifi_api`**: Add configurable request `timeout` parameter and `UNIFI_TIMEOUT` environment variable (default 30s).
- **`compatibility`**: Add `UnifiCompatibility` layer with semantic version detection and actionable incompatibility errors.
- **`diff_mode`**: Support Ansible diff mode (`--diff`) with recursive secret masking across all resource modules.
- **`check_mode`**: Enforce zero-mutation check mode guarantee at the API client level.
- **`resource_identity`**: Add deterministic resource lookup via `find_resource` with ambiguity errors on duplicate names.

## 0.0.26

### Bug Fixes
- **`unifi_firewall_policy`**: Add `match_opposite_ports` configuration support and drift detection in `source` and `destination` specifications.

## 0.0.25

### Security Fixes
- **`unifi_api`**: Implement secure host-scoped rate-limit locking (`/tmp/ansible_unifi_{sha256(host)[:12]}.lock` with `0o600` permissions) to protect against concurrent login 429 rate limits without world-writable symlink vulnerabilities or cross-controller lock starvation.
- **`unifi_ssl_config`**: Validate PEM certificates and private keys before touching filesystem or restarting `unifi-core`, and perform atomic SFTP temporary-file writes before rename.

### Bug Fixes
- **`unifi_api`**: Clean `Cookie` request headers to send only RFC 6265 compliant `name=value` pairs rather than raw `Set-Cookie` directives.
- **`unifi_ssh_key`**: Support `state: absent`, default `keys` to `[]`, and guarantee deterministic SSH key ordering.
- **`unifi_firewall_policy`**: Fail fast with clear error message when top-level `name` is omitted in single-policy mode, and add drift checks for `match_ip_sec`, `match_opposite_protocol`, `icmp_typename`, `icmp_v6_typename`, and `schedule`.
- **`unifi_ssl_config`**: Support independent certificate or private key updates without `None` write errors.

## 0.0.24

### Security Fixes
- **`defaults`**: Default `validate_certs` to `true` across all modules and `UnifiAPI`, and add `ca_path` support for custom CA bundles.
- **`unifi_info`**: Redact Wi-Fi passphrases (`x_passphrase` / `passphrase`) from module output to prevent accidental secret leakage.
- **`unifi_api`**: Remove global `/tmp/ansible_unifi_api.lock` file and Unix `fcntl` locking to avoid cross-controller lock starvation and predictable temp-file security risks.

### Bug Fixes
- **`unifi_user_certificate`**: Match certificates using exact name or `{name}-{fingerprint}` to prevent broad prefix matching from deleting unrelated certificates.
- **`unifi_switch_profile_assignment`**: Add `state: absent` support in fallback direct port overrides mode.
- **`resource_matching`**: Add ambiguity checks across all modules to fail explicitly when multiple resources share the same name rather than silently mutating the first match.
- **`packaging`**: Include `requirements.txt` with upper-bounded dependency versions in Ansible Galaxy collection builds, and add `unifi_nat_rule` to `action_groups.unifi`.

## 0.0.23

### Bug Fixes
- **`unifi_firewall_policy`**: Add `ip_version` option and automatically map `protocol: icmp` to `ip_version: IPV4` and `protocol: icmpv6` to `ip_version: IPV6` to prevent API errors (`FirewallPolicyProtocolUnsupportedOnIpVersion`).

## 0.0.22

## New feature
- **snat support**

## 0.0.21

### New Features
- **`unifi_firewall_policy`**: Add support for `connection_state_type`, `connection_states`, and `create_allow_respond` options to configure stateful connection tracking.

## 0.0.20

### Bug Fixes
- **`meta`**: Define `action_groups.unifi` in `meta/runtime.yml` to support `module_defaults` group resolution.

## 0.0.19

### Bug Fixes
- **`sec`**: Resolve CodeQL weak hash alert on sensitive data by using cryptography x509 fingerprinting.
- **`ci`**: Fix draft release creation notes formatting with python script to avoid bash evaluation bugs.

### Other Changes
- Automate changelog generation and update version to 0.0.18.
## 0.0.18

### New Features
- **`unifi_user_certificate`**: Match certs by fingerprint and use unique names for new uploads to prevent duplicates.

### Dependencies
- **`deps`**: Update cryptography requirement from >=48.0.1 to >=49.0.0.
- **`deps`**: Update cryptography requirement from >=48.0.0 to >=48.0.1.

### Test Coverage
- Update unifi_user_certificate unit tests for fingerprint matching.

### CI/CD
- Dynamically extract current version notes from CHANGELOG.md for draft release.

### Other Changes
- Sort imports, update manifest, and add unit test updates.
## 0.0.16

### Bug Fixes
- **`unifi_firewall_zone`**: Skip `PUT` requests on zone update as the endpoint does not support them (resulting in 500 errors). Exclude unsupported `type` parameter from the `POST` creation payload, and include the mandatory empty `network_ids` list.
- **`unifi_api`**: Extended `fetch_url` timeout to 30 seconds to prevent timeouts during large controller state requests.
- **Test Suite**: Updated firewall zone unit tests to align with the payload structure and skip zone update PUT calls.

## 0.0.15

### Bug Fixes
- **`unifi_firewall_zone`**: Restrict PUT request payload to `name` and `description` to prevent API errors on update.
- **`unifi_port_profile`**: Updated to support the modern UniFi controller API by utilizing `tagged_vlan_mgmt="custom"`, `forward="customize"`, and calculating `excluded_networkconf_ids` from networks.
- **`unifi_switch_profile_assignment`**: Automatically clean up conflicting network configuration keys in port overrides.
- **`unifi_wlan`**: Added `band` configuration parameter (`both`, `2g`, `5g`) and clone existing `ap_group_ids` when creating new WLANs.
- **Test Suite**: Fixed and enhanced unit tests for `unifi_port_profile` and `unifi_wlan` modules using pytest.

## 0.0.14

### Bug Fixes
- **Port Overrides**: Fix PoE mode preservation for port overrides.
- **`unifi_switch_profile`**: Handle unsupported switch profile API configurations gracefully.
- **Test Suite**: Added additional unit tests.

## 0.0.13

### Improvements
- **`unifi_api`**: Serialize UniFi API requests using file locks (`/tmp/ansible_unifi_api.lock`) to prevent HTTP 429 rate limits during concurrent execution.

## 0.0.12

### Bug Fixes
- **`unifi_info`**: Added devices endpoint compatibility fallback from `/rest/device` to `/stat/device` when controllers return `404` on the REST path.

## 0.0.11

### Improvements
- **`unifi_info`**: Fail fast on API request errors instead of silently returning partial subset data.
- **`unifi_api`**: Added retry/backoff handling for `429` and session refresh/relogin retry flow for `401`/`403`.
- **`unifi_dhcp_reservation`**: Added explicit failure on network fetch errors and normalized `before`/`after`/`diff` return fields.
- **Onboarding**: Added bundled `playbooks/unifi_dump_all.yml` and aligned docs to use shipped playbook path.
- **Licensing**: Standardized module headers to MIT to match collection metadata.

## 0.0.10

### Bug Fixes
- **`unifi_firewall_group`**: Fixed `TypeError` crash when `group_members` is `None` (state=absent).
- **`unifi_ssl_config`**: Fixed `AttributeError` crash when `cert_content` or `key_content` is `None`.
- **`unifi_switch_profile`**: Replaced no-op stub with full CRUD implementation (create, update, delete switch profiles).

### Improvements
- **`unifi_info`**: Added unit test coverage for `system_settings` and `port_forward` subsets.
- **Test Coverage**: Added 6 new test files covering previously untested modules: `unifi_wlan`, `unifi_info`, `unifi_rsyslog`, `unifi_firewall_zone`, `unifi_firewall_group`, `unifi_user_certificate`.
- **Docs**: Fixed inaccurate `required: true` annotations for `host`/`username`/`password` in `unifi_wlan` and `unifi_switch_profile_assignment`.

## 0.0.9

### New Modules
- `unifi_port_forward`: Manage port forwarding rules.

### Improvements
- **`unifi_info`**: Added `port_forward` gather subset that exports port forwarding rules.

## 0.0.8

### New Modules
- `unifi_system_settings`: Configure system-wide NTP servers, timezone, and management settings (LED, SSH).

### Improvements
- **`unifi_info`**: Added `system_settings` gather subset that exports NTP, timezone, and management (LED, SSH) settings.

## 0.0.7

### New Modules
- `unifi_dhcp_server`: Configure DHCP server settings (range, lease time, DNS, gateway) per network.

### Improvements
- **`unifi_info`**: Added `networks` gather subset that exports DHCP configuration (enabled, range, lease, DNS, gateway, domain) per network.

## 0.0.6

### New Features
- **Session Reuse**: All modules now accept `unifi_session_cookie` and `unifi_csrf_token` parameters to reuse an existing authentication session, avoiding UniFi rate limits (HTTP 429) when running loops over many items.
- **Role Login Task**: Added `login.yml` that authenticates once and shares the session across all subsequent module calls in the playbook.
- **`unifi_info` Subnet Fallback**: DHCP reservations without an explicit `network_id` are now resolved by matching `fixed_ip` against network subnets.

### Improvements
- **Modules**: Added `unifi_session_cookie`/`unifi_csrf_token` params to all 11 API-based modules.

## 0.0.5

### New Modules
- `unifi_rsyslog`: Configure remote syslog (Activity Logging) settings.
- `unifi_info`: Gather comprehensive infrastructure state (WiFi networks, firewall groups, zones, policies, switch profiles, and more).

### Improvements
- **Security**: Fixed SSH host key verification in `unifi_ssl_config` and `unifi_user_certificate` to reject unknown hosts (previously accepted all).
- **Documentation**: Added full per-module reference docs under `docs/modules/` for all 11 modules.
- **Documentation**: Added `docs/authentication.md` guide and restructured README with clear examples.
- **Packaging**: Added `Makefile` with `build`, `publish`, `test`, `lint`, and `format` targets.
- **Packaging**: Configured `build_ignore` in `galaxy.yml` to produce a lean distribution artifact.
- **Release Automation**: Added CI/CD workflow that creates a draft GitHub release on version bump and publishes to Ansible Galaxy when the release is published.
- **Dependencies**: Bumped `paramiko>=5.0.0` and `cryptography>=48.0.0`.
- **Linting**: All modules now pass `ruff` and `ansible-lint` with zero errors.
- **Testing**: Fixed unit test assertions for `unifi_firewall_policy` and `unifi_switch_profile_assignment` to match updated module return structures.
- **Governance**: Added `agents.md` documenting development standards and restrictions.

## 0.0.3

- Added `unifi_wlan` for WiFi network management.
- Added `unifi_firewall_group` for IP and Port group management.
- Added `unifi_firewall_zone` (v2 API) for network segmentation.
- Refactored `UnifiAPI` utility for improved robustness and consistent response handling.
- Unified response parsing across all modules using `as_list()` helper.

## 0.0.2

- Added switch profile management (`unifi_switch_profile`)
- Added switch profile assignment (`unifi_switch_profile_assignment`)
- Added port profile management (`unifi_port_profile`)

## 0.0.1

- Initial release
- Modern firewall policy management (v2 API)
- Persistent SSH key management
- SSH-modulated SSL certificate deployment
