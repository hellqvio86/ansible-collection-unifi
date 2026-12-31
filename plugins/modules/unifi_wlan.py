#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_wlan
short_description: Manage UniFi wireless network (WLAN) configurations
version_added: "0.0.1"
description:
    - Create, update, or delete UniFi WLAN configurations.
    - This module manages the controller's wireless network definitions in the configured site.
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
        description: WPA passphrase for secured networks.
        type: str
    band:
        description: >
            Band restriction for the WLAN.
            Use 'both' for dual-band, '2g' for 2.4 GHz only, '5g' for 5 GHz only.
        choices: [ both, 2g, 5g ]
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
"""

RETURN = r"""
wlan:
    description: The created or updated WLAN configuration object.
    type: dict
    returned: when state is present
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    find_resource,
    make_diff,
    resource_has_drift,
)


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
        enabled=dict(type="bool"),
        network_name=dict(type="str"),
        security=dict(type="str", choices=["open", "wpapsk", "wpa2", "wpa3"]),
        passphrase=dict(type="str", no_log=True),
        band=dict(type="str", choices=["both", "2g", "5g"]),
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

    # Fetch existing WLAN configs
    wlans_res, info = api.request(f"/proxy/network/api/s/{site}/rest/wlanconf")
    wlans = api.as_list(wlans_res)
    if wlans_res is None:
        module.fail_json(msg="Failed to fetch WLAN configurations", info=info)

    existing = find_resource(
        module, wlans, "WLAN network", name=module.params["name"], resource_id=module.params.get("id")
    )

    # Build payload from provided parameters
    desired_payload = {"name": module.params["name"]}
    if module.params["enabled"] is not None:
        desired_payload["enabled"] = module.params["enabled"]
    if module.params["network_name"]:
        # Resolve network name to ID if possible
        networks_res, info = api.request(f"/proxy/network/api/s/{site}/rest/networkconf")
        networks = api.as_list(networks_res)
        network = find_resource(module, networks, "network", name=module.params["network_name"])
        if network:
            desired_payload["networkconf_id"] = network["_id"]
        else:
            module.fail_json(msg=f"Network '{module.params['network_name']}' not found")

    if module.params["security"]:
        desired_payload["security"] = module.params["security"]
    if module.params["passphrase"]:
        desired_payload["x_passphrase"] = module.params["passphrase"]
    if module.params.get("band"):
        band = module.params.get("band")
        desired_payload["wlan_band"] = band
        if band == "both":
            desired_payload["wlan_bands"] = ["2g", "5g"]
        else:
            desired_payload["wlan_bands"] = [band]

    changed = False
    result_wlan = existing

    if module.params["state"] == "present":
        if not existing:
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
            changed = resource_has_drift(existing, desired_payload)

            if changed:
                if not module.check_mode:
                    res, info = api.request(
                        f"/proxy/network/api/s/{site}/rest/wlanconf/{existing['_id']}",
                        method="PUT",
                        data=desired_payload,
                    )
                    res_list = api.as_list(res)
                    result_wlan = res_list[0] if res_list else res
                    if not result_wlan:
                        module.fail_json(msg="Failed to update WLAN configuration", info=info)
                else:
                    result_wlan = {**existing, **desired_payload}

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

    exit_kwargs = {"changed": changed, "wlan": result_wlan}
    if getattr(module, "_diff", False) is True:
        before = existing if existing else {}
        after = result_wlan if result_wlan else {}
        exit_kwargs["diff"] = make_diff(before, after)

    module.exit_json(**exit_kwargs)


if __name__ == "__main__":
    run_module()
