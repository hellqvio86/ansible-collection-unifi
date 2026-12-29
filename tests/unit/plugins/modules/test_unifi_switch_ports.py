# (c) 2026, Olof Hellqvist (@hellqvio86)
# MIT License (see LICENSE.md)

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from ansible_collections.hellqvio86.unifi.plugins.modules.unifi_switch_ports import run_module


class AnsibleExitJson(Exception):
    def __init__(self, kwargs: dict[str, Any]) -> None:
        self.kwargs = kwargs
        super().__init__("AnsibleExitJson")


class AnsibleFailJson(Exception):
    def __init__(self, kwargs: dict[str, Any]) -> None:
        self.kwargs = kwargs
        super().__init__(kwargs.get("msg", "AnsibleFailJson"))


def _run_mock_module(
    params: dict[str, Any],
    api_mock: MagicMock,
    check_mode: bool = False,
    diff: bool = False,
) -> dict[str, Any]:
    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_switch_ports.AnsibleModule") as mock_mod_cls,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_switch_ports.UnifiAPI") as mock_api_cls,
    ):
        mock_module = MagicMock()
        mock_module.check_mode = check_mode
        mock_module._diff = diff

        result: dict[str, Any] = {}

        def exit_json(**kwargs: Any) -> None:
            result.update(kwargs)
            raise AnsibleExitJson(kwargs)

        def fail_json(**kwargs: Any) -> None:
            result.update(kwargs)
            raise AnsibleFailJson(kwargs)

        mock_module.exit_json.side_effect = exit_json
        mock_module.fail_json.side_effect = fail_json

        def mock_init(argument_spec: dict[str, Any], **kwargs: Any) -> MagicMock:
            merged: dict[str, Any] = {}
            for k, v in argument_spec.items():
                merged[k] = v["default"] if "default" in v else None
            merged.update(params)
            mock_module.params = merged
            mock_module.argument_spec = argument_spec
            return mock_module

        mock_mod_cls.side_effect = mock_init
        mock_api_cls.return_value = api_mock

        try:
            run_module()
        except AnsibleExitJson:
            pass

        return result


def _as_list(payload: Any) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("data"), list):
        return payload["data"]
    return []


SAMPLE_NETWORKS = [
    {"_id": "net_default", "name": "Default"},
    {"_id": "net_corp", "name": "Corporate"},
    {"_id": "net_iot", "name": "IoT"},
    {"_id": "net_guest", "name": "Guest"},
]


def test_switch_ports_missing_identifiers() -> None:
    api_mock = MagicMock()
    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module({"ports": [{"port_idx": 1, "name": "Port 1"}]}, api_mock)
    assert "At least one of 'mac', 'name', or 'ip'" in str(exc_info.value)


def test_switch_ports_invalid_mac_and_ip() -> None:
    api_mock = MagicMock()
    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module({"mac": "not-a-mac", "ports": [{"port_idx": 1}]}, api_mock)
    assert "Invalid MAC address" in str(exc_info.value)

    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module({"ip": "999.999.999.999", "ports": [{"port_idx": 1}]}, api_mock)
    assert "Invalid IP address" in str(exc_info.value)


def test_switch_ports_merge_mode_preserves_unmanaged_ports_and_keys() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "mac": "00:11:22:33:44:55",
        "ip": "192.0.2.10",
        "model": "USW-24-PoE",
        "type": "usw",
        "port_overrides": [
            {
                "port_idx": 1,
                "name": "Old-Port-1",
                "native_networkconf_id": "net_default",
                "poe_mode": "auto",
                "stormctrl_bcast_enabled": True,
                "dot1x_ctrl": "auto",
            },
            {
                "port_idx": 5,
                "name": "Unmanaged-Port-5",
                "native_networkconf_id": "net_iot",
                "poe_mode": "off",
            },
        ],
    }

    params = {
        "name": "Core-Switch-24",
        "purge": False,
        "ports": [
            {
                "port_idx": 1,
                "name": "Uplink-AP",
                "native_network": "Corporate",
                "forward": "customize",
                "tagged_vlan_mgmt": "custom",
                "excluded_networks": ["Guest"],
                "setting_preference": "manual",
                "autoneg": True,
                "flow_control_enabled": False,
                "lldpmed_enabled": True,
                "stp_port_mode": True,
                "stp_bpdu_guard_enabled": True,
                "isolation": False,
                "port_security_enabled": True,
                "port_security_mac_address": ["AA-BB-CC-DD-EE-FF"],
                "multicast_router_mode": "CUSTOM",
                "multicast_router_networks": ["Default", "Corporate"],
            },
            {
                "port_idx": 2,
                "name": "New-Port-2",
                "op_mode": "switch",
                "poe_mode": "off",
            },
        ],
    }

    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [
        ([existing_switch], {"status": 200}),  # GET stat/device
        (SAMPLE_NETWORKS, {"status": 200}),  # GET rest/networkconf
        ([{"_id": "sw_01", "name": "Core-Switch-24"}], {"status": 200}),  # PUT rest/device/sw_01
    ]

    res = _run_mock_module(params, api_mock, diff=True)
    assert res["changed"] is True
    assert api_mock.request.call_count == 3

    put_call = api_mock.request.call_args_list[2]
    assert put_call[0][0] == "/proxy/network/api/s/default/rest/device/sw_01"
    assert put_call[1]["method"] == "PUT"

    overrides = put_call[1]["data"]["port_overrides"]
    assert [o["port_idx"] for o in overrides] == [1, 2, 5]

    p1 = overrides[0]
    assert p1["name"] == "Uplink-AP"
    assert p1["native_networkconf_id"] == "net_corp"
    assert p1["forward"] == "customize"
    assert p1["tagged_vlan_mgmt"] == "custom"
    assert p1["excluded_networkconf_ids"] == ["net_guest"]
    assert p1["setting_preference"] == "manual"
    assert p1["autoneg"] is True
    assert p1["flow_control_enabled"] is False
    assert p1["lldpmed_enabled"] is True
    assert p1["stp_port_mode"] is True
    assert p1["stp_bpdu_guard_enabled"] is True
    assert p1["isolation"] is False
    assert p1["port_security_enabled"] is True
    assert p1["port_security_mac_address"] == ["aa:bb:cc:dd:ee:ff"]
    assert p1["multicast_router_mode"] == "CUSTOM"
    assert p1["multicast_router_networkconf_ids"] == ["net_default", "net_corp"]
    # Undeclared existing keys on managed port 1 must be preserved!
    assert p1["poe_mode"] == "auto"
    assert p1["stormctrl_bcast_enabled"] is True
    assert p1["dot1x_ctrl"] == "auto"

    # Newly added port 2
    p2 = overrides[1]
    assert p2 == {"port_idx": 2, "name": "New-Port-2", "op_mode": "switch", "poe_mode": "off"}

    # Unmanaged port 5 preserved completely untouched
    p5 = overrides[2]
    assert p5 == existing_switch["port_overrides"][1]

    # Per-port diff contains port_1 and port_2, and NOT untouched port_5
    assert "port_1" in res["diff"]["before"]
    assert "port_1" in res["diff"]["after"]
    assert res["diff"]["before"]["port_2"] == {}
    assert res["diff"]["after"]["port_2"] == p2
    assert "port_5" not in res["diff"]["before"]
    assert "port_5" not in res["diff"]["after"]


def test_switch_ports_idempotent_with_unordered_lists_and_mac_case() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "mac": "00:11:22:33:44:55",
        "ip": "192.0.2.10",
        "type": "usw",
        "port_overrides": [
            {
                "port_idx": 1,
                "name": "Uplink",
                "native_networkconf_id": "net_default",
                "excluded_networkconf_ids": ["net_guest", "net_iot"],
                "multicast_router_mode": "CUSTOM",
                "multicast_router_networkconf_ids": ["net_corp", "net_default"],
                "port_security_enabled": True,
                "port_security_mac_address": ["aa:bb:cc:dd:ee:ff", "11:22:33:44:55:66"],
                "setting_preference": "manual",
                "extra_unmanaged_key": "keep-me",
            }
        ],
    }

    params = {
        "mac": "00-11-22-33-44-55",
        "ports": [
            {
                "port_idx": 1,
                "name": "Uplink",
                "native_network": "Default",
                "excluded_networks": ["IoT", "Guest"],
                "multicast_router_mode": "CUSTOM",
                "multicast_router_networks": ["Default", "Corporate"],
                "port_security_enabled": True,
                "port_security_mac_address": ["11:22:33:44:55:66", "AA:BB:CC:DD:EE:FF"],
                "setting_preference": "manual",
            }
        ],
    }

    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [
        ([existing_switch], {"status": 200}),
        (SAMPLE_NETWORKS, {"status": 200}),
    ]

    res = _run_mock_module(params, api_mock, diff=True)
    assert res["changed"] is False
    assert api_mock.request.call_count == 2  # No PUT
    assert res["diff"] == {"before": {}, "after": {}}


def test_switch_ports_setting_preference_drift_detected() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "mac": "00:11:22:33:44:55",
        "ip": "192.0.2.10",
        "type": "usw",
        "port_overrides": [
            {
                "port_idx": 1,
                "name": "Port 1",
                "setting_preference": "auto",
            }
        ],
    }

    params = {
        "ip": "192.0.2.10",
        "ports": [
            {
                "port_idx": 1,
                "setting_preference": "manual",
            }
        ],
    }

    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [
        ([existing_switch], {"status": 200}),
        ([existing_switch], {"status": 200}),
    ]

    res = _run_mock_module(params, api_mock)
    assert res["changed"] is True
    # Notice no networkconf lookup needed when no network fields are specified!
    assert api_mock.request.call_count == 2
    put_call = api_mock.request.call_args_list[1]
    assert put_call[1]["method"] == "PUT"
    assert put_call[1]["data"]["port_overrides"][0]["setting_preference"] == "manual"
    assert put_call[1]["data"]["port_overrides"][0]["name"] == "Port 1"


def test_switch_ports_purge_mode() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "mac": "00:11:22:33:44:55",
        "type": "usw",
        "port_overrides": [
            {"port_idx": 1, "name": "Port 1", "poe_mode": "auto", "stormctrl_bcast_enabled": True},
            {"port_idx": 3, "name": "Unmanaged-3", "poe_mode": "off"},
        ],
    }

    params = {
        "name": "Core-Switch-24",
        "purge": True,
        "ports": [
            {"port_idx": 1, "name": "Port 1", "poe_mode": "auto"},
        ],
    }

    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [
        ([existing_switch], {"status": 200}),
        ([{"_id": "sw_01", "name": "Core-Switch-24"}], {"status": 200}),
    ]

    res = _run_mock_module(params, api_mock, diff=True)
    assert res["changed"] is True
    put_data = api_mock.request.call_args_list[1][1]["data"]
    assert put_data["port_overrides"] == [{"port_idx": 1, "name": "Port 1", "poe_mode": "auto"}]
    assert res["diff"]["before"]["port_3"] == {"port_idx": 3, "name": "Unmanaged-3", "poe_mode": "off"}
    assert res["diff"]["after"]["port_3"] == {}
    assert res["diff"]["before"]["port_1"]["stormctrl_bcast_enabled"] is True
    assert "stormctrl_bcast_enabled" not in res["diff"]["after"]["port_1"]


def test_switch_ports_check_mode_no_put() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "mac": "00:11:22:33:44:55",
        "type": "usw",
        "port_overrides": [{"port_idx": 1, "poe_mode": "auto"}],
    }

    params = {
        "name": "Core-Switch-24",
        "ports": [{"port_idx": 1, "poe_mode": "off"}],
    }

    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [([existing_switch], {"status": 200})]

    res = _run_mock_module(params, api_mock, check_mode=True, diff=True)
    assert res["changed"] is True
    assert api_mock.request.call_count == 1  # Zero mutating calls in check_mode
    assert res["port_overrides"] == [{"port_idx": 1, "poe_mode": "off"}]
    assert res["diff"]["before"]["port_1"]["poe_mode"] == "auto"
    assert res["diff"]["after"]["port_1"]["poe_mode"] == "off"


def test_switch_ports_network_not_found_fails() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "mac": "00:11:22:33:44:55",
        "type": "usw",
        "port_overrides": [],
    }
    params = {
        "name": "Core-Switch-24",
        "ports": [{"port_idx": 1, "native_network": "DoesNotExist"}],
    }

    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [
        ([existing_switch], {"status": 200}),
        (SAMPLE_NETWORKS, {"status": 200}),
    ]

    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module(params, api_mock)
    assert "DoesNotExist" in str(exc_info.value)


def test_switch_ports_switch_not_found_and_ambiguous() -> None:
    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.return_value = ([], {"status": 200})

    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module({"name": "Missing-Switch", "ports": [{"port_idx": 1}]}, api_mock)
    assert "Switch not found" in str(exc_info.value)

    dup_switches = [
        {"_id": "sw_1", "name": "Dup-Switch", "type": "usw"},
        {"_id": "sw_2", "name": "Dup-Switch", "type": "usw"},
    ]
    api_mock.request.return_value = (dup_switches, {"status": 200})
    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module({"name": "Dup-Switch", "ports": [{"port_idx": 1}]}, api_mock)
    assert "Ambiguous resource" in str(exc_info.value)


def test_switch_ports_duplicate_port_idx_and_invalid_port_idx() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "type": "usw",
        "port_overrides": [],
    }
    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.return_value = ([existing_switch], {"status": 200})

    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module(
            {"name": "Core-Switch-24", "ports": [{"port_idx": 1}, {"port_idx": 1}]},
            api_mock,
        )
    assert "Duplicate 'port_idx'" in str(exc_info.value)

    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module(
            {"name": "Core-Switch-24", "ports": [{"port_idx": 0}]},
            api_mock,
        )
    assert "port_idx" in str(exc_info.value)


def test_switch_ports_stat_device_fallback_to_rest_device() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "type": "usw",
        "port_overrides": [{"port_idx": 1, "poe_mode": "off"}],
    }
    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [
        (None, {"status": 404}),  # stat/device fails
        ([existing_switch], {"status": 200}),  # rest/device succeeds
    ]

    res = _run_mock_module(
        {"name": "Core-Switch-24", "ports": [{"port_idx": 1, "poe_mode": "off"}]},
        api_mock,
    )
    assert res["changed"] is False
    assert api_mock.request.call_count == 2


def test_switch_ports_empty_excluded_networks_clears_existing() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "type": "usw",
        "port_overrides": [
            {"port_idx": 1, "excluded_networkconf_ids": ["net_guest"]},
        ],
    }
    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [
        ([existing_switch], {"status": 200}),
        ([{"_id": "sw_01", "port_overrides": [{"port_idx": 1, "excluded_networkconf_ids": []}]}], {"status": 200}),
    ]

    res = _run_mock_module(
        {"name": "Core-Switch-24", "ports": [{"port_idx": 1, "excluded_networks": []}]},
        api_mock,
    )
    assert res["changed"] is True
    assert api_mock.request.call_args_list[1][1]["data"]["port_overrides"] == [
        {"port_idx": 1, "excluded_networkconf_ids": []}
    ]


def test_switch_ports_rejects_non_switch_ap_and_missing_id() -> None:
    ap_device = {
        "_id": "ap_01",
        "name": "Office-AP",
        "mac": "aa:bb:cc:dd:ee:01",
        "type": "uap",
    }
    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.return_value = ([ap_device], {"status": 200})

    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module({"name": "Office-AP", "ports": [{"port_idx": 1, "name": "Port 1"}]}, api_mock)
    assert "not a switch" in str(exc_info.value)

    switch_without_id = {
        "name": "Broken-Switch",
        "mac": "00:11:22:33:44:66",
        "type": "usw",
    }
    api_mock.request.return_value = ([switch_without_id], {"status": 200})

    with pytest.raises(AnsibleFailJson) as exc_info:
        _run_mock_module({"name": "Broken-Switch", "ports": [{"port_idx": 1, "name": "Port 1"}]}, api_mock)
    assert "missing required '_id'" in str(exc_info.value)


def test_switch_ports_purge_reports_dropped_unindexed_entries() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "mac": "00:11:22:33:44:55",
        "type": "usw",
        "port_overrides": [
            {"port_idx": 1, "name": "Port 1"},
            {"name": "Malformed-No-Idx", "poe_mode": "off"},
        ],
    }

    params = {
        "name": "Core-Switch-24",
        "purge": True,
        "ports": [{"port_idx": 1, "name": "Port 1"}],
    }

    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [
        ([existing_switch], {"status": 200}),
        ([{"_id": "sw_01", "port_overrides": [{"port_idx": 1, "name": "Port 1"}]}], {"status": 200}),
    ]

    res = _run_mock_module(params, api_mock, diff=True)
    assert res["changed"] is True
    assert api_mock.request.call_count == 2
    assert res["diff"]["before"]["unindexed_entries"] == [{"name": "Malformed-No-Idx", "poe_mode": "off"}]
    assert res["diff"]["after"]["unindexed_entries"] == []


def test_switch_ports_mac_delimiter_normalization_idempotent() -> None:
    existing_switch = {
        "_id": "sw_01",
        "name": "Core-Switch-24",
        "mac": "00-11-22-33-44-55",
        "type": "usw",
        "port_overrides": [
            {
                "port_idx": 1,
                "port_security_enabled": True,
                "port_security_mac_address": ["AA-BB-CC-DD-EE-FF", "1122.3344.5566"],
            }
        ],
    }

    params = {
        "mac": "00:11:22:33:44:55",
        "ports": [
            {
                "port_idx": 1,
                "port_security_enabled": True,
                "port_security_mac_address": ["11:22:33:44:55:66", "aa:bb:cc:dd:ee:ff"],
            }
        ],
    }

    api_mock = MagicMock()
    api_mock.as_list.side_effect = _as_list
    api_mock.request.side_effect = [([existing_switch], {"status": 200})]

    res = _run_mock_module(params, api_mock, diff=True)
    assert res["changed"] is False
    assert api_mock.request.call_count == 1
    assert res["diff"] == {"before": {}, "after": {}}
