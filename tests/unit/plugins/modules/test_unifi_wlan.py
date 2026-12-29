from unittest.mock import patch

from ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan import run_module


def test_wlan_create():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Guest WLAN",
        "enabled": True,
        "network_name": None,
        "security": "wpapsk",
        "passphrase": "secret123",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
            ([{"_id": "wlan1", "name": "Guest WLAN", "enabled": True, "security": "wpapsk"}], {"status": 201}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        post_call = mock_api.request.call_args_list[1]
        assert post_call[1]["method"] == "POST"
        assert post_call[1]["data"]["name"] == "Guest WLAN"

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_wlan_no_change():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Guest WLAN",
        "enabled": True,
        "network_name": None,
        "security": "wpapsk",
        "passphrase": "secret123",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
                        "_id": "wlan1",
                        "name": "Guest WLAN",
                        "enabled": True,
                        "security": "wpapsk",
                        "x_passphrase": "secret123",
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


def test_wlan_update():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Guest WLAN",
        "enabled": True,
        "network_name": "Default",
        "security": "wpa2",
        "passphrase": "newsecret",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
                        "_id": "wlan1",
                        "name": "Guest WLAN",
                        "enabled": True,
                        "security": "wpapsk",
                        "x_passphrase": "secret123",
                    }
                ],
                {"status": 200},
            ),
            ([{"_id": "net1", "name": "Default"}], {"status": 200}),
            (
                [
                    {
                        "_id": "wlan1",
                        "name": "Guest WLAN",
                        "enabled": True,
                        "security": "wpa2",
                        "x_passphrase": "newsecret",
                    }
                ],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 3
        put_call = mock_api.request.call_args_list[2]
        assert put_call[1]["method"] == "PUT"
        assert put_call[1]["data"]["security"] == "wpa2"

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_wlan_absent():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "absent",
        "name": "Guest WLAN",
        "enabled": None,
        "network_name": None,
        "security": None,
        "passphrase": None,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
            ([{"_id": "wlan1", "name": "Guest WLAN"}], {"status": 200}),
            ({}, {"status": 204}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        delete_call = mock_api.request.call_args_list[1]
        assert delete_call[1]["method"] == "DELETE"

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_wlan_absent_noop():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "absent",
        "name": "NonExistent",
        "enabled": None,
        "network_name": None,
        "security": None,
        "passphrase": None,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
        ]

        run_module()

        assert mock_api.request.call_count == 1
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is False


def test_wlan_check_mode():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Guest WLAN",
        "enabled": True,
        "network_name": None,
        "security": "wpapsk",
        "passphrase": "secret123",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
            ([], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 1
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_wlan_network_not_found():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Guest WLAN",
        "enabled": True,
        "network_name": "NonExistent",
        "security": "wpapsk",
        "passphrase": "secret123",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
            ([{"_id": "wlan1", "name": "Other WLAN"}], {"status": 200}),
            ([{"_id": "net1", "name": "Default"}], {"status": 200}),
        ]

        import pytest

        with pytest.raises(Exception, match="fail_json"):
            run_module()

        mock_module.fail_json.assert_called_once()
        args = mock_module.fail_json.call_args[1]
        assert "not found" in args["msg"].lower()


def test_wlan_create_with_band():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Guest WLAN",
        "enabled": True,
        "network_name": None,
        "security": "wpapsk",
        "passphrase": "secret123",
        "band": "both",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
            ([{"_id": "wlan1", "name": "Guest WLAN", "enabled": True, "security": "wpapsk"}], {"status": 201}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        post_call = mock_api.request.call_args_list[1]
        assert post_call[1]["method"] == "POST"
        assert post_call[1]["data"]["name"] == "Guest WLAN"
        assert post_call[1]["data"]["wlan_band"] == "both"
        assert post_call[1]["data"]["wlan_bands"] == ["2g", "5g"]

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_wlan_create_with_api_key():
    params = {
        "host": "192.0.2.1",
        "username": None,
        "password": None,
        "api_key": "my-api-key",
        "site": "default",
        "validate_certs": True,
        "ca_path": None,
        "unifi_session_cookie": None,
        "unifi_csrf_token": None,
        "state": "present",
        "name": "Token WLAN",
        "enabled": True,
        "network_name": None,
        "security": "wpapsk",
        "passphrase": "secret123",
        "band": "both",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
            ([{"_id": "wlan2", "name": "Token WLAN", "enabled": True, "security": "wpapsk"}], {"status": 201}),
        ]

        run_module()

        mock_api_class.assert_called_once()
        call_kwargs = mock_api_class.call_args[1]
        assert call_kwargs["api_key"] == "my-api-key"
        mock_api.login.assert_called_once()
        assert mock_module.exit_json.call_args[1]["changed"] is True


def test_wlan_duplicate_fails():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Duplicate WLAN",
        "enabled": True,
        "network_name": None,
        "security": "wpapsk",
        "passphrase": "secret123",
        "band": "both",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
                    {"_id": "wlan1", "name": "Duplicate WLAN"},
                    {"_id": "wlan2", "name": "Duplicate WLAN"},
                ],
                {"status": 200},
            ),
        ]

        import pytest

        with pytest.raises(Exception, match="fail_json"):
            run_module()

        mock_module.fail_json.assert_called_once()
        msg = mock_module.fail_json.call_args[1]["msg"]
        assert "Ambiguous resource" in msg
        assert "Duplicate WLAN" in msg


def test_wlan_diff_mode_masks_passphrase():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Secure WLAN",
        "enabled": True,
        "network_name": None,
        "security": "wpapsk",
        "passphrase": "super_secret_wifi_password",
        "band": "both",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = True
        mock_module._diff = True
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )

        mock_api.request.side_effect = [
            ([], {"status": 200}),
        ]

        run_module()

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert "diff" in kwargs
        diff = kwargs["diff"]
        assert diff["after"]["x_passphrase"] == "********"
        assert "super_secret" not in str(diff)


def test_wlan_create_wifi7_6g_and_wpa3_fields():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Corp-WiFi7",
        "enabled": True,
        "network_name": None,
        "security": "wpapsk",
        "wpa_mode": "wpa2",
        "passphrase": "wifi7_secret_password",
        "wlan_bands": ["2g", "5g", "6g"],
        "wpa3_support": True,
        "wpa3_transition": False,
        "pmf_mode": "required",
        "wpa3_enhanced_192": False,
        "hide_ssid": True,
        "is_guest": False,
        "l2_isolation": True,
        "proxy_arp": True,
        "uapsd_enabled": True,
        "bss_transition": True,
        "fast_roaming_enabled": True,
        "mlo_enabled": True,
        "mcastenhance_enabled": True,
        "group_rekey": 3600,
        "dtim_mode": "custom",
        "dtim_na": 3,
        "dtim_ng": 1,
        "dtim_6e": 3,
        "minrate_ng_enabled": True,
        "minrate_na_enabled": True,
        "setting_preference": "manual",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module._diff = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )

        created_obj = {
            "_id": "wlan_wifi7",
            "name": "Corp-WiFi7",
            "enabled": True,
            "security": "wpapsk",
            "wpa_mode": "wpa2",
            "x_passphrase": "wifi7_secret_password",
            "wlan_bands": ["2g", "5g", "6g"],
            "wpa3_support": True,
            "wpa3_transition": False,
            "pmf_mode": "required",
            "wpa3_enhanced_192": False,
            "hide_ssid": True,
            "is_guest": False,
            "l2_isolation": True,
            "proxy_arp": True,
            "uapsd_enabled": True,
            "bss_transition": True,
            "fast_roaming_enabled": True,
            "mlo_enabled": True,
            "mcastenhance_enabled": True,
            "group_rekey": 3600,
            "dtim_mode": "custom",
            "dtim_na": 3,
            "dtim_ng": 1,
            "dtim_6e": 3,
            "minrate_ng_enabled": True,
            "minrate_na_enabled": True,
            "setting_preference": "manual",
        }
        mock_api.request.side_effect = [
            ([], {"status": 200}),
            ([created_obj], {"status": 201}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        post_data = mock_api.request.call_args_list[1][1]["data"]
        assert post_data["wlan_bands"] == ["2g", "5g", "6g"]
        assert "wlan_band" not in post_data
        assert post_data["wpa_mode"] == "wpa2"
        assert post_data["wpa3_support"] is True
        assert post_data["wpa3_transition"] is False
        assert post_data["pmf_mode"] == "required"
        assert post_data["wpa3_enhanced_192"] is False
        assert post_data["hide_ssid"] is True
        assert post_data["is_guest"] is False
        assert post_data["l2_isolation"] is True
        assert post_data["proxy_arp"] is True
        assert post_data["uapsd_enabled"] is True
        assert post_data["bss_transition"] is True
        assert post_data["fast_roaming_enabled"] is True
        assert post_data["mlo_enabled"] is True
        assert post_data["mcastenhance_enabled"] is True
        assert "multicast_enhance_enabled" not in post_data
        assert post_data["group_rekey"] == 3600
        assert post_data["dtim_mode"] == "custom"
        assert post_data["dtim_na"] == 3
        assert post_data["dtim_ng"] == 1
        assert post_data["dtim_6e"] == 3
        assert post_data["minrate_ng_enabled"] is True
        assert post_data["minrate_na_enabled"] is True
        assert post_data["setting_preference"] == "manual"

        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert kwargs["wlan"]["x_passphrase"] == "********"
        assert kwargs["wlan"]["group_rekey"] == 3600
        assert "wifi7_secret_password" not in str(kwargs)


def test_wlan_bands_takes_precedence_over_band():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "HighBand",
        "enabled": True,
        "security": "wpapsk",
        "passphrase": "secret123",
        "band": "both",
        "wlan_bands": ["5g", "6g"],
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module._diff = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )
        mock_api.request.side_effect = [
            ([], {"status": 200}),
            ([{"_id": "wlan1", "name": "HighBand", "wlan_bands": ["5g", "6g"]}], {"status": 201}),
        ]

        run_module()

        post_data = mock_api.request.call_args_list[1][1]["data"]
        assert post_data["wlan_bands"] == ["5g", "6g"]
        assert "wlan_band" not in post_data


def test_wlan_bands_idempotent_unordered():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Corp-WiFi7",
        "enabled": True,
        "security": "wpapsk",
        "passphrase": None,
        "wlan_bands": ["2g", "5g", "6g"],
        "wpa3_support": True,
        "pmf_mode": "required",
        "group_rekey": 3600,
        "setting_preference": "manual",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module._diff = False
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
                        "_id": "wlan1",
                        "name": "Corp-WiFi7",
                        "enabled": True,
                        "security": "wpapsk",
                        "x_passphrase": "existing_controller_secret",
                        "wlan_bands": ["6g", "2g", "5g"],
                        "wpa3_support": True,
                        "pmf_mode": "required",
                        "group_rekey": "3600",
                        "setting_preference": "manual",
                    }
                ],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 1
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is False
        assert kwargs["wlan"]["x_passphrase"] == "********"
        assert "existing_controller_secret" not in str(kwargs)


def test_wlan_update_without_passphrase_preserves_existing():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Corp-WiFi7",
        "enabled": True,
        "security": "wpapsk",
        "passphrase": None,
        "hide_ssid": True,
        "wpa3_support": True,
        "pmf_mode": "required",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module._diff = True
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )
        existing = {
            "_id": "wlan1",
            "name": "Corp-WiFi7",
            "enabled": True,
            "security": "wpapsk",
            "wpa_mode": "wpa2",
            "x_passphrase": "existing_controller_secret",
            "ap_group_ids": ["apgrp_all"],
            "usergroup_id": "ugrp_default",
            "hide_ssid": False,
            "wpa3_support": False,
            "pmf_mode": "disabled",
        }
        updated = {
            **existing,
            "hide_ssid": True,
            "wpa3_support": True,
            "pmf_mode": "required",
        }
        mock_api.request.side_effect = [
            ([existing], {"status": 200}),
            ([updated], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        put_call = mock_api.request.call_args_list[1]
        assert put_call[1]["method"] == "PUT"
        # Full merged PUT preserves existing passphrase and unmanaged controller fields
        assert put_call[1]["data"]["x_passphrase"] == "existing_controller_secret"
        assert put_call[1]["data"]["ap_group_ids"] == ["apgrp_all"]
        assert put_call[1]["data"]["usergroup_id"] == "ugrp_default"
        assert put_call[1]["data"]["wpa_mode"] == "wpa2"
        assert put_call[1]["data"]["hide_ssid"] is True
        assert put_call[1]["data"]["wpa3_support"] is True
        assert put_call[1]["data"]["pmf_mode"] == "required"

        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert kwargs["wlan"]["x_passphrase"] == "********"
        assert kwargs["diff"]["before"]["x_passphrase"] == "********"
        assert kwargs["diff"]["after"]["x_passphrase"] == "********"
        assert "existing_controller_secret" not in str(kwargs)


def test_wlan_update_open_without_passphrase_does_not_inject_x_passphrase():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Public-Open",
        "security": "open",
        "passphrase": None,
        "l2_isolation": True,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module._diff = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )
        existing = {
            "_id": "wlan_open",
            "name": "Public-Open",
            "security": "open",
            "l2_isolation": False,
            "ap_group_ids": ["apgrp_all"],
        }
        mock_api.request.side_effect = [
            ([existing], {"status": 200}),
            ([{**existing, "l2_isolation": True}], {"status": 200}),
        ]

        run_module()

        put_data = mock_api.request.call_args_list[1][1]["data"]
        assert "x_passphrase" not in put_data
        assert put_data["ap_group_ids"] == ["apgrp_all"]
        assert put_data["l2_isolation"] is True
        assert mock_module.exit_json.call_args[1]["changed"] is True


def test_wlan_scrubs_arbitrary_x_fields_in_wlan_and_diff():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "DPSK-WLAN",
        "hide_ssid": True,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = True
        mock_module._diff = True
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )
        existing = {
            "_id": "wlan_dpsk",
            "name": "DPSK-WLAN",
            "hide_ssid": False,
            "x_dpsk": "super_secret_dpsk_value",
        }
        mock_api.request.side_effect = [([existing], {"status": 200})]

        run_module()

        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert kwargs["wlan"]["x_dpsk"] == "********"
        assert kwargs["diff"]["before"]["x_dpsk"] == "********"
        assert kwargs["diff"]["after"]["x_dpsk"] == "********"
        assert "super_secret_dpsk_value" not in str(kwargs)


def test_wlan_explicit_empty_passphrase_on_non_open_update_fails():
    import pytest

    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Corp-WiFi7",
        "passphrase": "",
        "hide_ssid": True,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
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
        existing = {
            "_id": "wlan1",
            "name": "Corp-WiFi7",
            "security": "wpapsk",
            "x_passphrase": "existing_secret",
        }
        mock_api.request.side_effect = [([existing], {"status": 200})]

        with pytest.raises(Exception, match="fail_json"):
            run_module()

        mock_module.fail_json.assert_called_once()
        assert "cannot be empty" in mock_module.fail_json.call_args[1]["msg"].lower()


def test_wlan_create_non_open_without_passphrase_fails():
    import pytest

    for sec in ("wpapsk", "wpa2", "wpa3", None):
        params = {
            "host": "192.0.2.1",
            "username": "admin",
            "password": "password",
            "site": "default",
            "validate_certs": False,
            "state": "present",
            "name": "New-Secured-WLAN",
            "enabled": True,
            "security": sec,
            "passphrase": None,
        }

        with (
            patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
            patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
        ):
            mock_module = mock_module_class.return_value
            mock_module.params = params
            mock_module.check_mode = False
            mock_module.fail_json.side_effect = Exception("fail_json")

            mock_api = mock_api_class.return_value
            mock_api.as_list.return_value = []
            mock_api.request.return_value = ([], {"status": 200})

            with pytest.raises(Exception, match="fail_json"):
                run_module()

            mock_module.fail_json.assert_called_once()
            assert "passphrase" in mock_module.fail_json.call_args[1]["msg"].lower()


def test_wlan_create_open_without_passphrase_succeeds():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Public-Open",
        "enabled": True,
        "security": "open",
        "passphrase": None,
        "is_guest": True,
        "l2_isolation": True,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module._diff = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )
        mock_api.request.side_effect = [
            ([], {"status": 200}),
            ([{"_id": "wlan_open", "name": "Public-Open", "security": "open", "is_guest": True}], {"status": 201}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        post_data = mock_api.request.call_args_list[1][1]["data"]
        assert post_data["security"] == "open"
        assert "x_passphrase" not in post_data
        assert post_data["is_guest"] is True
        assert post_data["l2_isolation"] is True
        assert mock_module.exit_json.call_args[1]["changed"] is True


def test_wlan_setting_preference_drift_detected():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Corp-WiFi7",
        "setting_preference": "manual",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module._diff = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )
        existing = {"_id": "wlan1", "name": "Corp-WiFi7", "setting_preference": "auto"}
        mock_api.request.side_effect = [
            ([existing], {"status": 200}),
            ([{**existing, "setting_preference": "manual"}], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        assert mock_api.request.call_args_list[1][1]["data"]["setting_preference"] == "manual"
        assert mock_module.exit_json.call_args[1]["changed"] is True


def test_wlan_check_and_diff_mode_update_without_passphrase():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Corp-WiFi7",
        "passphrase": None,
        "wlan_bands": ["2g", "5g", "6g"],
        "pmf_mode": "optional",
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = True
        mock_module._diff = True
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )
        existing = {
            "_id": "wlan1",
            "name": "Corp-WiFi7",
            "x_passphrase": "top_secret_pw",
            "wlan_bands": ["2g", "5g"],
            "pmf_mode": "disabled",
        }
        mock_api.request.side_effect = [
            ([existing], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 1
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert kwargs["diff"]["before"]["wlan_bands"] == ["2g", "5g"]
        assert kwargs["diff"]["after"]["wlan_bands"] == ["2g", "5g", "6g"]
        assert kwargs["diff"]["before"]["pmf_mode"] == "disabled"
        assert kwargs["diff"]["after"]["pmf_mode"] == "optional"
        assert kwargs["diff"]["before"]["x_passphrase"] == "********"
        assert kwargs["diff"]["after"]["x_passphrase"] == "********"
        assert "top_secret_pw" not in str(kwargs)


def test_wlan_validation_errors():
    import pytest

    invalid_cases = [
        ({"wlan_bands": []}, "wlan_bands"),
        ({"wlan_bands": ["7g"]}, "wlan_bands"),
        ({"wlan_bands": ["2g", "2g"]}, "Duplicate band"),
        ({"security": "wpapsk", "passphrase": ""}, "cannot be empty"),
        ({"group_rekey": -1}, "group_rekey"),
        ({"dtim_na": 0}, "dtim_na"),
        ({"dtim_ng": 256}, "dtim_ng"),
        ({"dtim_6e": 0}, "dtim_6e"),
        ({"dtim_6e": 256}, "dtim_6e"),
    ]

    for extra_params, expected_msg in invalid_cases:
        params = {
            "host": "192.0.2.1",
            "username": "admin",
            "password": "password",
            "site": "default",
            "validate_certs": False,
            "state": "present",
            "name": "Bad-WLAN",
            **extra_params,
        }
        with patch(
            "ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule"
        ) as mock_module_class:
            mock_module = mock_module_class.return_value
            mock_module.params = params
            mock_module.fail_json.side_effect = Exception("fail_json")

            with pytest.raises(Exception, match="fail_json"):
                run_module()

            mock_module.fail_json.assert_called_once()
            assert expected_msg in mock_module.fail_json.call_args[1]["msg"]


def test_wlan_multicast_enhance_alias_maps_to_mcastenhance_enabled():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "state": "present",
        "name": "Alias-WLAN",
        "security": "open",
        "multicast_enhance_enabled": True,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_wlan.UnifiAPI") as mock_api_class,
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module._diff = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        mock_api = mock_api_class.return_value
        mock_api.as_list.side_effect = lambda x: (
            x
            if isinstance(x, list)
            else (x.get("data", []) if isinstance(x, dict) and isinstance(x.get("data"), list) else [])
        )
        mock_api.request.side_effect = [
            ([], {"status": 200}),
            ([{"_id": "wlan1", "name": "Alias-WLAN", "mcastenhance_enabled": True}], {"status": 201}),
        ]

        run_module()

        post_data = mock_api.request.call_args_list[1][1]["data"]
        assert post_data["mcastenhance_enabled"] is True
        assert "multicast_enhance_enabled" not in post_data
