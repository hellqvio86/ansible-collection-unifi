#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

from __future__ import annotations

DOCUMENTATION = r"""
---
module: unifi_wlan
short_description: Manage UniFi wireless network (WLAN) configurations
version_added: "0.0.1"
description:
    - Create, update, or delete UniFi WLAN configurations.
    - This module manages the controller's wireless network definitions in the configured site.
    - Supports modern UniFi Network 9/10/11 Wi-Fi 7 (6 GHz), WPA3, PMF, roaming, and DTIM settings.
extends_documentation_fragment:
    - hellqvio86.unifi.unifi_transport
options:
    host:
        description: The host of the UniFi controller.
        required: false
        type: str
    username:
        description: UniFi controller username.
        required: false
        type: str
    password:
        description: UniFi controller password.
        required: false
        type: str
    site:
        description: UniFi site name.
        default: default
        type: str
    validate_certs:
        description: Verify SSL certificates.
        default: true
        type: bool
    api_key:
        description:
            - Token for direct API authentication (UniFi OS 3.x+ / Network 8.x+).
            - Preferred over username/password.
            - Can also be set via the C(UNIFI_API_KEY) or C(UNIFI_API_TOKEN) environment variables.
        type: str
        required: false
    ca_path:
        description: Path to CA bundle file for TLS verification.
        required: false
        type: path
    unifi_session_cookie:
        description: Pre-authenticated session cookie string.
        type: str
        required: false
    unifi_csrf_token:
        description: Pre-authenticated CSRF token.
        type: str
        required: false
    id:
        description: ID of the WLAN configuration.
        type: str
        required: false
    state:
        description: Whether the WLAN should be present or absent.
        choices: [ present, absent ]
        default: present
        type: str
    name:
        description: Name of the wireless network (SSID).
        required: true
        type: str
    enabled:
        description: Enable or disable the WLAN.
        type: bool
    network_name:
        description: Name of the associated network profile.
        type: str
    security:
        description: Security mode for the WLAN.
        choices: [ open, wpapsk, wpa2, wpa3 ]
        type: str
    passphrase:
        description:
            - WPA passphrase for secured networks.
            - Required when creating a new non-open WLAN.
            - Optional when updating an existing WLAN; omitting it preserves the existing controller passphrase.
        type: str
    band:
        description:
            - Legacy band restriction for the WLAN.
            - Use C(both) for dual-band, C(2g) for 2.4 GHz only, C(5g) for 5 GHz only.
            - Ignored if C(wlan_bands) is specified.
        choices: [ both, 2g, 5g ]
        type: str
    wlan_bands:
        description:
            - List of radio bands to broadcast this WLAN on (supports 6 GHz / Wi-Fi 6E and Wi-Fi 7).
            - Takes precedence over C(band) when specified.
        type: list
        elements: str
        choices: [ 2g, 5g, 6g ]
    wpa3_support:
        description: Enable WPA3-Personal (SAE) support on the WLAN.
        type: bool
    wpa_mode:
        description:
            - WPA encryption mode (UniFi Network 9/10/11 stores C(wpa2) alongside
              C(security=wpapsk) for WPA2/WPA3 SSIDs).
        choices: [ wpa1, wpa2, auto ]
        type: str
    wpa3_transition:
        description: Enable WPA2/WPA3 transition mode (requires C(wpa3_support=true) on the controller).
        type: bool
    pmf_mode:
        description: Protected Management Frames (802.11w) mode.
        choices: [ disabled, optional, required ]
        type: str
    wpa3_enhanced_192:
        description: Enable WPA3-Enterprise 192-bit security mode.
        type: bool
    hide_ssid:
        description: Hide the SSID from beacon broadcasts.
        type: bool
    is_guest:
        description: Apply UniFi guest policies to clients connected to this WLAN.
        type: bool
    l2_isolation:
        description: Enable Layer-2 client device isolation on this WLAN.
        type: bool
    proxy_arp:
        description: Enable Proxy ARP to reduce wireless broadcast traffic.
        type: bool
    uapsd_enabled:
        description: Enable Unscheduled Automatic Power Save Delivery (U-APSD / WMM Power Save).
        type: bool
    bss_transition:
        description: Enable 802.11v BSS Transition Management for assisted client roaming.
        type: bool
    fast_roaming_enabled:
        description: Enable 802.11r Fast BSS Transition roaming.
        type: bool
    mlo_enabled:
        description: Enable Wi-Fi 7 Multi-Link Operation (MLO) across bands on supported Access Points.
        type: bool
    mcastenhance_enabled:
        description:
            - Enable multicast-to-unicast conversion (IGMPv3 enhancement) on this WLAN.
            - Maps to the UniFi C(mcastenhance_enabled) API field.
        type: bool
        aliases: [ multicast_enhance_enabled ]
    group_rekey:
        description: Group Temporal Key (GTK) rotation interval in seconds (C(0) disables periodic rekeying).
        type: int
    dtim_mode:
        description: Delivery Traffic Indication Message (DTIM) interval configuration mode.
        choices: [ default, custom ]
        type: str
    dtim_na:
        description: Custom DTIM period for 5 GHz radio (1-255) when C(dtim_mode=custom).
        type: int
    dtim_ng:
        description: Custom DTIM period for 2.4 GHz radio (1-255) when C(dtim_mode=custom).
        type: int
    dtim_6e:
        description: Custom DTIM period for 6 GHz radio (1-255) when C(dtim_mode=custom).
        type: int
    minrate_ng_enabled:
        description: Enable minimum data rate control on the 2.4 GHz radio.
        type: bool
    minrate_na_enabled:
        description: Enable minimum data rate control on the 5 GHz radio.
        type: bool
    setting_preference:
        description: Controller WLAN configuration mode (C(auto) or C(manual) advanced settings).
        choices: [ auto, manual ]
        type: str
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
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
"""

RETURN = r"""
wlan:
    description: The created or updated WLAN configuration object (sensitive fields masked).
    type: dict
    returned: when state is present
"""

import copy
from typing import Any

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    canonical_compare,
    find_resource,
    make_diff,
    resource_has_drift,
)

_VALID_WLAN_BANDS: frozenset[str] = frozenset({"2g", "5g", "6g"})

_DIRECT_WLAN_FIELDS: tuple[str, ...] = (
    "wpa_mode",
    "wpa3_support",
    "wpa3_transition",
    "pmf_mode",
    "wpa3_enhanced_192",
    "hide_ssid",
    "is_guest",
    "l2_isolation",
    "proxy_arp",
    "uapsd_enabled",
    "bss_transition",
    "fast_roaming_enabled",
    "mlo_enabled",
    "group_rekey",
    "dtim_mode",
    "dtim_na",
    "dtim_ng",
    "dtim_6e",
    "minrate_ng_enabled",
    "minrate_na_enabled",
    "setting_preference",
)

_SENSITIVE_WLAN_SUBSTRINGS: tuple[str, ...] = (
    "password",
    "passphrase",
    "secret",
    "psk",
    "token",
)


def _sanitize_wlan(obj: Any) -> Any:
    """Scrub sensitive fields from a WLAN object while keeping non-secret fields intact."""
    if isinstance(obj, dict):
        sanitized: dict[str, Any] = {}
        for k, v in obj.items():
            k_lower = str(k).lower()
            if k_lower.startswith("x_") or any(s in k_lower for s in _SENSITIVE_WLAN_SUBSTRINGS):
                sanitized[k] = "********"
            else:
                sanitized[k] = _sanitize_wlan(v)
        return sanitized
    if isinstance(obj, list):
        return [_sanitize_wlan(item) for item in obj]
    return obj


def _has_wlan_drift(existing: dict[str, Any], desired: dict[str, Any]) -> bool:
    """Check whether desired WLAN fields differ from the existing controller object.

    Note: ``setting_preference`` is in ``SERVER_GENERATED_KEYS`` so ``resource_has_drift``
    skips it by default; check it explicitly whenever the caller sets it.
    """
    if resource_has_drift(existing, desired):
        return True
    if "setting_preference" in desired:
        if not canonical_compare(existing.get("setting_preference"), desired["setting_preference"]):
            return True
    return False


def _validate_wlan_params(module: AnsibleModule) -> None:
    """Validate modern WLAN parameter values before making API requests."""
    wlan_bands: list[str] | None = module.params.get("wlan_bands")
    if wlan_bands is not None:
        if not wlan_bands:
            module.fail_json(msg="'wlan_bands' must contain at least one band ('2g', '5g', or '6g')")
        invalid_bands = [b for b in wlan_bands if b not in _VALID_WLAN_BANDS]
        if invalid_bands:
            module.fail_json(
                msg=f"Invalid band(s) in 'wlan_bands': {invalid_bands!r}. Must be one of ['2g', '5g', '6g']."
            )
        if len(set(wlan_bands)) != len(wlan_bands):
            module.fail_json(msg=f"Duplicate band(s) in 'wlan_bands': {wlan_bands!r}")

    passphrase: str | None = module.params.get("passphrase")
    security: str | None = module.params.get("security")
    if passphrase is not None and passphrase == "" and security not in (None, "open"):
        module.fail_json(msg="Parameter 'passphrase' cannot be empty for a non-open WLAN configuration.")

    group_rekey: int | None = module.params.get("group_rekey")
    if group_rekey is not None and group_rekey < 0:
        module.fail_json(msg=f"'group_rekey' must be >= 0, got {group_rekey}")

    for dtim_field in ("dtim_na", "dtim_ng", "dtim_6e"):
        dtim_val: int | None = module.params.get(dtim_field)
        if dtim_val is not None and not (1 <= dtim_val <= 255):
            module.fail_json(msg=f"'{dtim_field}' must be between 1 and 255, got {dtim_val}")


def _build_desired_payload(module: AnsibleModule, network_id: str | None) -> dict[str, Any]:
    """Build the UniFi wlanconf payload from explicitly provided module parameters."""
    desired_payload: dict[str, Any] = {"name": module.params["name"]}

    if module.params.get("enabled") is not None:
        desired_payload["enabled"] = module.params["enabled"]

    if network_id is not None:
        desired_payload["networkconf_id"] = network_id

    if module.params.get("security") is not None:
        desired_payload["security"] = module.params["security"]

    passphrase: str | None = module.params.get("passphrase")
    if passphrase:
        desired_payload["x_passphrase"] = passphrase

    wlan_bands: list[str] | None = module.params.get("wlan_bands")
    band: str | None = module.params.get("band")
    if wlan_bands is not None:
        desired_payload["wlan_bands"] = list(wlan_bands)
    elif band:
        desired_payload["wlan_band"] = band
        if band == "both":
            desired_payload["wlan_bands"] = ["2g", "5g"]
        else:
            desired_payload["wlan_bands"] = [band]

    for field in _DIRECT_WLAN_FIELDS:
        val = module.params.get(field)
        if val is not None:
            desired_payload[field] = val

    mcast_enhance = module.params.get("mcastenhance_enabled")
    if mcast_enhance is None:
        mcast_enhance = module.params.get("multicast_enhance_enabled")
    if mcast_enhance is not None:
        desired_payload["mcastenhance_enabled"] = mcast_enhance

    return desired_payload


def run_module() -> None:
    """Execute unifi_wlan module logic."""
    module_args: dict[str, Any] = dict(
        host=dict(type="str"),
        username=dict(type="str", no_log=True),
        password=dict(type="str", no_log=True),
        site=dict(type="str", default="default"),
        validate_certs=dict(type="bool", default=True),
        ca_path=dict(type="path", required=False),
        address_family=dict(type="str", choices=["auto", "ipv4", "ipv6"], default="auto"),
        api_key=dict(type="str", no_log=True, required=False),
        unifi_session_cookie=dict(type="str", no_log=True, required=False),
        unifi_csrf_token=dict(type="str", no_log=True, required=False),
        state=dict(type="str", choices=["present", "absent"], default="present"),
        name=dict(type="str", required=True),
        id=dict(type="str", required=False),
        enabled=dict(type="bool"),
        network_name=dict(type="str"),
        security=dict(type="str", choices=["open", "wpapsk", "wpa2", "wpa3"]),
        passphrase=dict(type="str", no_log=True),
        band=dict(type="str", choices=["both", "2g", "5g"]),
        wlan_bands=dict(type="list", elements="str", choices=["2g", "5g", "6g"]),
        wpa_mode=dict(type="str", choices=["wpa1", "wpa2", "auto"]),
        wpa3_support=dict(type="bool"),
        wpa3_transition=dict(type="bool"),
        pmf_mode=dict(type="str", choices=["disabled", "optional", "required"]),
        wpa3_enhanced_192=dict(type="bool"),
        hide_ssid=dict(type="bool"),
        is_guest=dict(type="bool"),
        l2_isolation=dict(type="bool"),
        proxy_arp=dict(type="bool"),
        uapsd_enabled=dict(type="bool"),
        bss_transition=dict(type="bool"),
        fast_roaming_enabled=dict(type="bool"),
        mlo_enabled=dict(type="bool"),
        mcastenhance_enabled=dict(type="bool", aliases=["multicast_enhance_enabled"]),
        group_rekey=dict(type="int", no_log=False),
        dtim_mode=dict(type="str", choices=["default", "custom"]),
        dtim_na=dict(type="int"),
        dtim_ng=dict(type="int"),
        dtim_6e=dict(type="int"),
        minrate_ng_enabled=dict(type="bool"),
        minrate_na_enabled=dict(type="bool"),
        setting_preference=dict(type="str", choices=["auto", "manual"]),
    )

    module = AnsibleModule(argument_spec=module_args, supports_check_mode=True)

    if module.params["state"] == "present":
        _validate_wlan_params(module)

    api = UnifiAPI(
        module,
        module.params.get("host"),
        module.params.get("username"),
        module.params.get("password"),
        module.params.get("validate_certs"),
        module.params.get("unifi_session_cookie"),
        module.params.get("unifi_csrf_token"),
        ca_path=module.params.get("ca_path"),
        api_key=module.params.get("api_key"),
    )
    api.login()

    site: str = module.params["site"]

    # Fetch existing WLAN configs
    wlans_res, info = api.request(f"/proxy/network/api/s/{site}/rest/wlanconf")
    wlans = api.as_list(wlans_res)
    if wlans_res is None:
        module.fail_json(msg="Failed to fetch WLAN configurations", info=info)

    existing = find_resource(
        module, wlans, "WLAN network", name=module.params["name"], resource_id=module.params.get("id")
    )

    network_id: str | None = None
    if module.params["state"] == "present" and module.params.get("network_name"):
        networks_res, info = api.request(f"/proxy/network/api/s/{site}/rest/networkconf")
        networks = api.as_list(networks_res)
        network = find_resource(module, networks, "network", name=module.params["network_name"])
        if network:
            network_id = network["_id"]
        else:
            module.fail_json(msg=f"Network '{module.params['network_name']}' not found")

    desired_payload = _build_desired_payload(module, network_id)

    changed = False
    result_wlan: dict[str, Any] | None = existing

    if module.params["state"] == "present":
        passphrase_param: str | None = module.params.get("passphrase")
        effective_security: str | None = module.params.get("security") or (
            existing.get("security") if isinstance(existing, dict) else None
        )
        if passphrase_param is not None and passphrase_param == "" and effective_security != "open":
            module.fail_json(msg="Parameter 'passphrase' cannot be empty for a non-open WLAN configuration.")

        if not existing:
            security = module.params.get("security")
            if security != "open" and not passphrase_param:
                module.fail_json(
                    msg="Parameter 'passphrase' is required when creating a new non-open WLAN configuration."
                )

            changed = True
            if wlans:
                ref_wlan = next((w for w in wlans if isinstance(w, dict) and w.get("ap_group_ids")), None)
                if ref_wlan:
                    desired_payload["ap_group_ids"] = ref_wlan["ap_group_ids"]
                    if "ap_group_mode" in ref_wlan:
                        desired_payload["ap_group_mode"] = ref_wlan["ap_group_mode"]
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/wlanconf", method="POST", data=desired_payload
                )
                res_list = api.as_list(res)
                result_wlan = res_list[0] if res_list else res
                if not result_wlan:
                    module.fail_json(msg="Failed to create WLAN configuration", info=info)
            else:
                result_wlan = desired_payload
        else:
            changed = _has_wlan_drift(existing, desired_payload)

            if changed:
                update_payload = copy.deepcopy(existing)
                update_payload.update(desired_payload)
                if not module.check_mode:
                    res, info = api.request(
                        f"/proxy/network/api/s/{site}/rest/wlanconf/{existing['_id']}",
                        method="PUT",
                        data=update_payload,
                    )
                    res_list = api.as_list(res)
                    result_wlan = res_list[0] if res_list else res
                    if not result_wlan:
                        module.fail_json(msg="Failed to update WLAN configuration", info=info)
                else:
                    result_wlan = update_payload

    elif module.params["state"] == "absent":
        if existing:
            changed = True
            if not module.check_mode:
                del_res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/wlanconf/{existing['_id']}", method="DELETE"
                )
                if info["status"] not in [200, 204]:
                    module.fail_json(msg="Failed to delete WLAN configuration", info=info)
            result_wlan = None

    exit_kwargs: dict[str, Any] = {"changed": changed, "wlan": _sanitize_wlan(result_wlan)}
    if getattr(module, "_diff", False) is True:
        before = existing if existing else {}
        after = result_wlan if result_wlan else {}
        exit_kwargs["diff"] = make_diff(_sanitize_wlan(before), _sanitize_wlan(after))

    module.exit_json(**exit_kwargs)


if __name__ == "__main__":
    run_module()
