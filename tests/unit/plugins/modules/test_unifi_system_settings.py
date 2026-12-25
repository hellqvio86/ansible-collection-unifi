from unittest.mock import patch

from ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings import run_module


def test_system_settings_ntp_create():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": {
            "server_1": "0.pool.ntp.org",
            "server_2": "1.pool.ntp.org",
            "server_3": "",
            "server_4": "",
            "timezone": "Europe/Stockholm",
        },
        "mgmt": None,
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
            ([{"_id": "ntp1", "key": "ntp", "ntp_server_1": "", "ntp_server_2": "", "timezone": ""}], {"status": 200}),
            (
                [
                    {
                        "_id": "ntp1",
                        "key": "ntp",
                        "ntp_server_1": "0.pool.ntp.org",
                        "ntp_server_2": "1.pool.ntp.org",
                        "timezone": "Europe/Stockholm",
                    }
                ],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        put_call = mock_api.request.call_args_list[1]
        assert put_call[1]["method"] == "PUT"
        assert put_call[1]["data"]["ntp_server_1"] == "0.pool.ntp.org"
        assert put_call[1]["data"]["timezone"] == "Europe/Stockholm"

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_system_settings_ntp_no_change():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": {
            "server_1": "0.pool.ntp.org",
            "timezone": "Europe/Stockholm",
        },
        "mgmt": None,
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
                [{"_id": "ntp1", "key": "ntp", "ntp_server_1": "0.pool.ntp.org", "timezone": "Europe/Stockholm"}],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 1
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is False


def test_system_settings_mgmt_disable_led():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": None,
        "mgmt": {
            "led_enabled": False,
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
            ([{"_id": "mgmt1", "key": "mgmt", "led_enabled": True}], {"status": 200}),
            ([{"_id": "mgmt1", "key": "mgmt", "led_enabled": False}], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        put_call = mock_api.request.call_args_list[1]
        assert put_call[1]["data"]["led_enabled"] is False
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_system_settings_mgmt_ssh():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": None,
        "mgmt": {
            "ssh_password_enabled": False,
            "ssh_bind_wildcard": True,
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
                [{"_id": "mgmt1", "key": "mgmt", "x_ssh_auth_password_enabled": True, "x_ssh_bind_wildcard": False}],
                {"status": 200},
            ),
            (
                [{"_id": "mgmt1", "key": "mgmt", "x_ssh_auth_password_enabled": False, "x_ssh_bind_wildcard": True}],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        put_call = mock_api.request.call_args_list[1]
        assert put_call[1]["data"]["x_ssh_auth_password_enabled"] is False
        assert put_call[1]["data"]["x_ssh_bind_wildcard"] is True
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_system_settings_both():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": {
            "server_1": "0.pool.ntp.org",
            "timezone": "Europe/Stockholm",
        },
        "mgmt": {
            "led_enabled": False,
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
                    {"_id": "ntp1", "key": "ntp", "ntp_server_1": "", "timezone": ""},
                    {"_id": "mgmt1", "key": "mgmt", "led_enabled": True},
                ],
                {"status": 200},
            ),
            (
                [{"_id": "ntp1", "key": "ntp", "ntp_server_1": "0.pool.ntp.org", "timezone": "Europe/Stockholm"}],
                {"status": 200},
            ),
            ([{"_id": "mgmt1", "key": "mgmt", "led_enabled": False}], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 3
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert "ntp" in kwargs["settings"]
        assert "mgmt" in kwargs["settings"]


def test_system_settings_check_mode():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": {
            "server_1": "0.pool.ntp.org",
            "timezone": "Europe/Stockholm",
        },
        "mgmt": None,
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = True
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )

        mock_api.request.side_effect = [
            ([{"_id": "ntp1", "key": "ntp", "ntp_server_1": "", "timezone": ""}], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 1
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert "ntp" in kwargs["settings"]


def test_system_settings_ntp_not_found():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": {
            "server_1": "0.pool.ntp.org",
        },
        "mgmt": None,
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
            ([{"_id": "mgmt1", "key": "mgmt", "led_enabled": True}], {"status": 200}),
        ]

        import pytest

        with pytest.raises(Exception, match="fail_json"):
            run_module()

        mock_module.fail_json.assert_called_once()
        args = mock_module.fail_json.call_args[1]
        assert "NTP" in args["msg"]


def test_system_settings_switch_update():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": None,
        "mgmt": None,
        "switch": {
            "dhcp_snooping_enabled": True,
            "flowctrl_enabled": False,
            "jumboframe_enabled": True,
            "stp_version": "rstp",
            "dot1x_enabled": False,
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
                        "_id": "sw1",
                        "key": "global_switch",
                        "dhcp_snoop": False,
                        "flowctrl_enabled": False,
                        "jumboframe_enabled": False,
                        "stp_version": "stp",
                    }
                ],
                {"status": 200},
            ),
            (
                [
                    {
                        "_id": "sw1",
                        "key": "global_switch",
                        "dhcp_snoop": True,
                        "flowctrl_enabled": False,
                        "jumboframe_enabled": True,
                        "stp_version": "rstp",
                        "dot1x_portctrl_enabled": False,
                    }
                ],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        put_call = mock_api.request.call_args_list[1]
        assert put_call[0][0] == "/proxy/network/api/s/default/set/setting/global_switch/sw1"
        assert put_call[1]["method"] == "PUT"
        assert put_call[1]["data"]["dhcp_snoop"] is True
        assert put_call[1]["data"]["jumboframe_enabled"] is True
        assert put_call[1]["data"]["stp_version"] == "rstp"

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert kwargs["settings"]["switch"]["dhcp_snoop"] is True


def test_system_settings_switch_no_change():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": None,
        "mgmt": None,
        "switch": {
            "dhcp_snooping_enabled": True,
            "flowctrl_enabled": False,
            "jumboframe_enabled": True,
            "stp_version": "rstp",
            "dot1x_enabled": False,
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False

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
                        "_id": "sw1",
                        "key": "global_switch",
                        "dhcp_snoop": True,
                        "flowctrl_enabled": False,
                        "jumboframe_enabled": True,
                        "stp_version": "rstp",
                        "dot1x_portctrl_enabled": False,
                    }
                ],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 1
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is False


def test_system_settings_ui_preferences_time_format():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": None,
        "mgmt": None,
        "switch": None,
        "ui_preferences": {
            "time_format": "24h",
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
            ([{"ui_settings": {"preferredLanguage": "en", "preferences": {"isAppDark": True}}}], {"status": 200}),
            ([], {"status": 200}),
        ]

        run_module()

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert kwargs["settings"]["ui_preferences"] == {"timeFormat": "H:mm", "use24HourTime": True}
        put_call = mock_api.request.call_args_list[2]
        assert put_call[0][0] == "/proxy/network/api/self"
        assert put_call[1]["method"] == "PUT"
        sent_ui = put_call[1]["data"]["ui_settings"]
        assert sent_ui["preferredLanguage"] == "en"
        assert sent_ui["preferences"]["isAppDark"] is True
        assert sent_ui["preferences"]["timeFormat"] == "H:mm"
        assert sent_ui["preferences"]["use24HourTime"] is True


def test_system_settings_ips_configuration():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": None,
        "mgmt": None,
        "switch": None,
        "ui_preferences": None,
        "ips": {
            "mode": "ips",
            "enabled_networks": ["Default", "IoT"],
            "enabled_categories": ["emerging-malware", "botcc"],
            "advanced_filtering_preference": "manual",
            "memory_optimized": True,
            "honeypot_enabled": False,
            "endpoint_scanning": False,
            "content_filtering_blocking_page_enabled": True,
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
            ([{"_id": "ips1", "key": "ips", "ips_mode": "disabled", "enabled_networks": []}], {"status": 200}),
            ([{"_id": "net1", "name": "Default"}, {"_id": "net2", "name": "IoT"}], {"status": 200}),
            (
                [
                    {
                        "_id": "ips1",
                        "key": "ips",
                        "ips_mode": "ips",
                        "enabled_networks": ["net1", "net2"],
                        "enabled_categories": ["emerging-malware", "botcc"],
                    }
                ],
                {"status": 200},
            ),
        ]

        run_module()

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        put_call = mock_api.request.call_args_list[2]
        assert put_call[0][0] == "/proxy/network/api/s/default/set/setting/ips/ips1"
        assert put_call[1]["method"] == "PUT"
        assert put_call[1]["data"]["ips_mode"] == "ips"
        assert put_call[1]["data"]["enabled_networks"] == ["net1", "net2"]
        assert put_call[1]["data"]["memory_optimized"] is True


def test_system_settings_safeops_and_radio_ai():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ntp": None,
        "mgmt": None,
        "switch": None,
        "ui_preferences": None,
        "ips": None,
        "device_supervision": {
            "global_supervision_enabled": True,
            "heartbeat_interval_seconds": 60,
            "silence_threshold_seconds": 900,
            "power_off_duration_seconds": 120,
        },
        "test_and_commit": {
            "enabled": True,
            "mode": "auto",
            "pages": {"internet": False, "network_settings": False, "vpn": False},
            "device_vlan_testing": True,
        },
        "radio_ai": {
            "enabled": True,
            "auto_enabled": False,
            "cron_expr": "0 3 * * *",
            "setting_preference": "auto",
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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
            ([{"_id": "rai1", "key": "radio_ai", "enabled": False, "cron_expr": "0 3 * * *"}], {"status": 200}),
            ([{"key": "device_supervision", "global_supervision_enabled": True}], {"status": 200}),
            ([{"key": "test_and_commit", "enabled": True, "mode": "auto"}], {"status": 200}),
            ([{"_id": "rai1", "key": "radio_ai", "enabled": True}], {"status": 200}),
        ]

        run_module()

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert mock_api.request.call_args_list[1][0][0] == "/proxy/network/api/s/default/set/setting/device_supervision"
        assert mock_api.request.call_args_list[2][0][0] == "/proxy/network/api/s/default/set/setting/test_and_commit"
        assert mock_api.request.call_args_list[3][0][0] == "/proxy/network/api/s/default/set/setting/radio_ai"
        assert mock_api.request.call_args_list[3][1]["data"]["_id"] == "rai1"


def test_system_settings_ips_suppression_update_and_idempotency():
    alert_entry = {
        "id": 2003068,
        "category": "emerging-scan",
        "type": "all",
        "signature": "ET SCAN Potential SSH Scan OUTBOUND",
    }
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "ips_suppression": {
            "alerts": [alert_entry],
            "whitelist": [],
        },
    }

    with (
        patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.AnsibleModule"
        ) as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_system_settings.UnifiAPI") as mock_api_class,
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

        # First run: empty alerts -> updates via PUT
        mock_api.request.side_effect = [
            ([{"_id": "supp1", "key": "ips_suppression", "alerts": [], "whitelist": []}], {"status": 200}),
            ([{"_id": "supp1", "key": "ips_suppression", "alerts": [alert_entry], "whitelist": []}], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        assert mock_api.request.call_args_list[1][0][0] == "/proxy/network/api/s/default/set/setting/ips_suppression"
        assert mock_api.request.call_args_list[1][1]["method"] == "PUT"
        assert mock_api.request.call_args_list[1][1]["data"] == {"alerts": [alert_entry], "whitelist": []}
        assert mock_module.exit_json.call_args[1]["changed"] is True

        # Second run: already matches -> no PUT, changed=False
        mock_module.exit_json.reset_mock()
        mock_api.request.reset_mock()
        mock_api.request.side_effect = [
            ([{"_id": "supp1", "key": "ips_suppression", "alerts": [alert_entry], "whitelist": []}], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 1
        assert mock_module.exit_json.call_args[1]["changed"] is False
