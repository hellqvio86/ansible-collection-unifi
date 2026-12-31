#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_port_forward
short_description: Manage UniFi port forwarding rules
version_added: "0.0.9"
description:
    - Create, update, or delete port forwarding rules on a UniFi controller.
    - Uses the C(/proxy/network/api/s/{site}/rest/portforward) endpoint.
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
        description: ID of the port forwarding rule.
        type: str
        required: false
    state:
        description:
            - Whether the rule should be present or absent.
        choices: [ present, absent ]
        default: present
        type: str
    name:
        description:
            - Name of the port forwarding rule.
        required: true
        type: str
    enabled:
        description:
            - Whether the rule is enabled.
        default: true
        type: bool
    protocol:
        description:
            - IP protocol to match.
        choices: [ tcp, udp, tcp_udp ]
        default: tcp_udp
        type: str
    src:
        description:
            - Source IP or CIDR to match.
            - Empty string matches any source.
        default: ""
        type: str
    dst_port:
        description:
            - Destination port on the WAN interface (e.g., C(2222)).
        required: true
        type: str
    fwd_port:
        description:
            - Port to forward traffic to on the internal host.
            - If not set, defaults to the value of C(dst_port).
        required: false
        type: str
    fwd_ip:
        description:
            - IP address of the internal host to forward to.
        required: true
        type: str
    fwd_network:
        description:
            - Name of the network the internal host is on.
            - If not set, the rule applies to the Default network.
        required: false
        type: str
    log:
        description:
            - Whether to log forwarded connections.
        type: bool
        default: false
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Create SSH port forward on non-standard port
  hellqvio86.unifi.unifi_port_forward:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    name: "SSH to Server"
    enabled: true
    protocol: tcp
    dst_port: "2222"
    fwd_port: "22"
    fwd_ip: "192.168.1.10"
    fwd_network: "Default"

- name: Disable a port forward rule
  hellqvio86.unifi.unifi_port_forward:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    name: "SSH to Server"
    enabled: false

- name: Delete a port forward rule
  hellqvio86.unifi.unifi_port_forward:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    name: "Old Rule"
    state: absent
"""

RETURN = r"""
changed:
    description: Whether any change was applied.
    type: bool
    returned: always
rule:
    description: The current state of the port forwarding rule after the operation.
    type: dict
    returned: always
    sample: {"_id": "...", "name": "SSH to Server", "enabled": true, "dst_port": "2222", "fwd_ip": "192.168.1.10"}
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    find_resource,
    make_diff,
    resource_has_drift,
    validate_cidr,
    validate_ip_address,
    validate_port_range,
)


def _build_desired_payload(
    name: str,
    params: dict,
    dst_port: str,
    fwd_port: str,
    fwd_network_id: str = "",
) -> dict:
    """Build the desired port forwarding rule payload.

    Args:
        name: Rule name.
        params: Module params dict.
        dst_port: Destination port (normalized from params).
        fwd_port: Forward port (normalized from params, defaults to dst_port).
        fwd_network_id: Resolved network ID for the forward network (empty string if not set).
    """
    payload = {
        "name": name,
        "enabled": params["enabled"],
        "proto": params["protocol"],
        "dst_port": dst_port,
        "fwd_port": fwd_port,
        "fwd_ip": params["fwd_ip"],
        "log": params["log"],
    }
    if params.get("src"):
        payload["src"] = params["src"]
    if fwd_network_id:
        payload["fwd_network_id"] = fwd_network_id
    return payload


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
        enabled=dict(type="bool", default=True),
        protocol=dict(type="str", choices=["tcp", "udp", "tcp_udp"], default="tcp_udp"),
        src=dict(type="str", default=""),
        dst_port=dict(type="str", required=True),
        fwd_port=dict(type="str", required=False),
        fwd_ip=dict(type="str", required=True),
        fwd_network=dict(type="str", required=False),
        log=dict(type="bool", default=False),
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
    validate_ip_address(module, module.params["fwd_ip"], "fwd_ip")
    validate_port_range(module, module.params["dst_port"], "dst_port")
    if module.params.get("fwd_port"):
        validate_port_range(module, module.params["fwd_port"], "fwd_port")
    if module.params.get("src"):
        validate_cidr(module, module.params["src"], "src")

    site = module.params["site"]
    name = module.params["name"]
    state = module.params["state"]
    dst_port = module.params["dst_port"]
    fwd_port = module.params["fwd_port"] or dst_port

    fwd_network_id = ""
    if module.params["fwd_network"]:
        net_res, net_info = api.request(f"/proxy/network/api/s/{site}/rest/networkconf")
        if net_info["status"] != 200:
            module.fail_json(msg="Failed to fetch networks", info=net_info)
        networks = api.as_list(net_res)
        network = find_resource(module, networks, "network", name=module.params["fwd_network"])
        if not network:
            module.fail_json(msg=f"Network '{module.params['fwd_network']}' not found")
        fwd_network_id = network["_id"]

    res, info = api.request(f"/proxy/network/api/s/{site}/rest/portforward")
    if info["status"] != 200:
        module.fail_json(msg="Failed to fetch port forwarding rules", info=info)

    rules = api.as_list(res)
    current = find_resource(module, rules, "port forward rule", name=name, resource_id=module.params.get("id"))

    if state == "absent":
        if current:
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/portforward/{current['_id']}",
                    method="DELETE",
                )
                if info["status"] not in [200, 204]:
                    module.fail_json(msg="Failed to delete port forwarding rule", info=info)
            exit_kwargs = {"changed": True, "rule": None}
            if getattr(module, "_diff", False) is True:
                exit_kwargs["diff"] = make_diff(current, {})
            module.exit_json(**exit_kwargs)
            return
        exit_kwargs = {"changed": False, "rule": None}
        if getattr(module, "_diff", False) is True:
            exit_kwargs["diff"] = make_diff({}, {})
        module.exit_json(**exit_kwargs)
        return

    desired_payload = _build_desired_payload(name, module.params, dst_port, fwd_port, fwd_network_id)

    if current:
        changed = resource_has_drift(current, desired_payload)

        if changed:
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/portforward/{current['_id']}",
                    method="PUT",
                    data=desired_payload,
                )
                if info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to update port forwarding rule", info=info)
                res_list = api.as_list(res)
                if res_list:
                    result_rule = res_list[0]
                else:
                    result_rule = {**current, **desired_payload}
            else:
                result_rule = {**current, **desired_payload}
            exit_kwargs = {"changed": True, "rule": result_rule}
            if getattr(module, "_diff", False) is True:
                exit_kwargs["diff"] = make_diff(current, result_rule)
            module.exit_json(**exit_kwargs)
            return
        exit_kwargs = {"changed": False, "rule": current}
        if getattr(module, "_diff", False) is True:
            exit_kwargs["diff"] = make_diff(current, current)
        module.exit_json(**exit_kwargs)
        return

    if not module.check_mode:
        res, info = api.request(
            f"/proxy/network/api/s/{site}/rest/portforward",
            method="POST",
            data=desired_payload,
        )
        if info["status"] not in [200, 201]:
            module.fail_json(msg="Failed to create port forwarding rule", info=info)
        res_list = api.as_list(res)
        if res_list:
            result_rule = res_list[0]
        else:
            result_rule = desired_payload
    else:
        result_rule = desired_payload
    exit_kwargs = {"changed": True, "rule": result_rule}
    if getattr(module, "_diff", False) is True:
        exit_kwargs["diff"] = make_diff({}, result_rule)
    module.exit_json(**exit_kwargs)


if __name__ == "__main__":
    run_module()
