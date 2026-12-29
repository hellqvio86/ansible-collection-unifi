# hellqvio86.unifi.unifi_wlan

Manage UniFi wireless network (WLAN) configurations

## Description
Create, update, or delete UniFi WLAN configurations.

This module manages the controller's wireless network definitions in the configured site.

Supports modern UniFi Network 9/10/11 Wi-Fi 7 (6 GHz), WPA3, PMF, roaming, and DTIM settings.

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
| `id` | str | No |  | ID of the WLAN configuration. |
| `state` | str | No | `present` | Whether the WLAN should be present or absent. Choices: `present`, `absent`. |
| `name` | str | Yes |  | Name of the wireless network (SSID). |
| `enabled` | bool | No |  | Enable or disable the WLAN. |
| `network_name` | str | No |  | Name of the associated network profile. |
| `security` | str | No |  | Security mode for the WLAN. Choices: `open`, `wpapsk`, `wpa2`, `wpa3`. |
| `passphrase` | str | No |  | WPA passphrase for secured networks. Required when creating a new non-open WLAN. Optional when updating an existing WLAN; omitting it preserves the existing controller passphrase. |
| `band` | str | No |  | Legacy band restriction for the WLAN. Use `both` for dual-band, `2g` for 2.4 GHz only, `5g` for 5 GHz only. Ignored if `wlan_bands` is specified. Choices: `both`, `2g`, `5g`. |
| `wlan_bands` | list | No |  | List of radio bands to broadcast this WLAN on (supports 6 GHz / Wi-Fi 6E and Wi-Fi 7). Takes precedence over `band` when specified. Choices: `2g`, `5g`, `6g`. |
| `wpa3_support` | bool | No |  | Enable WPA3-Personal (SAE) support on the WLAN. |
| `wpa_mode` | str | No |  | WPA encryption mode (UniFi Network 9/10/11 stores `wpa2` alongside `security=wpapsk` for WPA2/WPA3 SSIDs). Choices: `wpa1`, `wpa2`, `auto`. |
| `wpa3_transition` | bool | No |  | Enable WPA2/WPA3 transition mode (requires `wpa3_support=true` on the controller). |
| `pmf_mode` | str | No |  | Protected Management Frames (802.11w) mode. Choices: `disabled`, `optional`, `required`. |
| `wpa3_enhanced_192` | bool | No |  | Enable WPA3-Enterprise 192-bit security mode. |
| `hide_ssid` | bool | No |  | Hide the SSID from beacon broadcasts. |
| `is_guest` | bool | No |  | Apply UniFi guest policies to clients connected to this WLAN. |
| `l2_isolation` | bool | No |  | Enable Layer-2 client device isolation on this WLAN. |
| `proxy_arp` | bool | No |  | Enable Proxy ARP to reduce wireless broadcast traffic. |
| `uapsd_enabled` | bool | No |  | Enable Unscheduled Automatic Power Save Delivery (U-APSD / WMM Power Save). |
| `bss_transition` | bool | No |  | Enable 802.11v BSS Transition Management for assisted client roaming. |
| `fast_roaming_enabled` | bool | No |  | Enable 802.11r Fast BSS Transition roaming. |
| `mlo_enabled` | bool | No |  | Enable Wi-Fi 7 Multi-Link Operation (MLO) across bands on supported Access Points. |
| `mcastenhance_enabled` | bool | No |  | Enable multicast-to-unicast conversion (IGMPv3 enhancement) on this WLAN. Maps to the UniFi `mcastenhance_enabled` API field. |
| `group_rekey` | int | No |  | Group Temporal Key (GTK) rotation interval in seconds (`0` disables periodic rekeying). |
| `dtim_mode` | str | No |  | Delivery Traffic Indication Message (DTIM) interval configuration mode. Choices: `default`, `custom`. |
| `dtim_na` | int | No |  | Custom DTIM period for 5 GHz radio (1-255) when `dtim_mode=custom`. |
| `dtim_ng` | int | No |  | Custom DTIM period for 2.4 GHz radio (1-255) when `dtim_mode=custom`. |
| `dtim_6e` | int | No |  | Custom DTIM period for 6 GHz radio (1-255) when `dtim_mode=custom`. |
| `minrate_ng_enabled` | bool | No |  | Enable minimum data rate control on the 2.4 GHz radio. |
| `minrate_na_enabled` | bool | No |  | Enable minimum data rate control on the 5 GHz radio. |
| `setting_preference` | str | No |  | Controller WLAN configuration mode (`auto` or `manual` advanced settings). Choices: `auto`, `manual`. |

## Examples

```yaml
- name: Ensure guest SSID exists
  hellqvio86.unifi.unifi_wlan:
    host: "192.0.2.1"
    username: "admin"
    password: "secret"
    site: "default"
    validate_certs: true
    name: "Guest WLAN"
    enabled: true
    network_name: "Guest"
    security: wpapsk
    passphrase: "supersecret"
    state: present

- name: Configure a tri-band Wi-Fi 7 WPA3 MLO SSID without rotating existing passphrase
  hellqvio86.unifi.unifi_wlan:
    name: "Corp-WiFi7"
    enabled: true
    network_name: "Corporate"
    security: wpapsk
    wpa_mode: wpa2
    wlan_bands:
      - 2g
      - 5g
      - 6g
    wpa3_support: true
    wpa3_transition: false
    pmf_mode: required
    bss_transition: true
    fast_roaming_enabled: true
    mlo_enabled: true
    mcastenhance_enabled: true
    proxy_arp: true
    dtim_mode: custom
    dtim_ng: 1
    dtim_na: 3
    dtim_6e: 3
    setting_preference: manual
    state: present
```

## Return Values

| Return Value | Type | Returned | Description |
|--------------|------|----------|-------------|
| `wlan` | dict | when state is present | The created or updated WLAN configuration object (sensitive fields masked). |
