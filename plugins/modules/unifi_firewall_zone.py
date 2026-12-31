#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_firewall_zone
short_description: Manage UniFi v8.3+ Firewall Zones (Policy Engine)
version_added: "0.0.1"
description:
    - Create, update, or delete firewall zones in a UniFi controller using the modern Policy Engine.
    - This module targets the v2 API introduced in UniFi Network 8.x.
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
        description: ID of the firewall zone.
        type: str
        required: false
    state:
        description: Whether the firewall zone should be present or absent.
        choices: [ present, absent ]
        default: present
        type: str
    name:
        description: Name of the firewall zone.
        required: true
        type: str
    type:
        description: Type of the firewall zone.
        choices: [ lan, wan, guest, iot, custom ]
        default: custom
        type: str
    description:
        description: Description of the firewall zone.
        type: str
    networks:
        description:
            - Optional list of UniFi network names to assign to this firewall zone.
            - Omit to leave existing network assignments unchanged.
        type: list
        elements: str
        required: false
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Create LAN firewall zone
  hellqvio86.unifi.unifi_firewall_zone:
    host: "192.0.2.1"
    username: "admin"
    password: "secret"
    site: "default"
    validate_certs: true
    name: "Internal"
    type: lan
    description: "Main LAN zone"
    state: present
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    find_resource,
    make_diff,
)


def _build_desired_payload(name: str, zone_type=None, description=None, network_ids=None) -> dict:
    """Build the desired firewall zone payload.

    Note: The UniFi firewall zone API v2 only accepts 'name' and 'network_ids'.
    Parameters like 'zone_type' and 'description' are accepted by Ansible for
    semantic inventory categorization but must not be included in API payloads.
    """
    return {
        "name": name,
        "network_ids": list(network_ids) if network_ids is not None else [],
    }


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
        state=dict(type="str", choices=["present", "absent"], default="present"),
        name=dict(type="str", required=True),
        id=dict(type="str", required=False),
        type=dict(type="str", choices=["lan", "wan", "guest", "iot", "custom"], default="custom"),
        description=dict(type="str"),
        networks=dict(type="list", elements="str", required=False),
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

    # Fetch existing firewall zones via v2 API
    res, info = api.request(f"/proxy/network/v2/api/site/{site}/firewall/zone")
    zones = api.as_list(res)
    if res is None:
        module.fail_json(msg="Failed to fetch firewall zones", info=info)

    existing = find_resource(
        module, zones, "firewall zone", name=module.params["name"], resource_id=module.params.get("id")
    )

    # Resolve optional network names to UniFi network IDs
    desired_network_ids = None
    if module.params.get("networks") is not None:
        net_res, net_info = api.request(f"/proxy/network/api/s/{site}/rest/networkconf")
        if net_res is None:
            module.fail_json(msg="Failed to fetch networks for zone assignment", info=net_info)
        net_list = api.as_list(net_res)
        net_by_name = {n.get("name"): n.get("_id") for n in net_list if n.get("name") and n.get("_id")}
        desired_network_ids = []
        missing_nets = []
        for net_name in module.params["networks"]:
            if net_name in net_by_name:
                desired_network_ids.append(net_by_name[net_name])
            else:
                missing_nets.append(net_name)
        if missing_nets:
            module.fail_json(
                msg=f"Networks not found on controller for firewall zone '{module.params['name']}': {missing_nets}"
            )

    # Build payload
    desired_payload = _build_desired_payload(
        module.params["name"],
        zone_type=module.params.get("type"),
        description=module.params.get("description"),
        network_ids=desired_network_ids,
    )

    changed = False
    result_zone = existing

    if module.params["state"] == "present":
        if not existing:
            changed = True
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/v2/api/site/{site}/firewall/zone", method="POST", data=desired_payload
                )
                res_list = api.as_list(res)
                result_zone = res_list[0] if res_list else res
                if not result_zone:
                    module.fail_json(msg="Failed to create firewall zone", info=info)
            else:
                result_zone = desired_payload
        else:
            existing_network_ids = existing.get("network_ids", [])
            name_changed = existing.get("name") != module.params["name"]
            networks_changed = (
                desired_network_ids is not None
                and set(existing_network_ids) != set(desired_network_ids)
            )
            if name_changed or networks_changed:
                changed = True
                target_network_ids = desired_network_ids if desired_network_ids is not None else existing_network_ids
                if not module.check_mode:
                    update_payload = {
                        "_id": existing["_id"],
                        "name": module.params["name"],
                        "network_ids": target_network_ids,
                    }
                    res, info = api.request(
                        f"/proxy/network/v2/api/site/{site}/firewall/zone/{existing['_id']}",
                        method="PUT",
                        data=update_payload,
                    )
                    res_list = api.as_list(res)
                    result_zone = res_list[0] if res_list else res
                    if not result_zone or info["status"] not in [200, 201]:
                        module.fail_json(msg="Failed to update firewall zone", info=info)
                else:
                    result_zone = {**existing, "name": module.params["name"], "network_ids": target_network_ids}
            else:
                changed = False

    elif module.params["state"] == "absent":
        if existing:
            changed = True
            if not module.check_mode:
                del_res, info = api.request(
                    f"/proxy/network/v2/api/site/{site}/firewall/zone/{existing['_id']}", method="DELETE"
                )
                if info["status"] not in [200, 204]:
                    module.fail_json(msg="Failed to delete firewall zone", info=info)
            result_zone = None

    exit_kwargs = {"changed": changed, "zone": result_zone}
    if getattr(module, "_diff", False) is True:
        before = existing if existing else {}
        after = result_zone if result_zone else {}
        exit_kwargs["diff"] = make_diff(before, after)

    module.exit_json(**exit_kwargs)


if __name__ == "__main__":
    run_module()
