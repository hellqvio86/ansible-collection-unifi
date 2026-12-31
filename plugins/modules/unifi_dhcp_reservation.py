#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_dhcp_reservation
short_description: Manage DHCP fixed IP reservations on a UniFi controller
version_added: "0.0.6"
description:
    - Create, update, or delete DHCP fixed IP (static) reservations for client devices on a UniFi controller.
    - If a client MAC is not yet known to the controller when C(state=present),
      a client record with the static reservation is pre-created via
      C(POST /proxy/network/api/s/{site}/rest/user).
    - Uses the C(/proxy/network/api/s/{site}/stat/alluser) endpoint to discover known clients and
      C(/proxy/network/api/s/{site}/rest/user/{_id}) to apply updates.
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
    state:
        description:
            - Whether the DHCP reservation should be present or absent.
            - C(present) ensures the client has a fixed IP reservation.
            - C(absent) removes the fixed IP reservation from the client.
        choices: [ present, absent ]
        default: present
        type: str
    mac:
        description:
            - MAC address of the client device.
            - If the client is not yet known to the controller when C(state=present),
              it will be pre-created with the reservation.
        required: true
        type: str
    name:
        description:
            - Friendly name to assign to the client device.
            - If not provided, the existing name is kept.
        required: false
        type: str
    fixed_ip:
        description:
            - Static IP address to assign to the client.
            - Required when C(state=present).
        required: false
        type: str
    network_name:
        description:
            - Name of the network (LAN) for the fixed IP reservation.
            - If not provided, the existing network assignment is kept.
        required: false
        type: str
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Ensure a DHCP reservation exists
  hellqvio86.unifi.unifi_dhcp_reservation:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    mac: "02:1a:2b:3c:4d:01"
    name: "Example Device"
    fixed_ip: "198.51.100.71"
    network_name: "Default"

- name: Remove a DHCP reservation
  hellqvio86.unifi.unifi_dhcp_reservation:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    mac: "02:1a:2b:3c:4d:02"
    state: absent
"""

RETURN = r"""
changed:
    description: Whether any change was applied.
    type: bool
    returned: always
reservation:
    description: The current state of the reservation after the operation.
    type: dict
    returned: when state is present and client is found
    sample: {"_id": "...", "mac": "02:1a:2b:3c:4d:01", "fixed_ip": "198.51.100.71", "use_fixedip": true}
client:
    description: The current state of the client after the operation.
    type: dict
    returned: when client is found
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    find_resource,
    resource_has_drift,
    validate_ip_address,
    validate_mac_address,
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
        state=dict(type="str", choices=["present", "absent"], default="present"),
        mac=dict(type="str", required=True),
        name=dict(type="str", required=False),
        fixed_ip=dict(type="str", required=False),
        network_name=dict(type="str", required=False),
        unifi_session_cookie=dict(type="str", no_log=True, required=False),
        unifi_csrf_token=dict(type="str", no_log=True, required=False),
    )

    module = AnsibleModule(argument_spec=module_args, supports_check_mode=True)

    # Validate fixed_ip is provided when state=present
    if module.params["state"] == "present" and not module.params["fixed_ip"]:
        module.fail_json(msg="'fixed_ip' is required when state=present")

    # Validate argument formats before making any API calls
    validate_mac_address(module, module.params["mac"], "mac")
    if module.params.get("fixed_ip"):
        validate_ip_address(module, module.params["fixed_ip"], "fixed_ip")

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
    mac = module.params["mac"].lower()
    state = module.params["state"]

    # Fetch all known clients
    res, info = api.request(f"/proxy/network/api/s/{site}/stat/alluser")
    all_clients = api.as_list(res)
    if info["status"] != 200:
        module.fail_json(msg="Failed to fetch known clients", info=info)

    matching_clients = [c for c in all_clients if isinstance(c, dict) and c.get("mac", "").lower() == mac]
    if len(matching_clients) > 1:
        module.fail_json(msg=f"Ambiguous resource: multiple clients match MAC '{mac}'")
    client = matching_clients[0] if matching_clients else None

    changed = False
    result_client = client

    # Resolve network_name to network_id if provided
    network_id = None
    if module.params["network_name"]:
        networks_res, net_info = api.request(f"/proxy/network/api/s/{site}/rest/networkconf")
        if networks_res is None:
            module.fail_json(msg="Failed to fetch networks", info=net_info)
        networks = api.as_list(networks_res)
        network = find_resource(module, networks, "network", name=module.params["network_name"])
        if not network:
            module.fail_json(msg=f"Network '{module.params['network_name']}' not found")
        network_id = network["_id"]

    if state == "present":
        if not client:
            before = {}
            desired_payload = {"mac": mac, "use_fixedip": True}
            if module.params["fixed_ip"]:
                desired_payload["fixed_ip"] = module.params["fixed_ip"]
            if network_id:
                desired_payload["network_id"] = network_id
            if module.params["name"]:
                desired_payload["name"] = module.params["name"]

            changed = True
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/user",
                    method="POST",
                    data=desired_payload,
                )
                if info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to create DHCP reservation for new client", info=info)
                res_list = api.as_list(res)
                result_client = res_list[0] if res_list else res
            else:
                result_client = desired_payload

            after = {
                "mac": result_client.get("mac"),
                "name": result_client.get("name"),
                "fixed_ip": result_client.get("fixed_ip"),
                "use_fixedip": result_client.get("use_fixedip"),
                "network_id": result_client.get("network_id"),
            }
            module.exit_json(
                changed=changed,
                before=before,
                after=after,
                diff={"before": before, "after": after},
                reservation=after,
                client=result_client,
            )
            return

        before = {
            "mac": client.get("mac"),
            "name": client.get("name"),
            "fixed_ip": client.get("fixed_ip"),
            "use_fixedip": client.get("use_fixedip"),
            "network_id": client.get("network_id"),
        }
        desired_payload = {"use_fixedip": True}

        if module.params["fixed_ip"]:
            desired_payload["fixed_ip"] = module.params["fixed_ip"]
        if network_id:
            desired_payload["network_id"] = network_id
        if module.params["name"]:
            desired_payload["name"] = module.params["name"]

        needs_update = resource_has_drift(client, desired_payload)

        if needs_update:
            changed = True
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/user/{client['_id']}",
                    method="PUT",
                    data=desired_payload,
                )
                if info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to update DHCP reservation", info=info)
                res_list = api.as_list(res)
                result_client = res_list[0] if res_list else res
            else:
                result_client = {**client, **desired_payload}

        module.exit_json(
            changed=changed,
            before=before,
            after={
                "mac": result_client.get("mac"),
                "name": result_client.get("name"),
                "fixed_ip": result_client.get("fixed_ip"),
                "use_fixedip": result_client.get("use_fixedip"),
                "network_id": result_client.get("network_id"),
            },
            diff={
                "before": before,
                "after": {
                    "mac": result_client.get("mac"),
                    "name": result_client.get("name"),
                    "fixed_ip": result_client.get("fixed_ip"),
                    "use_fixedip": result_client.get("use_fixedip"),
                    "network_id": result_client.get("network_id"),
                },
            },
            reservation={
                "mac": result_client.get("mac"),
                "name": result_client.get("name"),
                "fixed_ip": result_client.get("fixed_ip"),
                "use_fixedip": result_client.get("use_fixedip"),
                "network_id": result_client.get("network_id"),
            },
            client=result_client,
        )

    elif state == "absent":
        if not client:
            module.exit_json(changed=False, before={}, after={}, diff={"before": {}, "after": {}}, client={})
            return
        before = {
            "mac": client.get("mac"),
            "name": client.get("name"),
            "fixed_ip": client.get("fixed_ip"),
            "use_fixedip": client.get("use_fixedip"),
            "network_id": client.get("network_id"),
        }
        if client.get("use_fixedip") or client.get("fixed_ip"):
            changed = True
            if not module.check_mode:
                payload = {"use_fixedip": False, "fixed_ip": ""}
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/user/{client['_id']}",
                    method="PUT",
                    data=payload,
                )
                if info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to remove DHCP reservation", info=info)
                res_list = api.as_list(res)
                result_client = res_list[0] if res_list else res
            else:
                result_client = {**client, "use_fixedip": False, "fixed_ip": ""}

        module.exit_json(
            changed=changed,
            before=before,
            after={
                "mac": result_client.get("mac"),
                "name": result_client.get("name"),
                "fixed_ip": result_client.get("fixed_ip"),
                "use_fixedip": result_client.get("use_fixedip"),
                "network_id": result_client.get("network_id"),
            },
            diff={
                "before": before,
                "after": {
                    "mac": result_client.get("mac"),
                    "name": result_client.get("name"),
                    "fixed_ip": result_client.get("fixed_ip"),
                    "use_fixedip": result_client.get("use_fixedip"),
                    "network_id": result_client.get("network_id"),
                },
            },
            client=result_client,
        )


if __name__ == "__main__":
    run_module()
