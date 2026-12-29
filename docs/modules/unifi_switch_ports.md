# hellqvio86.unifi.unifi_switch_ports

Manage direct inline switch port overrides on UniFi switches

## Description
Configure direct inline `port_overrides` on UniFi switches without relying on `portconf` port profiles.

Resolves network names to controller `networkconf` IDs for native VLAN, excluded VLANs, and multicast router networks.

In default merge mode (`purge=false`), preserves unmanaged ports and preserves undeclared keys on managed ports.

Supports check mode and per-port diff output.

Updates the target switch via `PUT /proxy/network/api/s/{site}/rest/device/{_id}`.

## Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `host` | str | No |  | The host or IP address of the UniFi controller. |
| `username` | str | No |  | UniFi controller username. |
| `password` | str | No |  | UniFi controller password. |
| `site` | str | No | `default` | UniFi site name. |
| `validate_certs` | bool | No | `True` | Verify SSL certificates. |
| `api_key` | str | No |  | Token for direct API authentication (UniFi OS 3.x+ / Network 8.x+). Preferred over username/password. Can also be set via the `UNIFI_API_KEY` or `UNIFI_API_TOKEN` environment variables. |
| `ca_path` | path | No |  | Path to CA bundle file for TLS verification. |
| `unifi_session_cookie` | str | No |  | Pre-authenticated session cookie string. |
| `unifi_csrf_token` | str | No |  | Pre-authenticated CSRF token. |
| `mac` | str | No |  | MAC address of the target switch (case-insensitive; accepts colon, dash, or dot delimiters). At least one of `mac`, `name`, or `ip` must be provided. |
| `name` | str | No |  | Name of the target switch. At least one of `mac`, `name`, or `ip` must be provided. |
| `ip` | str | No |  | IP address of the target switch. At least one of `mac`, `name`, or `ip` must be provided. |
| `purge` | bool | No | `False` | When `false` (merge mode), preserves existing `port_overrides` entries for ports not listed in `ports` and preserves undeclared attributes on managed ports. When `true`, removes `port_overrides` entries not listed in `ports` and replaces managed port entries with only the declared attributes. |
| `ports` | list | Yes |  | List of inline port override configurations keyed by `port_idx`. |

## Examples

```yaml
- name: Configure inline port overrides on a switch (merge mode)
  hellqvio86.unifi.unifi_switch_ports:
    name: "Core-Switch-24"
    ports:
      - port_idx: 1
        name: "Uplink-AP"
        native_network: "Default"
        forward: customize
        tagged_vlan_mgmt: custom
        excluded_networks:
          - "Guest"
        poe_mode: auto
        setting_preference: manual
      - port_idx: 2
        name: "Workstation"
        native_network: "Corporate"
        forward: native
        tagged_vlan_mgmt: block_all
        poe_mode: "off"
        stp_port_mode: true
        stp_bpdu_guard_enabled: true
        lldpmed_enabled: true

- name: Authoritatively manage all port overrides on a switch by MAC
  hellqvio86.unifi.unifi_switch_ports:
    mac: "00:11:22:33:44:55"
    purge: true
    ports:
      - port_idx: 1
        name: "Trunk"
        native_network: "Default"
        forward: all
        tagged_vlan_mgmt: auto
```

## Return Values

| Return Value | Type | Returned | Description |
|--------------|------|----------|-------------|
| `changed` | bool | always | Whether any switch port overrides were modified. |
| `port_overrides` | list | always | The resulting list of `port_overrides` on the switch. |
| `switch` | dict | always | Identifying details of the targeted switch. |
