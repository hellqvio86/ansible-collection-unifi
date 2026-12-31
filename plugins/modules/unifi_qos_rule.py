#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

from __future__ import annotations

DOCUMENTATION = r"""
---
module: unifi_qos_rule
short_description: Manage UniFi v2 QoS / Application Prioritization rules
version_added: "0.0.35"
description:
    - Create, update, or remove QoS rules (such as application prioritization or bandwidth limits)
      on a UniFi Network controller.
    - Uses the UniFi Network v2 API endpoint C(/proxy/network/v2/api/site/{site}/qos-rules).
extends_documentation_fragment:
    - hellqvio86.unifi.unifi_transport
options:
    host:
        description: The host or IP address of the UniFi controller.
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
        description: Whether the QoS rule should be present or absent.
        choices: [ present, absent ]
        default: present
        type: str
    id:
        description: Explicit QoS rule ID for targeting or renaming.
        required: false
        type: str
    name:
        description: Name of the QoS rule.
        required: true
        type: str
    enabled:
        description: Whether the QoS rule is enabled.
        default: true
        type: bool
    wan_network:
        description:
            - Name of the WAN or VPN network (e.g. C(Internet 1)) to apply the QoS rule to.
            - Automatically resolved to its UniFi network ID via C(rest/networkconf).
        required: false
        type: str
    wan_or_vpn_network:
        description:
            - Explicit UniFi WAN/VPN network ID. Overrides C(wan_network) if both are provided.
        required: false
        type: str
    objective:
        description: QoS objective (e.g. C(PRIORITIZE) or C(LIMIT)).
        choices: [ PRIORITIZE, LIMIT ]
        default: PRIORITIZE
        type: str
    download_burst:
        description: Download burst mode.
        choices: [ "OFF", "ON" ]
        default: "OFF"
        type: str
    upload_burst:
        description: Upload burst mode.
        choices: [ "OFF", "ON" ]
        default: "OFF"
        type: str
    source:
        description:
            - "Source traffic matcher dictionary (e.g. C(matching_target=ANY))."
        type: dict
        default:
            matching_target: ANY
            port_matching_type: ANY
    destination:
        description:
            - "Destination traffic matcher dictionary (e.g. C(matching_target=APP) with C(app_ids))."
        type: dict
        required: false
    schedule:
        description:
            - "Schedule configuration dictionary (e.g. C(mode=ALWAYS))."
        type: dict
        default:
            mode: ALWAYS
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Prioritize critical video conferencing apps on primary WAN
  hellqvio86.unifi.unifi_qos_rule:
    host: "192.0.2.1"
    username: "admin"
    password: "password"
    name: "Critical Apps Prioritization"
    enabled: true
    wan_network: "Internet 1"
    objective: "PRIORITIZE"
    download_burst: "OFF"
    upload_burst: "OFF"
    source:
      matching_target: "ANY"
      port_matching_type: "ANY"
    destination:
      matching_target: "APP"
      port_matching_type: "ANY"
      app_ids: [393220, 393245, 393253]
    schedule:
      mode: "ALWAYS"
    state: present
"""

RETURN = r"""
changed:
    description: Whether the QoS rule was created, updated, or deleted.
    type: bool
    returned: always
qos_rule:
    description: Current state of the QoS rule.
    type: dict
    returned: always
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    find_resource,
    make_diff,
)


def _normalize_matcher(matcher: dict | None) -> dict:
    if not isinstance(matcher, dict):
        return {}
    out = dict(matcher)
    if "app_ids" in out and isinstance(out["app_ids"], list):
        out["app_ids"] = sorted(out["app_ids"])
    # UniFi omits port_matching_type: ANY in GET responses for source matchers
    if out.get("port_matching_type") == "ANY" and out.get("matching_target") == "ANY":
        out.pop("port_matching_type", None)
    return out


def _rule_has_drift(existing: dict, desired: dict) -> bool:
    for key in ("name", "enabled", "wan_or_vpn_network", "objective", "download_burst", "upload_burst"):
        if desired.get(key) is not None and existing.get(key) != desired.get(key):
            return True
    if desired.get("schedule") is not None:
        if (existing.get("schedule") or {}) != desired["schedule"]:
            return True
    if desired.get("source") is not None:
        if _normalize_matcher(existing.get("source")) != _normalize_matcher(desired["source"]):
            return True
    if desired.get("destination") is not None:
        if _normalize_matcher(existing.get("destination")) != _normalize_matcher(desired["destination"]):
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
        state=dict(type="str", choices=["present", "absent"], default="present"),
        id=dict(type="str", required=False),
        name=dict(type="str", required=True),
        enabled=dict(type="bool", default=True),
        wan_network=dict(type="str", required=False),
        wan_or_vpn_network=dict(type="str", required=False),
        objective=dict(type="str", choices=["PRIORITIZE", "LIMIT"], default="PRIORITIZE"),
        download_burst=dict(type="str", choices=["OFF", "ON"], default="OFF"),
        upload_burst=dict(type="str", choices=["OFF", "ON"], default="OFF"),
        source=dict(type="dict", default={"matching_target": "ANY", "port_matching_type": "ANY"}),
        destination=dict(type="dict", required=False),
        schedule=dict(type="dict", default={"mode": "ALWAYS"}),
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
    base_url = f"/proxy/network/v2/api/site/{site}/qos-rules"

    res, info = api.request(base_url)
    if res is None or info["status"] != 200:
        module.fail_json(msg="Failed to fetch QoS rules", info=info)
    rules = api.as_list(res)

    existing = find_resource(
        module, rules, "QoS rule", name=module.params["name"], resource_id=module.params.get("id")
    )

    changed = False
    result_rule = existing

    if module.params["state"] == "present":
        wan_id = module.params.get("wan_or_vpn_network")
        if not wan_id and module.params.get("wan_network"):
            net_res, net_info = api.request(f"/proxy/network/api/s/{site}/rest/networkconf")
            if net_res is None:
                module.fail_json(msg="Failed to fetch networks for QoS rule", info=net_info)
            net_obj = find_resource(module, api.as_list(net_res), "network", name=module.params["wan_network"])
            if not net_obj:
                module.fail_json(msg=f"WAN/VPN network '{module.params['wan_network']}' not found on controller")
            wan_id = net_obj["_id"]

        desired_payload = {
            "enabled": module.params["enabled"],
            "name": module.params["name"],
            "source": module.params["source"],
            "schedule": module.params["schedule"],
            "objective": module.params["objective"],
            "download_burst": module.params["download_burst"],
            "upload_burst": module.params["upload_burst"],
        }
        if wan_id:
            desired_payload["wan_or_vpn_network"] = wan_id
        if module.params.get("destination") is not None:
            desired_payload["destination"] = module.params["destination"]

        if not existing:
            changed = True
            if not module.check_mode:
                post_res, post_info = api.request(base_url, method="POST", data=desired_payload)
                if not post_res or post_info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to create QoS rule", info=post_info)
                res_list = api.as_list(post_res)
                result_rule = res_list[0] if res_list else post_res
            else:
                result_rule = desired_payload
        elif _rule_has_drift(existing, desired_payload):
            changed = True
            update_payload = {"_id": existing["_id"], **desired_payload}
            if not module.check_mode:
                put_res, put_info = api.request(
                    f"{base_url}/{existing['_id']}",
                    method="PUT",
                    data=update_payload,
                )
                if not put_res or put_info["status"] not in [200, 201]:
                    module.fail_json(msg="Failed to update QoS rule", info=put_info)
                res_list = api.as_list(put_res)
                result_rule = res_list[0] if res_list else put_res
            else:
                result_rule = {**existing, **desired_payload}

    elif module.params["state"] == "absent":
        if existing:
            changed = True
            if not module.check_mode:
                del_res, del_info = api.request(f"{base_url}/{existing['_id']}", method="DELETE")
                if del_info["status"] not in [200, 204] and del_res is None:
                    module.fail_json(msg="Failed to delete QoS rule", info=del_info)
                elif del_info["status"] not in [200, 204]:
                    module.fail_json(msg="Failed to delete QoS rule", info=del_info)
            result_rule = None

    exit_kwargs = {"changed": changed, "qos_rule": result_rule or {}}
    if getattr(module, "_diff", False) is True:
        exit_kwargs["diff"] = make_diff(existing or {}, result_rule or {})

    module.exit_json(**exit_kwargs)


if __name__ == "__main__":
    run_module()
