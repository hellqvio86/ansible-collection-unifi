#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_switch_profile
short_description: Manage UniFi switch profiles (logical groups of port overrides)
version_added: "0.0.1"
description:
    - Manage UniFi switch profiles which define a set of port-level overrides for specific switch models.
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
        description: ID of the switch profile.
        type: str
        required: false
    state:
        description: Whether the profile should be present or absent.
        choices: [ present, absent ]
        default: present
        type: str
    name:
        description: Name of the switch profile.
        required: true
        type: str
    model:
        description: Switch model this profile applies to (e.g., USMINI).
        required: false
        type: str
    description:
        description: Description of the switch profile.
        type: str
    port_profile_overrides:
        description: Dictionary mapping port numbers to port profile names.
        type: dict
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Create Switch Profile
  hellqvio86.unifi.unifi_switch_profile:
    name: "Access Switch Profile"
    model: "USMINI"
    port_profile_overrides:
      1: "WAN"
      2: "IoT"
      3: "IoT"
"""

RETURN = r"""
switch_profile:
    description: Configuration of the switch profile.
    type: dict
    returned: always
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    find_resource,
    make_diff,
    resource_has_drift,
)


def _build_desired_payload(module):
    payload = {
        "name": module.params["name"],
    }
    if module.params.get("model") is not None:
        payload["model"] = module.params["model"]
    if module.params.get("description") is not None:
        payload["description"] = module.params["description"]
    if module.params.get("port_profile_overrides") is not None:
        payload["port_profile_overrides"] = module.params["port_profile_overrides"]
    return payload


def _needs_update(existing, desired):
    return resource_has_drift(existing, desired)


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
        model=dict(type="str", required=False),
        description=dict(type="str"),
        port_profile_overrides=dict(type="dict"),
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
    name = module.params["name"]

    # Fetch existing switch profiles
    res, info = api.request(f"/proxy/network/api/s/{site}/rest/switchprofile")
    if info.get("status") != 200:
        module.exit_json(
            changed=False,
            switchprofile_api_supported=False,
            msg="Switch profile API unsupported on this controller; skipped.",
        )
    profiles = api.as_list(res)

    existing = find_resource(module, profiles, "switch profile", name=name, resource_id=module.params.get("id"))

    changed = False
    result_profile = existing

    desired_payload = _build_desired_payload(module)

    if module.params["state"] == "present":
        if not existing:
            changed = True
            if not module.check_mode:
                res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/switchprofile", method="POST", data=desired_payload
                )
                res_list = api.as_list(res)
                result_profile = res_list[0] if res_list else res
                if not result_profile:
                    module.fail_json(msg="Failed to create switch profile", info=info)
            else:
                result_profile = desired_payload
        else:
            if _needs_update(existing, desired_payload):
                changed = True
                if not module.check_mode:
                    res, info = api.request(
                        f"/proxy/network/api/s/{site}/rest/switchprofile/{existing['_id']}",
                        method="PUT",
                        data=desired_payload,
                    )
                    res_list = api.as_list(res)
                    result_profile = res_list[0] if res_list else res
                    if not result_profile:
                        module.fail_json(msg="Failed to update switch profile", info=info)
                else:
                    result_profile = {**existing, **desired_payload}

    elif module.params["state"] == "absent":
        if existing:
            changed = True
            if not module.check_mode:
                del_res, info = api.request(
                    f"/proxy/network/api/s/{site}/rest/switchprofile/{existing['_id']}", method="DELETE"
                )
                if info["status"] not in [200, 204]:
                    module.fail_json(msg="Failed to delete switch profile", info=info)
            result_profile = None

    exit_kwargs = {"changed": changed, "profile": result_profile}
    if getattr(module, "_diff", False) is True:
        before = existing if existing else {}
        after = result_profile if result_profile else {}
        exit_kwargs["diff"] = make_diff(before, after)

    module.exit_json(**exit_kwargs)


if __name__ == "__main__":
    run_module()
