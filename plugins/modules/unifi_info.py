#!/usr/bin/python
# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

DOCUMENTATION = r"""
---
module: unifi_info
short_description: Gather information about UniFi infrastructure
version_added: "0.0.1"
description:
    - Gather details about WiFi networks, firewall groups, zones, policies, and settings from a UniFi controller.
extends_documentation_fragment:
    - hellqvio86.unifi.unifi_transport
options:
    host:
        description: The host of the UniFi controller (IP or FQDN).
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
    gather_subset:
        description: List of subsets to gather.
        type: list
        elements: str
        choices:
            - wifi
            - firewall_groups
            - firewall_zones
            - firewall_policies
            - rsyslog
            - port_profiles
            - devices
            - dhcp_reservations
            - networks
            - system_settings
            - port_forward
        default: [ wifi, firewall_groups, firewall_zones, firewall_policies, rsyslog ]
author:
    - Olof Hellqvist (@hellqvio86)
"""

EXAMPLES = r"""
- name: Gather all UniFi state
  hellqvio86.unifi.unifi_info:
    gather_subset:
      - wifi
      - firewall_groups
      - firewall_zones
      - firewall_policies
      - rsyslog
      - port_profiles
  register: unifi_state

- name: Gather WiFi details
  hellqvio86.unifi.unifi_info:
    gather_subset: ["wifi"]
  register: wifi_state
"""

RETURN = r"""
unifi_info:
    description: Information gathered from the UniFi controller keyed by subset.
    type: dict
    returned: always
"""

import ipaddress

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.hellqvio86.unifi.plugins.module_utils.unifi_api import UnifiAPI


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
        gather_subset=dict(
            type="list",
            elements="str",
            choices=[
                "wifi",
                "firewall_groups",
                "firewall_zones",
                "firewall_policies",
                "rsyslog",
                "port_profiles",
                "devices",
                "dhcp_reservations",
                "networks",
                "system_settings",
                "port_forward",
            ],
            default=["wifi", "firewall_groups", "firewall_zones", "firewall_policies", "rsyslog"],
        ),
    )

    module = AnsibleModule(argument_spec=module_args, supports_check_mode=True)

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

    site = module.params["site"]
    subset = module.params["gather_subset"]
    results = {}

    def request_or_fail(path, context):
        res, info = api.request(path)
        if res is None:
            module.fail_json(msg=f"Failed to fetch {context}", path=path, info=info)
        return res

    # Helper for mapping IDs to Names
    networks_res = request_or_fail(f"/proxy/network/api/s/{site}/rest/networkconf", "networks")
    network_map = {n["_id"]: n["name"] for n in api.as_list(networks_res) if isinstance(n, dict)}

    # Build subnet -> name mapping for clients without network_id
    subnet_map = {}
    for n in api.as_list(networks_res):
        if isinstance(n, dict) and n.get("ip_subnet"):
            try:
                subnet_map[ipaddress.ip_network(n["ip_subnet"], strict=False)] = n["name"]
            except ValueError:
                pass

    if "wifi" in subset:
        res = request_or_fail(f"/proxy/network/api/s/{site}/rest/wlanconf", "wifi networks")
        results["wifi"] = []
        for w in api.as_list(res):
            if not isinstance(w, dict):
                continue
            results["wifi"].append(
                {
                    "name": w.get("name"),
                    "enabled": w.get("enabled"),
                    "security": w.get("security"),
                    "network": network_map.get(w.get("networkconf_id"), "Unknown"),
                    "bands": w.get("wlan_bands"),
                }
            )

    if "firewall_groups" in subset:
        res = request_or_fail(f"/proxy/network/api/s/{site}/rest/firewallgroup", "firewall groups")
        results["firewall_groups"] = []
        for g in api.as_list(res):
            if not isinstance(g, dict):
                continue
            results["firewall_groups"].append(
                {"name": g.get("name"), "type": g.get("group_type"), "members": g.get("group_members")}
            )

    if "firewall_zones" in subset:
        res = request_or_fail(f"/proxy/network/v2/api/site/{site}/firewall/zone", "firewall zones")
        results["firewall_zones"] = []
        for z in api.as_list(res):
            if not isinstance(z, dict):
                continue
            results["firewall_zones"].append(
                {"name": z.get("name"), "networks": [network_map.get(nid, nid) for nid in z.get("network_ids", [])]}
            )

    if "firewall_policies" in subset:
        # Resolve zone IDs for mapping
        zones_res = request_or_fail(f"/proxy/network/v2/api/site/{site}/firewall/zone", "firewall zones")
        zone_map = {z["_id"]: z["name"] for z in api.as_list(zones_res) if isinstance(z, dict)}

        res = request_or_fail(f"/proxy/network/v2/api/site/{site}/firewall-policies", "firewall policies")
        results["firewall_policies"] = []
        for p in api.as_list(res):
            if not isinstance(p, dict):
                continue
            results["firewall_policies"].append(
                {
                    "name": p.get("name"),
                    "action": p.get("action"),
                    "protocol": p.get("protocol"),
                    "index": p.get("index"),
                    "enabled": p.get("enabled"),
                    "source": {
                        "zone": zone_map.get(p.get("source", {}).get("zone_id")),
                        "ips": p.get("source", {}).get("ips", []),
                        "port": p.get("source", {}).get("port"),
                    },
                    "destination": {
                        "zone": zone_map.get(p.get("destination", {}).get("zone_id")),
                        "ips": p.get("destination", {}).get("ips", []),
                        "port": p.get("destination", {}).get("port"),
                    },
                }
            )

    if "rsyslog" in subset:
        res = request_or_fail(f"/proxy/network/api/s/{site}/get/setting", "system settings")
        rsyslog = next((s for s in api.as_list(res) if isinstance(s, dict) and s.get("key") == "rsyslogd"), None)
        if rsyslog:
            results["rsyslog"] = {
                "enabled": rsyslog.get("enabled"),
                "ip": rsyslog.get("ip"),
                "port": rsyslog.get("port"),
                "log_all_contents": rsyslog.get("log_all_contents"),
            }
            siem_res, _siem_info = api.request("/api/system/syslog/settings")
            if isinstance(siem_res, dict) and "senderSettings" in siem_res:
                results["rsyslog"]["siem"] = siem_res

    if "port_profiles" in subset:
        res = request_or_fail(f"/proxy/network/api/s/{site}/rest/portconf", "port profiles")
        results["port_profiles"] = []
        for p in api.as_list(res):
            if not isinstance(p, dict):
                continue
            results["port_profiles"].append(
                {
                    "name": p.get("name"),
                    "native_network": network_map.get(p.get("native_networkconf_id")),
                    "tagged_networks": [network_map.get(nid) for nid in p.get("tagged_networkconf_ids", [])],
                }
            )

    if "devices" in subset:
        res, info = api.request(f"/proxy/network/api/s/{site}/rest/device")
        if res is None and info.get("status") == 404:
            # Some controllers expose devices via stat/device instead of rest/device.
            res = request_or_fail(f"/proxy/network/api/s/{site}/stat/device", "devices")
        elif res is None:
            module.fail_json(
                msg="Failed to fetch devices",
                path=f"/proxy/network/api/s/{site}/rest/device",
                info=info,
            )
        results["devices"] = []
        for d in api.as_list(res):
            if not isinstance(d, dict):
                continue
            results["devices"].append(
                {
                    "name": d.get("name") or d.get("mac"),
                    "mac": d.get("mac"),
                    "ip": d.get("ip"),
                    "model": d.get("model"),
                    "type": d.get("type"),
                    "version": d.get("version"),
                    "adopted": d.get("adopted"),
                    "site_id": d.get("site_id"),
                    "state": d.get("state"),
                    "serial": d.get("serial"),
                    "uptime": d.get("uptime"),
                    "last_seen": d.get("last_seen"),
                }
            )

    if "dhcp_reservations" in subset:
        res = request_or_fail(f"/proxy/network/api/s/{site}/stat/alluser", "dhcp reservations")
        results["dhcp_reservations"] = []
        for c in api.as_list(res):
            if not isinstance(c, dict):
                continue
            if c.get("use_fixedip"):
                network_id = c.get("network_id")
                network = network_map.get(network_id, network_id) if network_id else None

                if not network:
                    fixed_ip = c.get("fixed_ip")
                    if fixed_ip:
                        try:
                            ip_addr = ipaddress.ip_address(fixed_ip)
                            for subnet, net_name in subnet_map.items():
                                if ip_addr in subnet:
                                    network = net_name
                                    break
                        except ValueError:
                            pass

                results["dhcp_reservations"].append(
                    {
                        "mac": c.get("mac"),
                        "name": c.get("name"),
                        "fixed_ip": c.get("fixed_ip"),
                        "network": network,
                    }
                )

    if "networks" in subset:
        results["networks"] = []
        for n in api.as_list(networks_res):
            if not isinstance(n, dict):
                continue
            results["networks"].append(
                {
                    "name": n.get("name"),
                    "purpose": n.get("purpose"),
                    "enabled": n.get("enabled"),
                    "vlan_enabled": n.get("vlan_enabled"),
                    "vlan": n.get("vlan"),
                    "subnet": n.get("ip_subnet"),
                    "dhcpd_enabled": n.get("dhcpd_enabled"),
                    "dhcpd_start": n.get("dhcpd_start"),
                    "dhcpd_stop": n.get("dhcpd_stop"),
                    "dhcpd_leasetime": n.get("dhcpd_leasetime"),
                    "dhcpd_dns_1": n.get("dhcpd_dns_1"),
                    "dhcpd_dns_2": n.get("dhcpd_dns_2"),
                    "dhcpd_ntp_enabled": n.get("dhcpd_ntp_enabled"),
                    "dhcpd_ntp_1": n.get("dhcpd_ntp_1"),
                    "dhcpd_ntp_2": n.get("dhcpd_ntp_2"),
                    "dhcpd_gateway": n.get("dhcpd_gateway"),
                    "domain_name": n.get("domain_name"),
                    "dhcpd_domain_name": n.get("dhcpd_domain_name"),
                    "setting_preference": n.get("setting_preference"),
                    "auto_scale_enabled": n.get("auto_scale_enabled"),
                    "ipv6_interface_type": n.get("ipv6_interface_type"),
                    "ipv6_setting_preference": n.get("ipv6_setting_preference"),
                    "ipv6_pd_interface": n.get("ipv6_pd_interface"),
                    "ipv6_pd_prefixid": n.get("ipv6_pd_prefixid"),
                    "ipv6_pd_auto_prefixid_enabled": n.get("ipv6_pd_auto_prefixid_enabled"),
                    "ipv6_client_address_assignment": n.get("ipv6_client_address_assignment"),
                    "ipv6_ra_enabled": n.get("ipv6_ra_enabled"),
                    "ipv6_ra_priority": n.get("ipv6_ra_priority"),
                    "ipv6_ra_preferred_lifetime": n.get("ipv6_ra_preferred_lifetime"),
                    "dhcpdv6_dns_auto": n.get("dhcpdv6_dns_auto"),
                    "dhcpdv6_dns_1": n.get("dhcpdv6_dns_1"),
                    "dhcpdv6_dns_2": n.get("dhcpdv6_dns_2"),
                    "wan_type_v6": n.get("wan_type_v6"),
                    "ipv6_wan_delegation_type": n.get("ipv6_wan_delegation_type"),
                    "wan_dhcpv6_pd_size_auto": n.get("wan_dhcpv6_pd_size_auto"),
                    "wan_dhcpv6_pd_size": n.get("wan_dhcpv6_pd_size"),
                }
            )

    if "system_settings" in subset:
        res = request_or_fail(f"/proxy/network/api/s/{site}/get/setting", "system settings")
        all_settings = api.as_list(res)
        ntp = next((s for s in all_settings if isinstance(s, dict) and s.get("key") == "ntp"), None)
        mgmt = next((s for s in all_settings if isinstance(s, dict) and s.get("key") == "mgmt"), None)
        results["system_settings"] = {}
        if ntp:
            results["system_settings"]["ntp"] = {
                "server_1": ntp.get("ntp_server_1"),
                "server_2": ntp.get("ntp_server_2"),
                "server_3": ntp.get("ntp_server_3"),
                "server_4": ntp.get("ntp_server_4"),
                "timezone": ntp.get("timezone"),
            }
        if mgmt:
            results["system_settings"]["mgmt"] = {
                "led_enabled": mgmt.get("led_enabled"),
                "led_night_mode_enabled": mgmt.get("led_night_mode_enabled"),
                "led_night_mode_beg_hour": mgmt.get("led_night_mode_beg_hour"),
                "led_night_mode_end_hour": mgmt.get("led_night_mode_end_hour"),
                "ssh_password_enabled": mgmt.get("x_ssh_auth_password_enabled"),
                "ssh_bind_wildcard": mgmt.get("x_ssh_bind_wildcard"),
            }
        switch = next(
            (s for s in all_settings if isinstance(s, dict) and s.get("key") in ("global_switch", "switch")), None
        )
        if switch:
            results["system_settings"]["switch"] = {
                "dhcp_snooping_enabled": switch.get("dhcp_snoop", switch.get("dhcp_snooping_enabled")),
                "flowctrl_enabled": switch.get("flowctrl_enabled"),
                "jumboframe_enabled": switch.get("jumboframe_enabled"),
                "stp_version": switch.get("stp_version"),
                "dot1x_enabled": switch.get("dot1x_portctrl_enabled", switch.get("dot1x_enabled")),
            }

    if "port_forward" in subset:
        res = request_or_fail(f"/proxy/network/api/s/{site}/rest/portforward", "port forward rules")
        results["port_forward"] = []
        for r in api.as_list(res):
            if not isinstance(r, dict):
                continue
            results["port_forward"].append(
                {
                    "name": r.get("name"),
                    "enabled": r.get("enabled"),
                    "protocol": r.get("proto"),
                    "src": r.get("src", ""),
                    "dst_port": r.get("dst_port"),
                    "fwd_port": r.get("fwd_port"),
                    "fwd_ip": r.get("fwd_ip"),
                    "fwd_network": network_map.get(r.get("fwd_network_id")),
                    "log": r.get("log", False),
                }
            )

    module.exit_json(changed=False, unifi_info=results)


if __name__ == "__main__":
    run_module()
