#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_system_settings
short_description: Manage UniFi system-wide settings (NTP, timezone, management)
version_added: "0.0.7"
description:
    - Configure system-wide NTP servers, timezone, management (LED, SSH), and device settings on a UniFi controller.
    - Uses the C(/proxy/network/api/s/{site}/set/setting/ntp) and
      C(/proxy/network/api/s/{site}/set/setting/mgmt) endpoints.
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
    ntp:
        description:
            - NTP server and timezone configuration.
            - Maps to the C(setting/ntp) endpoint.
        type: dict
        suboptions:
            server_1:
                description: Primary NTP server.
                type: str
            server_2:
                description: Secondary NTP server.
                type: str
            server_3:
                description: Tertiary NTP server.
                type: str
            server_4:
                description: Quaternary NTP server.
                type: str
            timezone:
                description:
                    - Timezone string (e.g., C(Europe/Stockholm)).
                type: str
    mgmt:
        description:
            - Management settings (LED, SSH).
            - Maps to the C(setting/mgmt) endpoint.
        type: dict
        suboptions:
            led_enabled:
                description:
                    - Whether device LEDs are enabled globally.
                type: bool
            led_night_mode_enabled:
                description:
                    - Whether LED night mode is enabled.
                type: bool
            led_night_mode_beg_hour:
                description:
                    - Beginning hour for LED night mode (0-23).
                type: int
            led_night_mode_end_hour:
                description:
                    - Ending hour for LED night mode (0-23).
                type: int
            ssh_password_enabled:
                description:
                    - Whether SSH password authentication is enabled.
                    - Maps to C(x_ssh_auth_password_enabled).
                type: bool
            ssh_bind_wildcard:
                description:
                    - Whether SSH binds to all interfaces (0.0.0.0).
                    - Maps to C(x_ssh_bind_wildcard).
                type: bool
    switch:
        description:
            - Global switch settings (DHCP snooping, flow control, jumbo frames, STP).
            - Maps to the C(setting/global_switch) endpoint.
        type: dict
        suboptions:
            dhcp_snooping_enabled:
                description:
                    - Whether DHCP snooping is enabled globally across switches.
                type: bool
            flowctrl_enabled:
                description:
                    - Whether flow control is enabled globally.
                type: bool
            jumboframe_enabled:
                description:
                    - Whether jumbo frames are enabled globally.
                type: bool
            stp_version:
                description:
                    - Spanning Tree Protocol mode.
                type: str
                choices: ["stp", "rstp", "mstp", "disabled"]
            dot1x_enabled:
                description:
                    - Whether 802.1X control is enabled globally.
                type: bool
    ui_preferences:
        description:
            - UI preferences for the authenticated UniFi admin account.
            - Maps to the C(/proxy/network/api/self) endpoint and preserves existing UI settings.
        type: dict
        suboptions:
            time_format:
                description:
                    - Preferred clock format in the UniFi Network web UI.
                    - C(24h) sets C(timeFormat=H:mm) and C(use24HourTime=true).
                    - C(12h) sets C(timeFormat=h:mm a) and C(use24HourTime=false).
                type: str
                choices: ["24h", "12h"]
    ips:
        description:
            - Intrusion Detection / Prevention System (IDS/IPS) configuration.
            - Maps to the C(setting/ips) endpoint.
        type: dict
        suboptions:
            mode:
                description:
                    - Threat management mode (C(ips) = Detect and Block, C(ids) = Detect Only, C(disabled) = Off).
                    - Maps to C(ips_mode).
                type: str
                choices: ["ips", "ids", "disabled"]
            enabled_networks:
                description:
                    - List of UniFi network names to protect with IDS/IPS.
                    - Automatically resolved to UniFi network IDs via C(rest/networkconf).
                type: list
                elements: str
            enabled_categories:
                description:
                    - List of enabled threat signature categories (e.g. C(emerging-malware), C(botcc), C(dshield)).
                type: list
                elements: str
            advanced_filtering_preference:
                description:
                    - Advanced filtering preference (C(manual) or C(disabled)).
                type: str
                choices: ["manual", "disabled"]
            memory_optimized:
                description:
                    - Enable memory-optimized signature set.
                type: bool
            honeypot_enabled:
                description:
                    - Enable internal honeypot detection.
                type: bool
            endpoint_scanning:
                description:
                    - Enable endpoint scanning.
                type: bool
            content_filtering_blocking_page_enabled:
                description:
                    - Enable blocking page for filtered content.
                type: bool
    ips_suppression:
        description:
            - Intrusion Detection / Prevention System (IDS/IPS) signature suppression rules.
            - Maps to the C(setting/ips_suppression) endpoint.
        type: dict
        suboptions:
            alerts:
                description:
                    - List of suppressed threat signature entries.
                type: list
                elements: dict
                suboptions:
                    id:
                        description: Numeric Suricata signature ID (stored as C(id) in the UniFi API).
                        type: int
                        required: true
                    category:
                        description: UniFi IPS signature category (e.g. C(emerging-scan)).
                        type: str
                        required: true
                    type:
                        description: Suppression scope (C(all) or C(track)).
                        type: str
                        choices: ["all", "track"]
                        default: "all"
                    signature:
                        description: Optional signature description string.
                        type: str
                    tracking:
                        description: Optional tracking filter list when C(type=track).
                        type: list
                        elements: dict
            whitelist:
                description:
                    - Optional list of IPS whitelist entries.
                type: list
                elements: dict
    device_supervision:
        description:
            - SafeOps Device Supervision settings (heartbeat monitoring and auto power-cycle recovery).
            - Maps to the C(setting/device_supervision) endpoint.
        type: dict
        suboptions:
            global_supervision_enabled:
                description: Enable global device supervision.
                type: bool
            heartbeat_interval_seconds:
                description: Heartbeat check interval in seconds.
                type: int
            silence_threshold_seconds:
                description: Silence threshold in seconds before recovery triggers.
                type: int
            power_off_duration_seconds:
                description: Power-off duration in seconds during recovery.
                type: int
    test_and_commit:
        description:
            - SafeOps Test and Commit settings (automatic rollback safety for risky changes).
            - Maps to the C(setting/test_and_commit) endpoint.
        type: dict
        suboptions:
            enabled:
                description: Enable Test and Commit protection.
                type: bool
            mode:
                description: Test and Commit mode (e.g. C(auto) or C(manual)).
                type: str
            pages:
                description: Per-page Test and Commit overrides (e.g. C(internet), C(network_settings), C(vpn)).
                type: dict
            device_vlan_testing:
                description: Enable device VLAN connectivity testing before committing.
                type: bool
    radio_ai:
        description:
            - Channel Optimization (Radio AI) settings.
            - Maps to the C(setting/radio_ai) endpoint.
        type: dict
        suboptions:
            enabled:
                description: Enable nightly/scheduled Radio AI channel optimization.
                type: bool
            auto_enabled:
                description: Enable automatic Radio AI trigger.
                type: bool
            cron_expr:
                description: Cron schedule expression for Radio AI optimization (e.g. C(0 3 * * *)).
                type: str
            setting_preference:
                description: Setting preference mode (C(auto) or C(manual)).
                type: str
                choices: ["auto", "manual"]
author:
    - Olof Hellqvist (@hellqvio86)
"""


EXAMPLES = r"""
- name: Configure NTP servers and timezone
  hellqvio86.unifi.unifi_system_settings:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    ntp:
      server_1: "0.pool.ntp.org"
      server_2: "1.pool.ntp.org"
      timezone: "Europe/Stockholm"

- name: Disable device LEDs
  hellqvio86.unifi.unifi_system_settings:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    mgmt:
      led_enabled: false

- name: Disable SSH password auth
  hellqvio86.unifi.unifi_system_settings:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    mgmt:
      ssh_password_enabled: false

- name: Configure both NTP and management settings
  hellqvio86.unifi.unifi_system_settings:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    ntp:
      server_1: "0.pool.ntp.org"
      server_2: "1.pool.ntp.org"
      server_3: ""
      server_4: ""
      timezone: "Europe/Stockholm"
    mgmt:
      led_enabled: true
      ssh_password_enabled: false
"""

RETURN = r"""
changed:
    description: Whether any change was applied.
    type: bool
    returned: always
settings:
    description: Current state of the ntp and mgmt settings after the operation.
    type: dict
    returned: always
    sample:
        ntp:
            ntp_server_1: "0.pool.ntp.org"
            timezone: "Europe/Stockholm"
        mgmt:
            led_enabled: true
            x_ssh_auth_password_enabled: false
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import UnifiAPI, resource_has_drift

NTP_FIELD_MAP = {
    "server_1": "ntp_server_1",
    "server_2": "ntp_server_2",
    "server_3": "ntp_server_3",
    "server_4": "ntp_server_4",
    "timezone": "timezone",
}

MGMT_FIELD_MAP = {
    "led_enabled": "led_enabled",
    "led_night_mode_enabled": "led_night_mode_enabled",
    "led_night_mode_beg_hour": "led_night_mode_beg_hour",
    "led_night_mode_end_hour": "led_night_mode_end_hour",
    "ssh_password_enabled": "x_ssh_auth_password_enabled",
    "ssh_bind_wildcard": "x_ssh_bind_wildcard",
}

SWITCH_FIELD_MAP = {
    "dhcp_snooping_enabled": "dhcp_snoop",
    "flowctrl_enabled": "flowctrl_enabled",
    "jumboframe_enabled": "jumboframe_enabled",
    "stp_version": "stp_version",
    "dot1x_enabled": "dot1x_portctrl_enabled",
}


def _build_ntp_payload(ntp_params):
    payload = {"key": "ntp"}
    for param_key, api_key in NTP_FIELD_MAP.items():
        if ntp_params.get(param_key) is not None:
            payload[api_key] = ntp_params[param_key]
    return payload


def _build_mgmt_payload(mgmt_params):
    payload = {"key": "mgmt"}
    for param_key, api_key in MGMT_FIELD_MAP.items():
        if mgmt_params.get(param_key) is not None:
            payload[api_key] = mgmt_params[param_key]
    return payload


def _build_switch_payload(switch_params, key="global_switch"):
    payload = {"key": key}
    for param_key, api_key in SWITCH_FIELD_MAP.items():
        if switch_params.get(param_key) is not None:
            payload[api_key] = switch_params[param_key]
    return payload


def _check_changed(current, desired):
    return resource_has_drift(current, desired)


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
        ntp=dict(
            type="dict",
            options=dict(
                server_1=dict(type="str"),
                server_2=dict(type="str"),
                server_3=dict(type="str"),
                server_4=dict(type="str"),
                timezone=dict(type="str"),
            ),
        ),
        mgmt=dict(
            type="dict",
            options=dict(
                led_enabled=dict(type="bool"),
                led_night_mode_enabled=dict(type="bool"),
                led_night_mode_beg_hour=dict(type="int"),
                led_night_mode_end_hour=dict(type="int"),
                ssh_password_enabled=dict(type="bool"),
                ssh_bind_wildcard=dict(type="bool"),
            ),
        ),
        switch=dict(
            type="dict",
            options=dict(
                dhcp_snooping_enabled=dict(type="bool"),
                flowctrl_enabled=dict(type="bool"),
                jumboframe_enabled=dict(type="bool"),
                stp_version=dict(type="str", choices=["stp", "rstp", "mstp", "disabled"]),
                dot1x_enabled=dict(type="bool"),
            ),
        ),
        ui_preferences=dict(
            type="dict",
            options=dict(
                time_format=dict(type="str", choices=["24h", "12h"]),
            ),
        ),
        ips=dict(
            type="dict",
            options=dict(
                mode=dict(type="str", choices=["ips", "ids", "disabled"]),
                enabled_networks=dict(type="list", elements="str"),
                enabled_categories=dict(type="list", elements="str"),
                advanced_filtering_preference=dict(type="str", choices=["manual", "disabled"]),
                memory_optimized=dict(type="bool"),
                honeypot_enabled=dict(type="bool"),
                endpoint_scanning=dict(type="bool"),
                content_filtering_blocking_page_enabled=dict(type="bool"),
            ),
        ),
        ips_suppression=dict(
            type="dict",
            options=dict(
                alerts=dict(
                    type="list",
                    elements="dict",
                    options=dict(
                        id=dict(type="int", required=True),
                        category=dict(type="str", required=True),
                        type=dict(type="str", choices=["all", "track"], default="all"),
                        signature=dict(type="str"),
                        tracking=dict(type="list", elements="dict"),
                    ),
                ),
                whitelist=dict(type="list", elements="dict"),
            ),
        ),
        device_supervision=dict(
            type="dict",
            options=dict(
                global_supervision_enabled=dict(type="bool"),
                heartbeat_interval_seconds=dict(type="int"),
                silence_threshold_seconds=dict(type="int"),
                power_off_duration_seconds=dict(type="int"),
            ),
        ),
        test_and_commit=dict(
            type="dict",
            options=dict(
                enabled=dict(type="bool"),
                mode=dict(type="str"),
                pages=dict(type="dict"),
                device_vlan_testing=dict(type="bool"),
            ),
        ),
        radio_ai=dict(
            type="dict",
            options=dict(
                enabled=dict(type="bool"),
                auto_enabled=dict(type="bool"),
                cron_expr=dict(type="str"),
                setting_preference=dict(type="str", choices=["auto", "manual"]),
            ),
        ),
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

    site = module.params["site"]

    res, info = api.request(f"/proxy/network/api/s/{site}/get/setting")
    if info["status"] != 200:
        module.fail_json(msg="Failed to fetch system settings", info=info)

    settings = api.as_list(res)

    changed = False
    result_settings = {}

    ntp_params = module.params.get("ntp")
    mgmt_params = module.params.get("mgmt")
    switch_params = module.params.get("switch")
    ui_prefs_params = module.params.get("ui_preferences")
    ips_params = module.params.get("ips")
    ips_suppression_params = module.params.get("ips_suppression")
    device_supervision_params = module.params.get("device_supervision")
    test_and_commit_params = module.params.get("test_and_commit")
    radio_ai_params = module.params.get("radio_ai")

    # Handle NTP settings
    if ntp_params is not None:
        ntp_matches = [s for s in settings if isinstance(s, dict) and s.get("key") == "ntp"]
        if len(ntp_matches) > 1:
            module.fail_json(msg="Ambiguous resource: multiple NTP settings found on controller")
        current_ntp = ntp_matches[0] if ntp_matches else None
        if not current_ntp:
            module.fail_json(msg="NTP setting not found on controller")

        desired_ntp = _build_ntp_payload(ntp_params)

        if _check_changed(current_ntp, desired_ntp):
            changed = True
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/set/setting/ntp/{current_ntp['_id']}",
                    method="PUT",
                    data=desired_ntp,
                )
                if not res:
                    module.fail_json(msg="Failed to update NTP settings", info=info)
                current_ntp = api.as_list(res)[0] if api.as_list(res) else res

        result_settings["ntp"] = current_ntp

    # Handle management (mgmt) settings
    if mgmt_params is not None:
        mgmt_matches = [s for s in settings if isinstance(s, dict) and s.get("key") == "mgmt"]
        if len(mgmt_matches) > 1:
            module.fail_json(msg="Ambiguous resource: multiple management settings found on controller")
        current_mgmt = mgmt_matches[0] if mgmt_matches else None
        if not current_mgmt:
            module.fail_json(msg="Management setting not found on controller")

        desired_mgmt = _build_mgmt_payload(mgmt_params)

        if _check_changed(current_mgmt, desired_mgmt):
            changed = True
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/set/setting/mgmt/{current_mgmt['_id']}",
                    method="PUT",
                    data=desired_mgmt,
                )
                if not res:
                    module.fail_json(msg="Failed to update management settings", info=info)
                current_mgmt = api.as_list(res)[0] if api.as_list(res) else res

        result_settings["mgmt"] = current_mgmt

    # Handle global switch settings (DHCP snooping, STP, jumbo frames, etc.)
    if switch_params is not None:
        switch_matches = [s for s in settings if isinstance(s, dict) and s.get("key") in ("global_switch", "switch")]
        if len(switch_matches) > 1:
            module.fail_json(msg="Ambiguous resource: multiple switch settings found on controller")
        current_switch = switch_matches[0] if switch_matches else None
        if not current_switch:
            module.fail_json(msg="Global switch setting not found on controller")

        key = current_switch.get("key", "global_switch")
        desired_switch = _build_switch_payload(switch_params, key=key)

        if _check_changed(current_switch, desired_switch):
            changed = True
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/set/setting/{key}/{current_switch['_id']}",
                    method="PUT",
                    data=desired_switch,
                )
                if not res:
                    module.fail_json(msg="Failed to update global switch settings", info=info)
                current_switch = api.as_list(res)[0] if api.as_list(res) else res

        result_settings["switch"] = current_switch

    # Handle authenticated user UI preferences (e.g., 24h / 12h time format)
    if ui_prefs_params is not None and ui_prefs_params.get("time_format") is not None:
        self_res, self_info = api.request("/proxy/network/api/self")
        if self_info["status"] != 200:
            module.fail_json(msg="Failed to fetch authenticated user UI preferences", info=self_info)
        self_list = api.as_list(self_res)
        self_obj = self_list[0] if self_list else (self_res if isinstance(self_res, dict) else {})
        current_ui = dict(self_obj.get("ui_settings") or {})
        current_prefs = dict(current_ui.get("preferences") or {})

        use_24h = ui_prefs_params["time_format"] == "24h"
        target_fmt = "H:mm" if use_24h else "h:mm a"

        if current_prefs.get("timeFormat") != target_fmt or current_prefs.get("use24HourTime") != use_24h:
            changed = True
            current_prefs["timeFormat"] = target_fmt
            current_prefs["use24HourTime"] = use_24h
            current_ui["preferences"] = current_prefs
            if not module.check_mode:
                put_res, put_info = api.request(
                    "/proxy/network/api/self",
                    method="PUT",
                    data={"ui_settings": current_ui},
                )
                if put_info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to update UI preferences", info=put_info)

        result_settings["ui_preferences"] = {
            "timeFormat": target_fmt,
            "use24HourTime": use_24h,
        }

    # Handle IDS/IPS settings
    if ips_params is not None:
        ips_matches = [s for s in settings if isinstance(s, dict) and s.get("key") == "ips"]
        if len(ips_matches) > 1:
            module.fail_json(msg="Ambiguous resource: multiple IPS settings found on controller")
        current_ips = ips_matches[0] if ips_matches else None
        if not current_ips:
            module.fail_json(msg="IPS setting not found on controller")

        desired_ips = {"key": "ips"}
        ips_drift = False

        if ips_params.get("mode") is not None:
            desired_ips["ips_mode"] = ips_params["mode"]
            if current_ips.get("ips_mode") != ips_params["mode"]:
                ips_drift = True

        if ips_params.get("enabled_networks") is not None:
            net_res, net_info = api.request(f"/proxy/network/api/s/{site}/rest/networkconf")
            if net_res is None:
                module.fail_json(msg="Failed to fetch networks for IPS configuration", info=net_info)
            net_by_name = {
                n.get("name"): n.get("_id")
                for n in api.as_list(net_res)
                if isinstance(n, dict) and n.get("name") and n.get("_id")
            }
            resolved_net_ids = []
            missing_nets = []
            for net_name in ips_params["enabled_networks"]:
                if net_name in net_by_name:
                    resolved_net_ids.append(net_by_name[net_name])
                else:
                    missing_nets.append(net_name)
            if missing_nets:
                module.fail_json(msg=f"Networks not found on controller for IPS: {missing_nets}")
            desired_ips["enabled_networks"] = sorted(resolved_net_ids)
            if set(current_ips.get("enabled_networks") or []) != set(resolved_net_ids):
                ips_drift = True

        if ips_params.get("enabled_categories") is not None:
            desired_ips["enabled_categories"] = list(ips_params["enabled_categories"])
            if set(current_ips.get("enabled_categories") or []) != set(ips_params["enabled_categories"]):
                ips_drift = True

        for bool_or_str_key in (
            "advanced_filtering_preference",
            "memory_optimized",
            "honeypot_enabled",
            "endpoint_scanning",
            "content_filtering_blocking_page_enabled",
        ):
            if ips_params.get(bool_or_str_key) is not None:
                desired_ips[bool_or_str_key] = ips_params[bool_or_str_key]
                if current_ips.get(bool_or_str_key) != ips_params[bool_or_str_key]:
                    ips_drift = True

        if ips_drift:
            changed = True
            if not module.check_mode:
                put_res, put_info = api.request(
                    f"/proxy/network/api/s/{site}/set/setting/ips/{current_ips['_id']}",
                    method="PUT",
                    data=desired_ips,
                )
                if not put_res or put_info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to update IPS settings", info=put_info)
                current_ips = api.as_list(put_res)[0] if api.as_list(put_res) else put_res

        result_settings["ips"] = current_ips

    # Handle IPS signature suppression settings
    if ips_suppression_params is not None:
        supp_matches = [s for s in settings if isinstance(s, dict) and s.get("key") == "ips_suppression"]
        if len(supp_matches) > 1:
            module.fail_json(msg="Ambiguous resource: multiple ips_suppression settings found on controller")
        current_supp = supp_matches[0] if supp_matches else {}
        desired_supp = {
            "alerts": list(current_supp.get("alerts") or []),
            "whitelist": list(current_supp.get("whitelist") or []),
        }
        supp_drift = False

        if ips_suppression_params.get("alerts") is not None:
            normalized_alerts = []
            for entry in ips_suppression_params["alerts"]:
                clean_entry = {
                    "id": int(entry["id"]),
                    "category": entry["category"],
                    "type": entry.get("type") or "all",
                }
                if entry.get("signature") is not None:
                    clean_entry["signature"] = entry["signature"]
                if entry.get("tracking") is not None:
                    clean_entry["tracking"] = list(entry["tracking"])
                normalized_alerts.append(clean_entry)
            desired_supp["alerts"] = normalized_alerts
            current_alerts_norm = []
            for entry in current_supp.get("alerts") or []:
                if not isinstance(entry, dict):
                    continue
                cur_clean = {
                    "id": int(entry["id"]) if entry.get("id") is not None else None,
                    "category": entry.get("category"),
                    "type": entry.get("type") or "all",
                }
                if entry.get("signature") is not None:
                    cur_clean["signature"] = entry["signature"]
                if entry.get("tracking") is not None:
                    cur_clean["tracking"] = list(entry["tracking"])
                current_alerts_norm.append(cur_clean)
            if current_alerts_norm != normalized_alerts:
                supp_drift = True

        if ips_suppression_params.get("whitelist") is not None:
            desired_whitelist = list(ips_suppression_params["whitelist"])
            desired_supp["whitelist"] = desired_whitelist
            if list(current_supp.get("whitelist") or []) != desired_whitelist:
                supp_drift = True

        if supp_drift:
            changed = True
            if not module.check_mode:
                put_res, put_info = api.request(
                    f"/proxy/network/api/s/{site}/set/setting/ips_suppression",
                    method="PUT",
                    data=desired_supp,
                )
                if not put_res or put_info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to update IPS suppression settings", info=put_info)
                current_supp = api.as_list(put_res)[0] if api.as_list(put_res) else put_res

        result_settings["ips_suppression"] = current_supp

    # Handle SafeOps device_supervision, test_and_commit, and radio_ai settings
    for setting_key, params_dict in (
        ("device_supervision", device_supervision_params),
        ("test_and_commit", test_and_commit_params),
        ("radio_ai", radio_ai_params),
    ):
        if params_dict is None:
            continue
        matches = [s for s in settings if isinstance(s, dict) and s.get("key") == setting_key]
        if len(matches) > 1:
            module.fail_json(msg=f"Ambiguous resource: multiple {setting_key} settings found on controller")
        current_obj = matches[0] if matches else {}
        desired_obj = {"key": setting_key}
        for field_name, field_val in params_dict.items():
            if field_val is not None:
                desired_obj[field_name] = field_val
        if not current_obj or _check_changed(current_obj, desired_obj):
            changed = True
            if not module.check_mode:
                payload = {**current_obj, **desired_obj} if setting_key == "radio_ai" and current_obj else desired_obj
                post_res, post_info = api.request(
                    f"/proxy/network/api/s/{site}/set/setting/{setting_key}",
                    method="POST",
                    data=payload,
                )
                if not post_res or post_info["status"] not in [200, 201]:
                    module.fail_json(msg=f"Failed to update {setting_key} settings", info=post_info)
                res_list = api.as_list(post_res)
                current_obj = res_list[0] if res_list else post_res
            else:
                current_obj = {**current_obj, **desired_obj}
        result_settings[setting_key] = current_obj

    module.exit_json(changed=changed, settings=result_settings)


if __name__ == "__main__":
    run_module()
