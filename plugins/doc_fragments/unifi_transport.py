# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

from __future__ import annotations


class ModuleDocFragment:
    DOCUMENTATION = r"""
options:
    address_family:
        description:
            - IP address family preference when connecting to the UniFi controller.
            - C(auto) uses interleaved dual-stack (Happy Eyeballs) resolution with fast per-address connect timeouts.
            - C(ipv4) forces IPv4 (AF_INET) connections only.
            - C(ipv6) forces IPv6 (AF_INET6) connections only.
            - Can also be set via the C(UNIFI_ADDRESS_FAMILY) environment variable.
        choices: [ auto, ipv4, ipv6 ]
        default: auto
        type: str
"""
