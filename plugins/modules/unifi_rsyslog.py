#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

from __future__ import annotations

DOCUMENTATION = r"""
---
module: unifi_rsyslog
short_description: Manage UniFi Remote Syslog (rsyslogd) settings
version_added: "0.0.1"
description:
    - Configure Remote Syslog (rsyslogd) settings in a UniFi controller.
    - Optionally configure UniFi OS 5.x SIEM / Syslog Integration via
      C(/api/system/syslog/settings) and C(PATCH /api/system).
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
    enabled:
        description: Whether remote syslog is enabled.
        type: bool
        default: true
    ip:
        description: IP address of the syslog server.
        type: str
        required: false
    port:
        description: Port of the syslog server.
        type: int
        default: 10516
    log_all_contents:
        description: Whether to log all contents.
        type: bool
        default: true
    debug:
        description: Whether to enable debug logging.
        type: bool
        default: false
    netconsole_enabled:
        description: Whether to enable netconsole.
        type: bool
        default: false
    siem_enabled:
        description:
            - Whether to enable UniFi OS SIEM / Syslog Integration (C(mode=external) vs C(mode=internal))
              via C(/api/system/syslog/settings) and C(PATCH /api/system).
            - When omitted, the UniFi OS SIEM endpoint is not queried or modified.
        type: bool
        required: false
    include_cef_log:
        description:
            - Whether to include CEF-formatted logs in UniFi OS SIEM syslog forwarding.
            - Only used when C(siem_enabled=true).
        type: bool
        default: true
    network_categories:
        description:
            - Explicit list of UniFi Network log categories to enable under C(runnableSettings.network).
            - When omitted and C(log_all_contents=true), all existing controller categories are enabled.
        type: list
        elements: str
        required: false
    unifi_os_categories:
        description:
            - Explicit list of UniFi OS log categories to enable under C(runnableSettings.unifiOS).
            - When omitted and C(log_all_contents=true), all existing controller categories are enabled.
        type: list
        elements: str
        required: false
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Configure activity logging and UniFi OS SIEM syslog
  hellqvio86.unifi.unifi_rsyslog:
    ip: "192.0.2.50"
    port: 10516
    enabled: true
    siem_enabled: true
    include_cef_log: true
"""

RETURN = r"""
setting:
    description: Current legacy rsyslogd configuration.
    type: dict
    returned: always
siem:
    description: Current UniFi OS SIEM syslog configuration (when C(siem_enabled) is set).
    type: dict
    returned: when siem_enabled is specified
"""

from typing import Any

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    make_diff,
    resource_has_drift,
    validate_ip_address,
    validate_port,
)


def _build_desired_payload(params: dict[str, Any]) -> dict[str, Any]:
    """Build the desired rsyslogd setting payload from module parameters."""
    return {
        "key": "rsyslogd",
        "enabled": params["enabled"],
        "ip": params.get("ip"),
        "port": params["port"],
        "log_all_contents": params["log_all_contents"],
        "debug": params["debug"],
        "netconsole_enabled": params["netconsole_enabled"],
        "this_controller": False,
        "this_controller_encrypted_only": False,
    }


def _build_runnable_categories(
    current_entries: list[dict[str, Any]],
    explicit_categories: list[str] | None,
    enable_all: bool,
) -> list[dict[str, Any]]:
    """Build a runnableSettings category list preserving existing controller categories."""
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()

    if explicit_categories is not None:
        wanted = set(explicit_categories)
        for item in current_entries:
            if not isinstance(item, dict) or not item.get("category"):
                continue
            cat = str(item["category"])
            seen.add(cat)
            entries.append({"category": cat, "enabled": cat in wanted})
        for cat in explicit_categories:
            if cat not in seen:
                seen.add(cat)
                entries.append({"category": cat, "enabled": True})
        return entries

    for item in current_entries:
        if not isinstance(item, dict) or not item.get("category"):
            continue
        entries.append(
            {
                "category": str(item["category"]),
                "enabled": True if enable_all else bool(item.get("enabled", False)),
            }
        )
    return entries


def _build_desired_siem_payload(params: dict[str, Any], current_siem: dict[str, Any]) -> dict[str, Any]:
    """Build the desired UniFi OS syslogSettings payload for PATCH /api/system."""
    siem_enabled = bool(params["siem_enabled"])
    current_runnable = current_siem.get("runnableSettings") if isinstance(current_siem, dict) else {}
    if not isinstance(current_runnable, dict):
        current_runnable = {}

    enable_all = bool(params.get("log_all_contents", True))
    network_entries = _build_runnable_categories(
        current_runnable.get("network") or [],
        params.get("network_categories"),
        enable_all,
    )
    unifi_os_entries = _build_runnable_categories(
        current_runnable.get("unifiOS") or [],
        params.get("unifi_os_categories"),
        enable_all,
    )

    return {
        "mode": "external" if siem_enabled else "internal",
        "includeCefLog": bool(params.get("include_cef_log", True)) if siem_enabled else False,
        "serverAddress": params.get("ip") if siem_enabled else None,
        "serverPort": params["port"] if siem_enabled else None,
        "runnableSettings": {
            "network": network_entries,
            "unifiOS": unifi_os_entries,
        },
    }


def _siem_has_drift(current_siem: dict[str, Any], desired_siem: dict[str, Any]) -> bool:
    """Compare current GET /api/system/syslog/settings response against desired syslogSettings."""
    sender = current_siem.get("senderSettings") if isinstance(current_siem, dict) else {}
    if not isinstance(sender, dict):
        return True

    for field in ("mode", "serverAddress", "serverPort", "includeCefLog"):
        if sender.get(field) != desired_siem.get(field):
            return True

    current_runnable = current_siem.get("runnableSettings") if isinstance(current_siem, dict) else {}
    if not isinstance(current_runnable, dict):
        current_runnable = {}
    desired_runnable = desired_siem.get("runnableSettings") or {}

    for group in ("network", "unifiOS"):
        cur_map = {
            str(e["category"]): bool(e.get("enabled", False))
            for e in (current_runnable.get(group) or [])
            if isinstance(e, dict) and e.get("category")
        }
        des_map = {
            str(e["category"]): bool(e.get("enabled", False))
            for e in (desired_runnable.get(group) or [])
            if isinstance(e, dict) and e.get("category")
        }
        if cur_map != des_map:
            return True

    return False


def run_module():
    module_args = dict(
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
        enabled=dict(type="bool", default=True),
        ip=dict(type="str", required=False),
        port=dict(type="int", default=10516),
        log_all_contents=dict(type="bool", default=True),
        debug=dict(type="bool", default=False),
        netconsole_enabled=dict(type="bool", default=False),
        siem_enabled=dict(type="bool", required=False),
        include_cef_log=dict(type="bool", default=True),
        network_categories=dict(type="list", elements="str", required=False),
        unifi_os_categories=dict(type="list", elements="str", required=False),
    )

    module = AnsibleModule(argument_spec=module_args, supports_check_mode=True)

    api = UnifiAPI(
        module,
        module.params["host"],
        module.params["username"],
        module.params["password"],
        module.params["validate_certs"],
        module.params.get("unifi_session_cookie"),
        module.params.get("unifi_csrf_token"),
        ca_path=module.params.get("ca_path"),
        api_key=module.params.get("api_key"),
    )
    api.login()

    # Validate argument formats before making any API calls
    if module.params.get("siem_enabled") is True and not module.params.get("ip"):
        module.fail_json(msg="Parameter 'ip' is required when siem_enabled is true")
    if module.params.get("ip"):
        validate_ip_address(module, module.params["ip"], "ip")
    validate_port(module, module.params["port"], "port")

    site = module.params["site"]

    # Fetch current settings
    res, info = api.request(f"/proxy/network/api/s/{site}/get/setting")
    settings = api.as_list(res)
    matches = [s for s in settings if isinstance(s, dict) and s.get("key") == "rsyslogd"]
    if len(matches) > 1:
        module.fail_json(msg="Ambiguous resource: multiple rsyslogd settings found on controller")
    current = matches[0] if matches else None

    if not current:
        module.fail_json(msg="rsyslogd setting not found on controller")

    desired_payload = _build_desired_payload(module.params)

    changed = resource_has_drift(current, desired_payload)

    result_setting = current
    if changed:
        if not module.check_mode:
            res, info = api.request(
                f"/proxy/network/api/s/{site}/set/setting/rsyslogd/{current['_id']}", method="PUT", data=desired_payload
            )
            if not res:
                module.fail_json(msg="Failed to update rsyslogd settings", info=info)
            result_setting = api.as_list(res)[0] if api.as_list(res) else res
        else:
            result_setting = {**current, **desired_payload}

    exit_kwargs: dict[str, Any] = {"changed": changed, "setting": result_setting}
    before_diff: dict[str, Any] = {"setting": current if current else {}}
    after_diff: dict[str, Any] = {"setting": result_setting if result_setting else {}}

    # Optional UniFi OS 5.x SIEM / Syslog Integration (/api/system/syslog/settings & PATCH /api/system)
    if module.params.get("siem_enabled") is not None:
        siem_res, siem_info = api.request("/api/system/syslog/settings")
        if not isinstance(siem_res, dict):
            module.fail_json(msg="Failed to fetch UniFi OS SIEM syslog settings", info=siem_info)

        desired_siem = _build_desired_siem_payload(module.params, siem_res)
        siem_changed = _siem_has_drift(siem_res, desired_siem)
        result_siem: dict[str, Any] = siem_res

        if siem_changed:
            changed = True
            if not module.check_mode:
                patch_res, patch_info = api.request(
                    "/api/system", method="PATCH", data={"syslogSettings": desired_siem}
                )
                if patch_res is None:
                    module.fail_json(msg="Failed to update UniFi OS SIEM syslog settings", info=patch_info)
                refreshed, _refresh_info = api.request("/api/system/syslog/settings")
                result_siem = (
                    refreshed
                    if isinstance(refreshed, dict)
                    else {
                        "senderSettings": {
                            "mode": desired_siem["mode"],
                            "serverAddress": desired_siem["serverAddress"],
                            "serverPort": desired_siem["serverPort"],
                            "includeCefLog": desired_siem["includeCefLog"],
                        },
                        "runnableSettings": desired_siem["runnableSettings"],
                    }
                )
            else:
                result_siem = {
                    "senderSettings": {
                        "mode": desired_siem["mode"],
                        "serverAddress": desired_siem["serverAddress"],
                        "serverPort": desired_siem["serverPort"],
                        "includeCefLog": desired_siem["includeCefLog"],
                    },
                    "runnableSettings": desired_siem["runnableSettings"],
                }

        exit_kwargs["changed"] = changed
        exit_kwargs["siem"] = result_siem
        before_diff["siem"] = siem_res
        after_diff["siem"] = result_siem

    if getattr(module, "_diff", False) is True:
        if module.params.get("siem_enabled") is not None:
            exit_kwargs["diff"] = make_diff(before_diff, after_diff)
        else:
            exit_kwargs["diff"] = make_diff(before_diff["setting"], after_diff["setting"])

    module.exit_json(**exit_kwargs)


if __name__ == "__main__":
    run_module()
