# hellqvio86.unifi.unifi_rsyslog

Manage UniFi Remote Syslog (rsyslogd) settings

## Description
Configure Remote Syslog (rsyslogd) settings in a UniFi controller.

Optionally configure UniFi OS 5.x SIEM / Syslog Integration via `/api/system/syslog/settings` and `PATCH /api/system`.

## Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `host` | str | No |  | The host of the UniFi controller. |
| `username` | str | No |  | UniFi controller username. |
| `password` | str | No |  | UniFi controller password. |
| `site` | str | No | `default` | UniFi site name. |
| `validate_certs` | bool | No | `True` | Verify SSL certificates. |
| `api_key` | str | No |  | Token for direct API authentication (UniFi OS 3.x+ / Network 8.x+). Preferred over username/password. Can also be set via the `UNIFI_API_KEY` or `UNIFI_API_TOKEN` environment variables. |
| `ca_path` | path | No |  | Path to CA bundle file for TLS verification. |
| `unifi_session_cookie` | str | No |  | Pre-authenticated session cookie string. |
| `unifi_csrf_token` | str | No |  | Pre-authenticated CSRF token. |
| `enabled` | bool | No | `True` | Whether remote syslog is enabled. |
| `ip` | str | No |  | IP address of the syslog server. |
| `port` | int | No | `10516` | Port of the syslog server. |
| `log_all_contents` | bool | No | `True` | Whether to log all contents. |
| `debug` | bool | No | `False` | Whether to enable debug logging. |
| `netconsole_enabled` | bool | No | `False` | Whether to enable netconsole. |
| `siem_enabled` | bool | No |  | Whether to enable UniFi OS SIEM / Syslog Integration (`mode=external` vs `mode=internal`) via `/api/system/syslog/settings` and `PATCH /api/system`. When omitted, the UniFi OS SIEM endpoint is not queried or modified. |
| `include_cef_log` | bool | No | `True` | Whether to include CEF-formatted logs in UniFi OS SIEM syslog forwarding. Only used when `siem_enabled=true`. |
| `network_categories` | list | No |  | Explicit list of UniFi Network log categories to enable under `runnableSettings.network`. When omitted and `log_all_contents=true`, all existing controller categories are enabled. |
| `unifi_os_categories` | list | No |  | Explicit list of UniFi OS log categories to enable under `runnableSettings.unifiOS`. When omitted and `log_all_contents=true`, all existing controller categories are enabled. |

## Examples

```yaml
- name: Configure activity logging and UniFi OS SIEM syslog
  hellqvio86.unifi.unifi_rsyslog:
    ip: "192.0.2.50"
    port: 10516
    enabled: true
    siem_enabled: true
    include_cef_log: true
```

## Return Values

| Return Value | Type | Returned | Description |
|--------------|------|----------|-------------|
| `setting` | dict | always | Current legacy rsyslogd configuration. |
| `siem` | dict | when siem_enabled is specified | Current UniFi OS SIEM syslog configuration (when `siem_enabled` is set). |
