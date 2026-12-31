#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_nat_rule
short_description: Manage UniFi Source NAT / Masquerade rules via the controller API
description:
  - Creates, updates, or deletes Source NAT (SNAT) or Masquerade rules on a UniFi
    controller using the C(/proxy/network/v2/api/site/{site}/nat) endpoint.
  - Rules are matched by name for idempotency; an existing rule with the same name
    is updated in-place rather than duplicated.
  - This module never uses SSH or direct iptables; all changes go through the HTTP API.
extends_documentation_fragment:
    - hellqvio86.unifi.unifi_transport
options:
  host:
    description: Hostname or IP address of the UniFi controller.
    type: str
  username:
    description: Controller admin username.
    type: str
  password:
    description: Controller admin password.
    type: str
  site:
    description: UniFi site name.
    type: str
    default: default
  validate_certs:
    description: Validate TLS certificates on the controller.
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
    description: Pre-authenticated session cookie (skips login step).
    type: str
    required: false
  unifi_csrf_token:
    description: Pre-authenticated CSRF token (skips login step).
    type: str
    required: false
  id:
    description: ID of the NAT rule.
    type: str
    required: false
  state:
    description: Whether the rule should exist.
    choices: [present, absent]
    default: present
    type: str
  name:
    description:
      - Human-readable name for the rule.
      - Used as the idempotency key — the module matches rules by this name.
    required: true
    type: str
  type:
    description:
      - NAT rule type.
      - C(masquerade) hides the source behind the outbound interface IP (many-to-one).
      - C(snat) translates the source address.
      - C(dnat) translates the destination address.
    choices: [masquerade, snat, dnat]
    default: masquerade
    type: str
  src_address:
    description:
      - Source IP or CIDR to match before translation (e.g. C(192.0.2.10) or C(192.0.2.0/24)).
    type: str
    default: ""
  dst_address:
    description:
      - Destination IP or CIDR to match (e.g. C(198.51.100.0/24)).
      - Leave empty to match any destination.
    type: str
    default: ""
  outbound_interface:
    description:
      - UniFi network name whose interface is used as the post-NAT egress interface.
      - The module resolves the human-readable name to the internal C(_id) via
        C(/proxy/network/api/s/{site}/rest/networkconf).
      - Required for C(masquerade); optional for C(source).
    type: str
    default: ""
  translated_src:
    description:
      - For C(type=source) — the specific IP to translate the source address to.
      - Not used for C(masquerade).
    type: str
    default: ""
  enabled:
    description: Whether the rule is active.
    type: bool
    default: true
  logging:
    description: Whether to log packets matching this rule.
    type: bool
    default: false
author:
  - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Masquerade Home Assistant traffic to Generic IoT subnet
  hellqvio86.unifi.unifi_nat_rule:
    host: "192.0.2.1"
    username: "admin"
    password: "secret"
    name: "SNAT Home Assistant to Generic IoT"
    type: masquerade
    src_address: "192.0.2.10"
    dst_address: "198.51.100.0/24"
    outbound_interface: "LAN_IoT"
    enabled: true

- name: Source-NAT to a specific translated address
  hellqvio86.unifi.unifi_nat_rule:
    host: "192.0.2.1"
    username: "admin"
    password: "secret"
    name: "SNAT gateway traffic"
    type: source
    src_address: "198.51.100.0/24"
    dst_address: ""
    translated_src: "203.0.113.5"
    enabled: true

- name: Remove a NAT rule
  hellqvio86.unifi.unifi_nat_rule:
    host: "192.0.2.1"
    username: "admin"
    password: "secret"
    name: "SNAT Home Assistant to Generic IoT"
    src_address: "192.0.2.10"
    state: absent
"""

RETURN = r"""
changed:
    description: Whether a change was applied to the controller.
    type: bool
    returned: always
rule:
    description: Current state of the NAT rule after the operation, or null if deleted.
    type: dict
    returned: always
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    find_resource,
    make_diff,
    resource_has_drift,
    validate_cidr,
    validate_ip_address,
)

_NAT_PATH = "/proxy/network/v2/api/site/{site}/nat"
_NETCONF_PATH = "/proxy/network/api/s/{site}/rest/networkconf"


def _resolve_network_id(module: AnsibleModule, api: UnifiAPI, site: str, name: str) -> str:
    """Resolve a UniFi network name to its internal _id string."""
    if not name:
        return ""
    res, info = api.request(_NETCONF_PATH.format(site=site))
    if info["status"] != 200:
        module.fail_json(msg="Failed to fetch networkconf", info=info)
    networks = api.as_list(res)
    network = find_resource(module, networks, "network", name=name)
    if network is None:
        module.fail_json(msg=f"Network '{name}' not found in networkconf — check the outbound_interface value")
    return str(network["_id"])


def _build_desired(
    name: str,
    rule_type: str,
    src_address: str,
    dst_address: str,
    outbound_network_id: str,
    translated_src: str,
    enabled: bool,
    logging: bool,
) -> dict:
    """Build the desired NAT rule payload."""
    type_upper = rule_type.upper()
    if type_upper == "SOURCE":
        type_upper = "SNAT"

    payload: dict = {
        "description": name,
        "type": type_upper,
        "ip_version": "IPV4",
        "enabled": enabled,
        "logging": logging,
        "setting_preference": "manual",
        "protocol": "ALL",
    }

    if outbound_network_id:
        payload["out_interface"] = outbound_network_id

    if src_address:
        payload["source_filter"] = {
            "address": src_address,
            "filter_type": "ADDRESS_AND_PORT",
            "firewall_group_ids": [],
            "invert_address": False,
            "invert_port": False,
        }
    else:
        payload["source_filter"] = {"filter_type": "NONE"}

    if dst_address:
        payload["destination_filter"] = {
            "address": dst_address,
            "filter_type": "ADDRESS_AND_PORT",
            "firewall_group_ids": [],
            "invert_address": False,
            "invert_port": False,
        }
    else:
        payload["destination_filter"] = {"filter_type": "NONE"}

    return payload


def _rules_differ(current, desired):
    """Return True if any key in desired differs from current (ignoring _id and read-only attributes)."""
    ignored = {"_id", "rule_index", "is_predefined", "exclude", "pppoe_use_base_interface"}
    return resource_has_drift(current, desired, ignored_keys=ignored)


def _find_rule(module, rules, name, rule_id=None):
    """Return the rule dict whose id or description matches, failing if multiple rules match."""
    match = find_resource(module, rules, "NAT rule", name=name, resource_id=rule_id, natural_key_field="description")
    if match is None and name is not None:
        match = find_resource(module, rules, "NAT rule", name=name, resource_id=rule_id, natural_key_field="name")
    return match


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
        type=dict(type="str", choices=["masquerade", "snat", "dnat"], default="masquerade"),
        src_address=dict(type="str", default=""),
        dst_address=dict(type="str", default=""),
        outbound_interface=dict(type="str", default=""),
        translated_src=dict(type="str", default=""),
        enabled=dict(type="bool", default=True),
        logging=dict(type="bool", default=False),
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
    validate_cidr(module, module.params["src_address"], "src_address")
    if module.params.get("dst_address"):
        validate_cidr(module, module.params["dst_address"], "dst_address")
    if module.params.get("translated_src"):
        validate_ip_address(module, module.params["translated_src"], "translated_src")

    site: str = module.params["site"]
    name: str = module.params["name"]
    state: str = module.params["state"]
    nat_path: str = _NAT_PATH.format(site=site)

    outbound_network_id = _resolve_network_id(module, api, site, module.params["outbound_interface"])

    res, info = api.request(nat_path)
    if info["status"] not in [200, 204]:
        module.fail_json(msg="Failed to fetch NAT rules", info=info)

    current = _find_rule(module, api.as_list(res), name, module.params.get("id"))

    # --- absent ---
    if state == "absent":
        if current is None:
            exit_kwargs = {"changed": False, "rule": None}
            if getattr(module, "_diff", False) is True:
                exit_kwargs["diff"] = make_diff({}, {})
            module.exit_json(**exit_kwargs)
            return
        if not module.check_mode:
            del_res, del_info = api.request(f"{nat_path}/{current['_id']}", method="DELETE")
            if del_info["status"] not in [200, 204]:
                module.fail_json(msg="Failed to delete NAT rule", info=del_info, name=name)
                return
        exit_kwargs = {"changed": True, "rule": None}
        if getattr(module, "_diff", False) is True:
            exit_kwargs["diff"] = make_diff(current, {})
        module.exit_json(**exit_kwargs)
        return

    # --- present ---
    desired = _build_desired(
        name=name,
        rule_type=module.params["type"],
        src_address=module.params["src_address"],
        dst_address=module.params["dst_address"],
        outbound_network_id=outbound_network_id,
        translated_src=module.params["translated_src"],
        enabled=module.params["enabled"],
        logging=module.params["logging"],
    )

    if current is not None:
        if not _rules_differ(current, desired):
            exit_kwargs = {"changed": False, "rule": current}
            if getattr(module, "_diff", False) is True:
                exit_kwargs["diff"] = make_diff(current, current)
            module.exit_json(**exit_kwargs)
            return
        payload = {**current, **desired}
        if not module.check_mode:
            res, upd_info = api.request(f"{nat_path}/{current['_id']}", method="PUT", data=payload)
            if upd_info["status"] not in [200, 201]:
                module.fail_json(msg="Failed to update NAT rule", info=upd_info, name=name)
                return
            updated = api.as_list(res)
            result_rule = updated[0] if updated else payload
        else:
            result_rule = payload
        exit_kwargs = {"changed": True, "rule": result_rule}
        if getattr(module, "_diff", False) is True:
            exit_kwargs["diff"] = make_diff(current, result_rule)
        module.exit_json(**exit_kwargs)
        return

    # create
    if not module.check_mode:
        res, crt_info = api.request(nat_path, method="POST", data=desired)
        if crt_info["status"] not in [200, 201]:
            module.fail_json(msg="Failed to create NAT rule", info=crt_info, name=name)
            return
        created = api.as_list(res)
        result_rule = created[0] if created else desired
    else:
        result_rule = desired
    exit_kwargs = {"changed": True, "rule": result_rule}
    if getattr(module, "_diff", False) is True:
        exit_kwargs["diff"] = make_diff({}, result_rule)
    module.exit_json(**exit_kwargs)


if __name__ == "__main__":
    run_module()
