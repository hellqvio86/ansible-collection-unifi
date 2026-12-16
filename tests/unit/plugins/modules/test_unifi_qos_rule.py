from unittest.mock import patch

from ansible_collections.hellqvio86.unifi.plugins.modules.unifi_qos_rule import run_module


def test_qos_rule_create_resolves_wan_network():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "id": None,
        "name": "Critical Apps Prioritization",
        "enabled": True,
        "wan_network": "Internet 1",
        "wan_or_vpn_network": None,
        "objective": "PRIORITIZE",
        "download_burst": "OFF",
        "upload_burst": "OFF",
        "source": {"matching_target": "ANY", "port_matching_type": "ANY"},
        "destination": {"matching_target": "APP", "port_matching_type": "ANY", "app_ids": [393220, 393245]},
        "schedule": {"mode": "ALWAYS"},
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_qos_rule.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_qos_rule.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )

        mock_api.request.side_effect = [
            ([], {"status": 200}),
            ([{"_id": "wan_1", "name": "Internet 1", "purpose": "wan"}], {"status": 200}),
            (
                {
                    "_id": "qos_1",
                    "name": "Critical Apps Prioritization",
                    "enabled": True,
                    "wan_or_vpn_network": "wan_1",
                    "objective": "PRIORITIZE",
                },
                {"status": 201},
            ),
        ]

        run_module()

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        post_call = mock_api.request.call_args_list[2]
        assert post_call[0][0] == "/proxy/network/v2/api/site/default/qos-rules"
        assert post_call[1]["method"] == "POST"
        assert post_call[1]["data"]["wan_or_vpn_network"] == "wan_1"


def test_qos_rule_idempotent_no_change():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "id": None,
        "name": "Critical Apps Prioritization",
        "enabled": True,
        "wan_network": "Internet 1",
        "wan_or_vpn_network": None,
        "objective": "PRIORITIZE",
        "download_burst": "OFF",
        "upload_burst": "OFF",
        "source": {"matching_target": "ANY", "port_matching_type": "ANY"},
        "destination": {"matching_target": "APP", "port_matching_type": "ANY", "app_ids": [393245, 393220]},
        "schedule": {"mode": "ALWAYS"},
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_qos_rule.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_qos_rule.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )

        mock_api.request.side_effect = [
            (
                [
                    {
                        "_id": "qos_1",
                        "name": "Critical Apps Prioritization",
                        "enabled": True,
                        "wan_or_vpn_network": "wan_1",
                        "objective": "PRIORITIZE",
                        "download_burst": "OFF",
                        "upload_burst": "OFF",
                        "source": {"matching_target": "ANY"},
                        "destination": {
                            "matching_target": "APP",
                            "port_matching_type": "ANY",
                            "app_ids": [393220, 393245],
                        },
                        "schedule": {"mode": "ALWAYS"},
                    }
                ],
                {"status": 200},
            ),
            ([{"_id": "wan_1", "name": "Internet 1", "purpose": "wan"}], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        mock_module.exit_json.assert_called_once()
        assert mock_module.exit_json.call_args[1]["changed"] is False
