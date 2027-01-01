#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

from __future__ import annotations

DOCUMENTATION = r"""
---
module: unifi_switch_ports
short_description: Manage direct inline switch port overrides on UniFi switches
version_added: "0.0.42"
description:
    - Configure direct inline C(port_overrides) on UniFi switches without relying on C(portconf) port profiles.
    - Resolves network names to controller C(networkconf) IDs for native VLAN,
      excluded VLANs, and multicast router networks.
    - In default merge mode (C(purge=false)), preserves unmanaged ports and preserves undeclared keys on managed ports.
    - Supports check mode and per-port diff output.
    - Updates the target switch via C(PUT /proxy/network/api/s/{site}/rest/device/{_id}).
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
    mac:
        description:
            - MAC address of the target switch (case-insensitive; accepts colon, dash, or dot delimiters).
            - At least one of C(mac), C(name), or C(ip) must be provided.
        type: str
        required: false
    name:
        description:
            - Name of the target switch.
            - At least one of C(mac), C(name), or C(ip) must be provided.
        type: str
        required: false
    ip:
        description:
            - IP address of the target switch.
            - At least one of C(mac), C(name), or C(ip) must be provided.
        type: str
        required: false
    purge:
        description:
            - When C(false) (merge mode), preserves existing C(port_overrides) entries for ports not listed in C(ports)
              and preserves undeclared attributes on managed ports.
            - When C(true), removes C(port_overrides) entries not listed in C(ports) and replaces managed port entries
              with only the declared attributes.
        type: bool
        default: false
    ports:
        description: List of inline port override configurations keyed by C(port_idx).
        type: list
        elements: dict
        required: true
        suboptions:
            port_idx:
                description: 1-based physical switch port index.
                type: int
                required: true
            name:
                description: Custom port label/name.
                type: str
            native_network:
                description: Name of the native (untagged) network, resolved to C(native_networkconf_id).
                type: str
            forward:
                description: VLAN forwarding mode for the port.
                type: str
                choices: [ all, native, customize, disabled ]
            tagged_vlan_mgmt:
                description: Tagged VLAN management mode for the port.
                type: str
                choices: [ auto, block_all, custom ]
            excluded_networks:
                description:
                    - List of network names to exclude from tagged VLANs on this port.
                    - Resolved to C(excluded_networkconf_ids).
                type: list
                elements: str
            poe_mode:
                description: Power over Ethernet (PoE) output mode for the port.
                type: str
                choices: [ auto, "off", pasv24, passthrough ]
            op_mode:
                description: Operating mode of the switch port.
                type: str
                choices: [ switch, mirror, aggregate ]
            setting_preference:
                description: Controller port configuration preference mode.
                type: str
                choices: [ auto, manual ]
            autoneg:
                description: Enable link speed/duplex auto-negotiation.
                type: bool
            flow_control_enabled:
                description: Enable IEEE 802.3x Ethernet flow control on the port.
                type: bool
            lldpmed_enabled:
                description: Enable LLDP-MED on the port.
                type: bool
            stp_port_mode:
                description: Enable Spanning Tree Protocol (STP) on the port.
                type: bool
            stp_bpdu_guard_enabled:
                description: Enable STP BPDU Guard on the port.
                type: bool
            isolation:
                description: Enable port isolation.
                type: bool
            port_security_enabled:
                description: Enable MAC address allow-list port security.
                type: bool
            port_security_mac_address:
                description: List of allowed client MAC addresses when C(port_security_enabled=true).
                type: list
                elements: str
            multicast_router_mode:
                description: Multicast router port mode.
                type: str
                choices: [ NONE, ALL, CUSTOM ]
            multicast_router_networks:
                description:
                    - List of network names when C(multicast_router_mode=CUSTOM).
                    - Resolved to C(multicast_router_networkconf_ids).
                type: list
                elements: str
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Configure inline port overrides on a switch (merge mode)
  hellqvio86.unifi.unifi_switch_ports:
    name: "Core-Switch-24"
    ports:
      - port_idx: 1
        name: "Uplink-AP"
        native_network: "Default"
        forward: customize
        tagged_vlan_mgmt: custom
        excluded_networks:
          - "Guest"
        poe_mode: auto
        setting_preference: manual
      - port_idx: 2
        name: "Workstation"
        native_network: "Corporate"
        forward: native
        tagged_vlan_mgmt: block_all
        poe_mode: "off"
        stp_port_mode: true
        stp_bpdu_guard_enabled: true
        lldpmed_enabled: true

- name: Authoritatively manage all port overrides on a switch by MAC
  hellqvio86.unifi.unifi_switch_ports:
    mac: "00:11:22:33:44:55"
    purge: true
    ports:
      - port_idx: 1
        name: "Trunk"
        native_network: "Default"
        forward: all
        tagged_vlan_mgmt: auto
"""

RETURN = r"""
changed:
    description: Whether any switch port overrides were modified.
    type: bool
    returned: always
port_overrides:
    description: The resulting list of C(port_overrides) on the switch.
    type: list
    elements: dict
    returned: always
switch:
    description: Identifying details of the targeted switch.
    type: dict
    returned: always
"""

import copy
import re
from typing import Any

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import (
    UnifiAPI,
    canonical_compare,
    make_diff,
    validate_ip_address,
    validate_mac_address,
)

_DIRECT_PORT_FIELDS: tuple[str, ...] = (
    "name",
    "forward",
    "tagged_vlan_mgmt",
    "poe_mode",
    "op_mode",
    "setting_preference",
    "autoneg",
    "flow_control_enabled",
    "lldpmed_enabled",
    "stp_port_mode",
    "stp_bpdu_guard_enabled",
    "isolation",
    "port_security_enabled",
    "multicast_router_mode",
)

_EMPTY_EQUIVALENT_LIST_FIELDS: frozenset[str] = frozenset(
    {
        "excluded_networkconf_ids",
        "multicast_router_networkconf_ids",
        "port_security_mac_address",
    }
)

_SWITCH_SUMMARY_FIELDS: tuple[str, ...] = ("_id", "name", "mac", "ip", "model", "type")

_SWITCH_DEVICE_TYPES: frozenset[str] = frozenset({"usw", "udm"})


def _normalize_mac_str(val: str) -> str:
    """Normalize a MAC address string to lowercase colon-separated form when valid, else strip/lower."""
    cleaned = val.strip().lower()
    hex_only = re.sub(r"[:\-.]", "", cleaned)
    if len(hex_only) == 12 and all(c in "0123456789abcdef" for c in hex_only):
        return ":".join(hex_only[i : i + 2] for i in range(0, 12, 2))
    return cleaned


def _is_switch_capable(dev: dict[str, Any]) -> bool:
    """Return True if the device is a switch or has switch port tables/overrides."""
    if dev.get("type") in _SWITCH_DEVICE_TYPES:
        return True
    if isinstance(dev.get("port_table"), list) and len(dev["port_table"]) > 0:
        return True
    if isinstance(dev.get("port_overrides"), list) and len(dev["port_overrides"]) > 0:
        return True
    return False


def _fetch_devices(api: UnifiAPI, site: str) -> tuple[list[Any] | None, dict[str, Any]]:
    """Fetch devices from stat/device with fallback to rest/device."""
    res, info = api.request(f"/proxy/network/api/s/{site}/stat/device")
    if info.get("status") == 200:
        return api.as_list(res), info
    res, info = api.request(f"/proxy/network/api/s/{site}/rest/device")
    if info.get("status") == 200:
        return api.as_list(res), info
    return None, info


def _find_target_switch(
    module: AnsibleModule,
    devices: list[Any],
    mac: str | None,
    name: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Find a single matching switch-capable device by all provided identifiers (mac, name, ip)."""
    norm_mac = _normalize_mac_str(mac) if mac else None
    matches: list[dict[str, Any]] = []
    for dev in devices:
        if not isinstance(dev, dict):
            continue
        if norm_mac and _normalize_mac_str(str(dev.get("mac", ""))) != norm_mac:
            continue
        if name and dev.get("name") != name:
            continue
        if ip and dev.get("ip") != ip:
            continue
        matches.append(dev)

    if len(matches) > 1:
        module.fail_json(msg="Ambiguous resource: multiple switches match the provided identifiers")
    if not matches:
        ident = ", ".join(f"{k}={v!r}" for k, v in (("mac", mac), ("name", name), ("ip", ip)) if v is not None)
        module.fail_json(msg=f"Switch not found with provided identifiers ({ident})")

    target = matches[0]
    if not _is_switch_capable(target):
        dev_label = target.get("name") or target.get("mac") or "unknown"
        module.fail_json(
            msg=(
                f"Device '{dev_label}' (type={target.get('type')!r}) is not a switch and does not "
                "expose switch port tables/overrides."
            )
        )
    if not target.get("_id"):
        dev_label = target.get("name") or target.get("mac") or "unknown"
        module.fail_json(msg=f"Matched switch '{dev_label}' is missing required '_id' identifier.")

    return target


def _build_network_map(module: AnsibleModule, networks: list[Any]) -> dict[str, str]:
    """Build a unique network name -> _id mapping from controller networkconf objects."""
    net_map: dict[str, str] = {}
    for net in networks:
        if not isinstance(net, dict):
            continue
        net_name = net.get("name")
        net_id = net.get("_id")
        if net_name and net_id:
            if net_name in net_map:
                module.fail_json(msg=f"Ambiguous resource: multiple networks found with name '{net_name}'")
            net_map[net_name] = net_id
    return net_map


def _resolve_network_name(
    module: AnsibleModule, net_map: dict[str, str], net_name: str, port_idx: int, field_name: str
) -> str:
    """Resolve a network name to its controller networkconf _id."""
    net_id = net_map.get(net_name)
    if not net_id:
        module.fail_json(msg=f"Network '{net_name}' specified in '{field_name}' for port {port_idx} not found")
    return net_id


def _normalize_port_value(key: str, value: Any) -> Any:
    """Normalize port override values for canonical drift comparison."""
    if key == "port_security_mac_address" and isinstance(value, list):
        return [_normalize_mac_str(str(m)) for m in value]
    if key in _EMPTY_EQUIVALENT_LIST_FIELDS and value is None:
        return []
    return value


def _port_field_matches(key: str, existing_val: Any, desired_val: Any) -> bool:
    """Compare an existing port override field value against a desired value."""
    norm_existing = _normalize_port_value(key, existing_val)
    norm_desired = _normalize_port_value(key, desired_val)
    return canonical_compare(norm_existing, norm_desired, sort_lists=True)


def _port_override_exact_match(existing: dict[str, Any], desired: dict[str, Any]) -> bool:
    """Return True if existing port override matches desired exactly (used in purge mode)."""
    if set(existing.keys()) != set(desired.keys()):
        return False
    return all(_port_field_matches(k, existing.get(k), v) for k, v in desired.items())


def _build_desired_port_overrides(
    module: AnsibleModule,
    ports_param: list[dict[str, Any]],
    net_map: dict[str, str],
) -> list[dict[str, Any]]:
    """Validate and translate user-supplied port dicts into UniFi port_overrides dicts."""
    seen_indices: set[int] = set()
    desired_ports: list[dict[str, Any]] = []

    for port_cfg in ports_param:
        if not isinstance(port_cfg, dict):
            module.fail_json(msg=f"Each entry in 'ports' must be a dict, got {type(port_cfg).__name__}")

        port_idx = port_cfg.get("port_idx")
        if isinstance(port_idx, bool) or not isinstance(port_idx, int) or port_idx < 1:
            module.fail_json(msg=f"Each port entry must specify an integer 'port_idx' >= 1, got {port_idx!r}")
        if port_idx in seen_indices:
            module.fail_json(msg=f"Duplicate 'port_idx' {port_idx} specified in 'ports'")
        seen_indices.add(port_idx)

        entry: dict[str, Any] = {"port_idx": port_idx}

        for field in _DIRECT_PORT_FIELDS:
            val = port_cfg.get(field)
            if val is not None:
                entry[field] = val

        native_net = port_cfg.get("native_network")
        if native_net is not None:
            entry["native_networkconf_id"] = _resolve_network_name(
                module, net_map, native_net, port_idx, "native_network"
            )

        excluded_nets = port_cfg.get("excluded_networks")
        if excluded_nets is not None:
            entry["excluded_networkconf_ids"] = [
                _resolve_network_name(module, net_map, n, port_idx, "excluded_networks") for n in excluded_nets
            ]

        mcast_nets = port_cfg.get("multicast_router_networks")
        if mcast_nets is not None:
            entry["multicast_router_networkconf_ids"] = [
                _resolve_network_name(module, net_map, n, port_idx, "multicast_router_networks") for n in mcast_nets
            ]

        port_sec_macs = port_cfg.get("port_security_mac_address")
        if port_sec_macs is not None:
            entry["port_security_mac_address"] = [
                validate_mac_address(module, m, f"ports[{port_idx}].port_security_mac_address") for m in port_sec_macs
            ]

        desired_ports.append(entry)

    return desired_ports


def _reconcile_port_overrides(
    existing_overrides: list[dict[str, Any]],
    desired_ports: list[dict[str, Any]],
    purge: bool,
) -> tuple[bool, list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Compute reconciled port_overrides list and per-port before/after diffs."""
    existing_by_idx: dict[int, dict[str, Any]] = {}
    passthrough_entries: list[dict[str, Any]] = []
    for entry in existing_overrides:
        if (
            isinstance(entry, dict)
            and isinstance(entry.get("port_idx"), int)
            and not isinstance(entry.get("port_idx"), bool)
        ):
            existing_by_idx[entry["port_idx"]] = copy.deepcopy(entry)
        elif isinstance(entry, dict):
            passthrough_entries.append(copy.deepcopy(entry))

    desired_by_idx: dict[int, dict[str, Any]] = {p["port_idx"]: p for p in desired_ports}

    changed = False
    before_diff: dict[str, Any] = {}
    after_diff: dict[str, Any] = {}
    result_by_idx: dict[int, dict[str, Any]] = {}

    if purge:
        # Remove unmanaged ports
        for port_idx in sorted(existing_by_idx.keys()):
            if port_idx not in desired_by_idx:
                changed = True
                before_diff[f"port_{port_idx}"] = existing_by_idx[port_idx]
                after_diff[f"port_{port_idx}"] = {}

        if passthrough_entries:
            changed = True
            before_diff["unindexed_entries"] = passthrough_entries
            after_diff["unindexed_entries"] = []

        # Replace managed ports with exact declared attributes
        for port_idx in sorted(desired_by_idx.keys()):
            desired_entry = copy.deepcopy(desired_by_idx[port_idx])
            existing_entry = existing_by_idx.get(port_idx)
            result_by_idx[port_idx] = desired_entry
            if existing_entry is None:
                changed = True
                before_diff[f"port_{port_idx}"] = {}
                after_diff[f"port_{port_idx}"] = desired_entry
            elif not _port_override_exact_match(existing_entry, desired_entry):
                changed = True
                before_diff[f"port_{port_idx}"] = existing_entry
                after_diff[f"port_{port_idx}"] = desired_entry
    else:
        # Merge mode: preserve all unmanaged ports and preserve undeclared keys on managed ports
        result_by_idx = copy.deepcopy(existing_by_idx)
        for port_idx in sorted(desired_by_idx.keys()):
            desired_entry = desired_by_idx[port_idx]
            existing_entry = existing_by_idx.get(port_idx)
            if existing_entry is None:
                new_entry = copy.deepcopy(desired_entry)
                result_by_idx[port_idx] = new_entry
                changed = True
                before_diff[f"port_{port_idx}"] = {}
                after_diff[f"port_{port_idx}"] = new_entry
            else:
                port_drifted = any(
                    not _port_field_matches(k, existing_entry.get(k), v)
                    for k, v in desired_entry.items()
                    if k != "port_idx"
                )
                if port_drifted:
                    merged_entry = {**existing_entry, **copy.deepcopy(desired_entry)}
                    result_by_idx[port_idx] = merged_entry
                    changed = True
                    before_diff[f"port_{port_idx}"] = existing_entry
                    after_diff[f"port_{port_idx}"] = merged_entry

    reconciled = [result_by_idx[idx] for idx in sorted(result_by_idx.keys())]
    if not purge and passthrough_entries:
        reconciled.extend(passthrough_entries)

    return changed, reconciled, before_diff, after_diff


def _summarize_switch(device: dict[str, Any]) -> dict[str, Any]:
    """Return safe summary fields for the targeted switch."""
    return {k: device[k] for k in _SWITCH_SUMMARY_FIELDS if k in device}


def run_module() -> None:
    """Execute unifi_switch_ports module logic."""
    port_options: dict[str, Any] = dict(
        port_idx=dict(type="int", required=True),
        name=dict(type="str", required=False),
        native_network=dict(type="str", required=False),
        forward=dict(type="str", choices=["all", "native", "customize", "disabled"], required=False),
        tagged_vlan_mgmt=dict(type="str", choices=["auto", "block_all", "custom"], required=False),
        excluded_networks=dict(type="list", elements="str", required=False),
        poe_mode=dict(type="str", choices=["auto", "off", "pasv24", "passthrough"], required=False),
        op_mode=dict(type="str", choices=["switch", "mirror", "aggregate"], required=False),
        setting_preference=dict(type="str", choices=["auto", "manual"], required=False),
        autoneg=dict(type="bool", required=False),
        flow_control_enabled=dict(type="bool", required=False),
        lldpmed_enabled=dict(type="bool", required=False),
        stp_port_mode=dict(type="bool", required=False),
        stp_bpdu_guard_enabled=dict(type="bool", required=False),
        isolation=dict(type="bool", required=False),
        port_security_enabled=dict(type="bool", required=False),
        port_security_mac_address=dict(type="list", elements="str", required=False),
        multicast_router_mode=dict(type="str", choices=["NONE", "ALL", "CUSTOM"], required=False),
        multicast_router_networks=dict(type="list", elements="str", required=False),
    )

    module_args: dict[str, Any] = dict(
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
        mac=dict(type="str", required=False),
        name=dict(type="str", required=False),
        ip=dict(type="str", required=False),
        purge=dict(type="bool", default=False),
        ports=dict(type="list", elements="dict", required=True, options=port_options),
    )

    module = AnsibleModule(argument_spec=module_args, supports_check_mode=True)

    mac_param: str | None = module.params.get("mac")
    name_param: str | None = module.params.get("name")
    ip_param: str | None = module.params.get("ip")
    purge: bool = bool(module.params.get("purge", False))
    ports_param: list[dict[str, Any]] = module.params.get("ports") or []

    if not any([mac_param, name_param, ip_param]):
        module.fail_json(msg="At least one of 'mac', 'name', or 'ip' must be specified to identify the switch")

    norm_mac: str | None = validate_mac_address(module, mac_param, "mac") if mac_param else None
    norm_ip: str | None = validate_ip_address(module, ip_param, "ip") if ip_param else None

    api = UnifiAPI(
        module,
        module.params.get("host"),
        module.params.get("username"),
        module.params.get("password"),
        module.params.get("validate_certs"),
        module.params.get("unifi_session_cookie"),
        module.params.get("unifi_csrf_token"),
        ca_path=module.params.get("ca_path"),
        api_key=module.params.get("api_key"),
    )
    api.login()

    site: str = module.params["site"]

    devices, dev_info = _fetch_devices(api, site)
    if devices is None:
        module.fail_json(msg="Failed to fetch devices from controller", info=dev_info)

    target = _find_target_switch(module, devices, norm_mac, name_param, norm_ip)

    needs_networks = any(
        isinstance(p, dict)
        and (
            p.get("native_network") is not None
            or bool(p.get("excluded_networks"))
            or bool(p.get("multicast_router_networks"))
        )
        for p in ports_param
    )

    net_map: dict[str, str] = {}
    if needs_networks:
        nets_res, nets_info = api.request(f"/proxy/network/api/s/{site}/rest/networkconf")
        if nets_info.get("status") != 200:
            module.fail_json(msg="Failed to fetch networks from controller", info=nets_info)
        net_map = _build_network_map(module, api.as_list(nets_res))

    desired_ports = _build_desired_port_overrides(module, ports_param, net_map)
    existing_overrides = target.get("port_overrides") or []

    changed, reconciled_overrides, before_diff, after_diff = _reconcile_port_overrides(
        existing_overrides, desired_ports, purge=purge
    )

    result_overrides = reconciled_overrides
    if changed and not module.check_mode:
        switch_id = target["_id"]
        put_res, put_info = api.request(
            f"/proxy/network/api/s/{site}/rest/device/{switch_id}",
            method="PUT",
            data={"port_overrides": reconciled_overrides},
        )
        if put_info.get("status") not in (200, 201):
            module.fail_json(msg="Failed to update switch port overrides", info=put_info)
        res_list = api.as_list(put_res)
        updated_dev = res_list[0] if res_list else put_res
        if isinstance(updated_dev, dict):
            target = updated_dev
            if isinstance(updated_dev.get("port_overrides"), list):
                result_overrides = updated_dev["port_overrides"]

    exit_kwargs: dict[str, Any] = {
        "changed": changed,
        "port_overrides": result_overrides,
        "switch": _summarize_switch(target),
    }
    if getattr(module, "_diff", False) is True:
        exit_kwargs["diff"] = make_diff(before_diff, after_diff)

    module.exit_json(**exit_kwargs)


def main() -> None:
    """Entry point for unifi_switch_ports."""
    run_module()


if __name__ == "__main__":
    main()
