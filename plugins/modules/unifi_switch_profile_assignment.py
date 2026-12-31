#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_switch_profile_assignment
short_description: Assign Switch Profiles to UniFi Switches
version_added: "0.0.2"
description:
    - Assign or remove switch profiles from UniFi switches.
    - Supports single assignment mode and batch mode.
extends_documentation_fragment:
    - hellqvio86.unifi.unifi_transport
options:
    host:
        description: The host of the UniFi controller.
        type: str
        required: false
    username:
        description: UniFi controller administrator username.
        type: str
        required: false
    password:
        description: UniFi controller administrator password.
        type: str
        required: false
    site:
        description: UniFi site name.
        type: str
        default: default
    validate_certs:
        description: Verify SSL certificates.
        type: bool
        default: true
    ca_path:
        description: Path to CA bundle file for TLS verification.
        type: path
        required: false
    api_key:
        description: Token for direct API authentication.
        type: str
        required: false
    unifi_session_cookie:
        description: Pre-authenticated session cookie string.
        type: str
        required: false
    unifi_csrf_token:
        description: Pre-authenticated CSRF token.
        type: str
        required: false
    state:
        description: Whether the assignment should be present or absent.
        type: str
        choices: [present, absent]
        default: present
    switch_name:
        description: Name of the switch to target.
        type: str
        required: false
    switch_mac:
        description: MAC address of the switch.
        type: str
        required: false
    switch_ip:
        description: IP address of the switch.
        type: str
        required: false
    profile_name:
        description: Name of the switch profile to assign.
        type: str
        required: false
    assignments:
        description: Batch input for switch profile assignments.
        type: list
        elements: dict
        required: false
    switch_profiles:
        description: Pre-fetched list of switch profiles to avoid additional API lookups.
        type: list
        elements: dict
        required: false
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Assign Access Profile
  hellqvio86.unifi.unifi_switch_profile_assignment:
    switch_name: "Main-Switch"
    profile_name: "Standard Access Profile"
    state: present
"""

RETURN = r"""
switch_profile_assignment:
    description: Details of the switch profile assignment.
    type: dict
    returned: always
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    validate_ip_address,
    validate_mac_address,
)


def _normalize_desired(module):
    batch = module.params.get("assignments") or []
    if batch:
        return batch
    if not module.params.get("profile_name"):
        module.fail_json(msg="Either 'profile_name' (single mode) or 'assignments' (batch mode) must be provided")
    if not any([module.params.get("switch_name"), module.params.get("switch_mac"), module.params.get("switch_ip")]):
        module.fail_json(msg="At least one of switch_name, switch_mac, or switch_ip must be provided")
    return [
        {
            "state": module.params["state"],
            "profile_name": module.params["profile_name"],
            "switch_name": module.params.get("switch_name"),
            "switch_mac": module.params.get("switch_mac"),
            "switch_ip": module.params.get("switch_ip"),
        }
    ]


def _fetch_switch_profiles(api, site):
    res, info = api.request(f"/proxy/network/api/s/{site}/rest/switchprofile")
    if info.get("status") == 200:
        return api.as_list(res), True
    return [], False


def _fetch_devices(api, site):
    res, info = api.request(f"/proxy/network/api/s/{site}/rest/device")
    if info.get("status") == 200:
        return api.as_list(res)
    res, info = api.request(f"/proxy/network/api/s/{site}/stat/device")
    if info.get("status") == 200:
        return api.as_list(res)
    return []


def run_module():
    module = AnsibleModule(
        argument_spec=dict(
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
            switch_name=dict(type="str"),
            switch_mac=dict(type="str"),
            switch_ip=dict(type="str"),
            profile_name=dict(type="str"),
            assignments=dict(type="list", elements="dict"),
            switch_profiles=dict(type="list", elements="dict", required=False),
        ),
        supports_check_mode=True,
    )

    desired_items = _normalize_desired(module)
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
    for item in desired_items:
        if item.get("switch_mac"):
            validate_mac_address(module, item["switch_mac"], "switch_mac")
        if item.get("switch_ip"):
            validate_ip_address(module, item["switch_ip"], "switch_ip")

    site = module.params["site"]

    switch_profiles, switchprofile_supported = _fetch_switch_profiles(api, site)
    if not switchprofile_supported:
        # Fallback to direct port overrides configuration
        desired_profiles = module.params.get("switch_profiles") or []

        # Fetch port profiles to resolve names to IDs
        res, info = api.request(f"/proxy/network/api/s/{site}/rest/portconf")
        port_profiles = api.as_list(res)
        portconf_map = {
            p["name"]: p["_id"] for p in port_profiles if isinstance(p, dict) and "name" in p and "_id" in p
        }

        # Fetch devices (switches)
        devices = _fetch_devices(api, site)
        if not devices:
            module.fail_json(msg="Failed to fetch devices from rest/device and stat/device endpoints")
        switches = [d for d in devices if isinstance(d, dict) and d.get("type") == "usw"]

        changed = False
        results = []

        for item in desired_items:
            profile_name = item.get("profile_name")
            desired_state = item.get("state", "present")
            # Find the profile definition
            matching_defs = [p for p in desired_profiles if p.get("name") == profile_name]
            if len(matching_defs) > 1:
                module.fail_json(
                    msg=f"Ambiguous switch profile definition: multiple definitions for '{profile_name}'",
                    assignment=item,
                )
            prof_def = matching_defs[0] if matching_defs else None
            if not prof_def:
                module.fail_json(
                    msg=f"Switch profile definition for '{profile_name}' not found in switch_profiles", assignment=item
                )

            matching_switches = []
            for sw in switches:
                if not isinstance(sw, dict):
                    continue
                if item.get("switch_name") and sw.get("name") == item["switch_name"]:
                    matching_switches.append(sw)
                elif item.get("switch_mac") and sw.get("mac", "").lower() == str(item["switch_mac"]).lower():
                    matching_switches.append(sw)
                elif item.get("switch_ip") and sw.get("ip") == item["switch_ip"]:
                    matching_switches.append(sw)

            if len(matching_switches) > 1:
                module.fail_json(
                    msg="Ambiguous resource: multiple switches match provided identifiers", assignment=item
                )
            target = matching_switches[0] if matching_switches else None

            if not target:
                module.fail_json(msg="Switch not found with provided identifiers", assignment=item)

            switch_id = target["_id"]
            existing_overrides = target.get("port_overrides") or []

            import copy

            updated_overrides = copy.deepcopy(existing_overrides)
            overrides_changed = False
            desired_overrides = prof_def.get("port_profile_overrides") or {}

            if desired_state == "absent":
                for port_idx_str, port_prof_name in desired_overrides.items():
                    port_idx = int(port_idx_str)
                    profile_id = portconf_map.get(port_prof_name)
                    existing_override = next((o for o in updated_overrides if o.get("port_idx") == port_idx), None)
                    if existing_override and (profile_id is None or existing_override.get("portconf_id") == profile_id):
                        updated_overrides.remove(existing_override)
                        overrides_changed = True
            else:
                for port_idx_str, port_prof_name in desired_overrides.items():
                    port_idx = int(port_idx_str)
                    # Resolve port profile name to ID
                    if port_prof_name not in portconf_map:
                        module.fail_json(
                            msg=(
                                f"Port profile '{port_prof_name}' not found for port {port_idx} "
                                f"in switch profile '{profile_name}'"
                            )
                        )
                    profile_id = portconf_map[port_prof_name]

                    # Find if there is an existing override for this port_idx
                    existing_override = next((o for o in updated_overrides if o.get("port_idx") == port_idx), None)
                    if existing_override:
                        desired_poe = "auto" if port_idx in [1, 12] else existing_override.get("poe_mode", "auto")

                        # Clean up keys that would conflict with the assigned profile's network settings.
                        # If these keys exist in the port override, they will override the profile configuration.
                        conflicting_keys = [
                            "tagged_vlan_mgmt",
                            "forward",
                            "native_networkconf_id",
                            "voice_networkconf_id",
                        ]
                        has_conflicting = any(k in existing_override for k in conflicting_keys)

                        if (
                            existing_override.get("portconf_id") != profile_id
                            or existing_override.get("poe_mode") != desired_poe
                            or has_conflicting
                        ):
                            existing_override["portconf_id"] = profile_id
                            existing_override["poe_mode"] = desired_poe
                            existing_override["setting_preference"] = "manual"
                            for k in conflicting_keys:
                                existing_override.pop(k, None)
                            overrides_changed = True
                    else:
                        new_override = {
                            "port_idx": port_idx,
                            "portconf_id": profile_id,
                            "setting_preference": "manual",
                            "poe_mode": "auto",
                        }
                        updated_overrides.append(new_override)
                        overrides_changed = True

            if overrides_changed:
                changed = True
                if not module.check_mode:
                    res, info = api.request(
                        f"/proxy/network/api/s/{site}/rest/device/{switch_id}",
                        method="PUT",
                        data={"port_overrides": updated_overrides},
                    )
                    res_list = api.as_list(res)
                    result_dev = res_list[0] if res_list else res
                    if not result_dev:
                        module.fail_json(msg="Failed to apply direct port overrides", info=info, assignment=item)
                    target = result_dev

            results.append({"assignment": item, "changed": overrides_changed, "switch": target})

        module.exit_json(changed=changed, results=results, switchprofile_api_supported=False)

    profile_map = {p["name"]: p["_id"] for p in switch_profiles if isinstance(p, dict) and "name" in p and "_id" in p}
    devices = _fetch_devices(api, site)
    if not devices:
        module.fail_json(msg="Failed to fetch devices from rest/device and stat/device endpoints")

    changed = False
    results = []
    switches = [d for d in devices if isinstance(d, dict) and d.get("type") == "usw"]

    for item in desired_items:
        profile_name = item.get("profile_name")
        if not profile_name:
            module.fail_json(msg="Each assignment item must include 'profile_name'", item=item)
        if profile_name not in profile_map:
            module.fail_json(msg=f"Switch profile '{profile_name}' not found", assignment=item)
        profile_id = profile_map[profile_name]

        target = None
        for sw in switches:
            if item.get("switch_name") and sw.get("name") == item["switch_name"]:
                target = sw
                break
            if item.get("switch_mac") and sw.get("mac") == item["switch_mac"]:
                target = sw
                break
            if item.get("switch_ip") and sw.get("ip") == item["switch_ip"]:
                target = sw
                break

        if not target:
            module.fail_json(msg="Switch not found with provided identifiers", assignment=item)

        switch_id = target["_id"]
        current_profile_id = target.get("switch_profile_id")
        desired_state = item.get("state", "present")
        item_changed = False

        if desired_state == "present":
            if current_profile_id != profile_id:
                item_changed = True
                if not module.check_mode:
                    res, info = api.request(
                        f"/proxy/network/api/s/{site}/rest/device/{switch_id}",
                        method="PUT",
                        data={"switch_profile_id": profile_id},
                    )
                    res_list = api.as_list(res)
                    result_dev = res_list[0] if res_list else res
                    if not result_dev:
                        module.fail_json(msg="Failed to assign switch profile", info=info, assignment=item)
                    target = result_dev
        else:
            if current_profile_id is not None:
                item_changed = True
                if not module.check_mode:
                    res, info = api.request(
                        f"/proxy/network/api/s/{site}/rest/device/{switch_id}",
                        method="PUT",
                        data={"switch_profile_id": None},
                    )
                    res_list = api.as_list(res)
                    result_dev = res_list[0] if res_list else res
                    if not result_dev:
                        module.fail_json(msg="Failed to remove switch profile assignment", info=info, assignment=item)
                    target = result_dev

        changed = changed or item_changed
        results.append({"assignment": item, "changed": item_changed, "switch": target})

    module.exit_json(changed=changed, results=results, switchprofile_api_supported=True)


if __name__ == "__main__":
    run_module()
