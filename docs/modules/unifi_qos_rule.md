# hellqvio86.unifi.unifi_qos_rule

Manage UniFi v2 QoS / Application Prioritization rules

## Description
Create, update, or remove QoS rules (such as application prioritization or bandwidth limits) on a UniFi Network controller.

Uses the UniFi Network v2 API endpoint `/proxy/network/v2/api/site/{site}/qos-rules`.

## Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `host` | str | No |  | The host or IP address of the UniFi controller. |
| `username` | str | No |  | UniFi controller username. |
| `password` | str | No |  | UniFi controller password. |
| `site` | str | No | `default` | UniFi site name. |
| `validate_certs` | bool | No | `True` | Verify SSL certificates. |
| `api_key` | str | No |  | Token for direct API authentication (UniFi OS 3.x+ / Network 8.x+). Preferred over username/password. |
| `ca_path` | path | No |  | Path to CA bundle file for TLS verification. |
| `unifi_session_cookie` | str | No |  | Pre-authenticated session cookie string. |
| `unifi_csrf_token` | str | No |  | Pre-authenticated CSRF token. |
| `state` | str | No | `present` | Whether the QoS rule should be present or absent. Choices: `present`, `absent`. |
| `id` | str | No |  | Explicit QoS rule ID for targeting or renaming. |
| `name` | str | Yes |  | Name of the QoS rule. |
| `enabled` | bool | No | `True` | Whether the QoS rule is enabled. |
| `wan_network` | str | No |  | Name of the WAN or VPN network (e.g. `Internet 1`) to apply the QoS rule to. Automatically resolved to its UniFi network ID via `rest/networkconf`. |
| `wan_or_vpn_network` | str | No |  | Explicit UniFi WAN/VPN network ID. Overrides `wan_network` if both are provided. |
| `objective` | str | No | `PRIORITIZE` | QoS objective (e.g. `PRIORITIZE` or `LIMIT`). Choices: `PRIORITIZE`, `LIMIT`. |
| `download_burst` | str | No | `OFF` | Download burst mode. Choices: `OFF`, `ON`. |
| `upload_burst` | str | No | `OFF` | Upload burst mode. Choices: `OFF`, `ON`. |
| `source` | dict | No | `{'matching_target': 'ANY', 'port_matching_type': 'ANY'}` | Source traffic matcher dictionary (e.g. `matching_target=ANY`). |
| `destination` | dict | No |  | Destination traffic matcher dictionary (e.g. `matching_target=APP` with `app_ids`). |
| `schedule` | dict | No | `{'mode': 'ALWAYS'}` | Schedule configuration dictionary (e.g. `mode=ALWAYS`). |

## Examples

```yaml
- name: Prioritize critical video conferencing apps on primary WAN
  hellqvio86.unifi.unifi_qos_rule:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    name: "Critical Apps Prioritization"
    enabled: true
    wan_network: "Internet 1"
    objective: "PRIORITIZE"
    download_burst: "OFF"
    upload_burst: "OFF"
    source:
      matching_target: "ANY"
      port_matching_type: "ANY"
    destination:
      matching_target: "APP"
      port_matching_type: "ANY"
      app_ids: [393220, 393245, 393253]
    schedule:
      mode: "ALWAYS"
    state: present
```

## Return Values

| Return Value | Type | Returned | Description |
|--------------|------|----------|-------------|
| `changed` | bool | always | Whether the QoS rule was created, updated, or deleted. |
| `qos_rule` | dict | always | Current state of the QoS rule. |
