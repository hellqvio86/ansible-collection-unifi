from unittest.mock import patch

from ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog import (
    _build_desired_payload,
    _build_desired_siem_payload,
    _siem_has_drift,
    run_module,
)

# ---------------------------------------------------------------------------
# Desired-state builder tests (independent of HTTP/API)
# ---------------------------------------------------------------------------


def test_build_desired_payload_defaults():
    params = {
        "enabled": True,
        "ip": "192.0.2.100",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
    }
    result = _build_desired_payload(params)
    assert result["key"] == "rsyslogd"
    assert result["enabled"] is True
    assert result["ip"] == "192.0.2.100"
    assert result["port"] == 10516
    assert result["this_controller"] is False
    assert result["this_controller_encrypted_only"] is False


def test_build_desired_payload_debug_mode():
    params = {
        "enabled": True,
        "ip": "10.0.0.1",
        "port": 514,
        "log_all_contents": False,
        "debug": True,
        "netconsole_enabled": True,
    }
    result = _build_desired_payload(params)
    assert result["debug"] is True
    assert result["netconsole_enabled"] is True
    assert result["log_all_contents"] is False


def test_rsyslog_create():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.1.50",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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
            ([{"_id": "rsys1", "key": "rsyslogd", "enabled": False, "ip": "", "port": 10516}], {"status": 200}),
            (
                [{"_id": "rsys1", "key": "rsyslogd", "enabled": True, "ip": "192.168.1.50", "port": 10516}],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        put_call = mock_api.request.call_args_list[1]
        assert put_call[1]["method"] == "PUT"
        assert put_call[1]["data"]["enabled"] is True
        assert put_call[1]["data"]["ip"] == "192.168.1.50"

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_rsyslog_no_change():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.1.50",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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
                        "_id": "rsys1",
                        "key": "rsyslogd",
                        "enabled": True,
                        "ip": "192.168.1.50",
                        "port": 10516,
                        "log_all_contents": True,
                        "debug": False,
                        "netconsole_enabled": False,
                        "this_controller": False,
                        "this_controller_encrypted_only": False,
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


def test_rsyslog_update():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.1.100",
        "port": 514,
        "log_all_contents": False,
        "debug": False,
        "netconsole_enabled": False,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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
                        "_id": "rsys1",
                        "key": "rsyslogd",
                        "enabled": True,
                        "ip": "192.168.1.50",
                        "port": 10516,
                        "log_all_contents": True,
                        "debug": False,
                        "netconsole_enabled": False,
                    }
                ],
                {"status": 200},
            ),
            (
                [
                    {
                        "_id": "rsys1",
                        "key": "rsyslogd",
                        "enabled": True,
                        "ip": "192.168.1.100",
                        "port": 514,
                        "log_all_contents": False,
                        "debug": False,
                        "netconsole_enabled": False,
                    }
                ],
                {"status": 200},
            ),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        put_call = mock_api.request.call_args_list[1]
        assert put_call[1]["data"]["ip"] == "192.168.1.100"
        assert put_call[1]["data"]["port"] == 514

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


def test_rsyslog_setting_not_found():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.1.50",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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
            ([{"_id": "ntp1", "key": "ntp"}], {"status": 200}),
        ]

        import pytest

        with pytest.raises(Exception, match="fail_json"):
            run_module()

        mock_module.fail_json.assert_called_once()
        args = mock_module.fail_json.call_args[1]
        assert "rsyslogd" in args["msg"].lower()


def test_rsyslog_check_mode():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.1.50",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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
            ([{"_id": "rsys1", "key": "rsyslogd", "enabled": False, "ip": "", "port": 10516}], {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 1
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True


# ---------------------------------------------------------------------------
# UniFi OS 5.x SIEM / Syslog Integration tests
# ---------------------------------------------------------------------------

SAMPLE_SIEM_INTERNAL = {
    "senderSettings": {
        "mode": "internal",
        "serverAddress": None,
        "serverPort": None,
        "includeCefLog": False,
    },
    "runnableSettings": {
        "network": [
            {"category": "device", "enabled": True},
            {"category": "security_detections", "enabled": False},
        ],
        "unifiOS": [
            {"category": "system", "enabled": True},
            {"category": "admins", "enabled": False},
        ],
    },
}

SAMPLE_SIEM_EXTERNAL = {
    "senderSettings": {
        "mode": "external",
        "serverAddress": "192.168.60.71",
        "serverPort": 10516,
        "includeCefLog": True,
    },
    "runnableSettings": {
        "network": [
            {"category": "device", "enabled": True},
            {"category": "security_detections", "enabled": True},
        ],
        "unifiOS": [
            {"category": "system", "enabled": True},
            {"category": "admins", "enabled": True},
        ],
    },
}


def test_build_desired_siem_payload_external_all():
    params = {
        "siem_enabled": True,
        "ip": "192.168.60.71",
        "port": 10516,
        "include_cef_log": True,
        "log_all_contents": True,
        "network_categories": None,
        "unifi_os_categories": None,
    }
    desired = _build_desired_siem_payload(params, SAMPLE_SIEM_INTERNAL)
    assert desired["mode"] == "external"
    assert desired["serverAddress"] == "192.168.60.71"
    assert desired["serverPort"] == 10516
    assert desired["includeCefLog"] is True
    assert all(e["enabled"] for e in desired["runnableSettings"]["network"])
    assert all(e["enabled"] for e in desired["runnableSettings"]["unifiOS"])


def test_build_desired_siem_payload_internal_and_explicit_categories():
    params = {
        "siem_enabled": False,
        "ip": "192.168.60.71",
        "port": 10516,
        "include_cef_log": True,
        "log_all_contents": False,
        "network_categories": ["device"],
        "unifi_os_categories": ["system", "users"],
    }
    desired = _build_desired_siem_payload(params, SAMPLE_SIEM_EXTERNAL)
    assert desired["mode"] == "internal"
    assert desired["serverAddress"] is None
    assert desired["serverPort"] is None
    assert desired["includeCefLog"] is False
    net_map = {e["category"]: e["enabled"] for e in desired["runnableSettings"]["network"]}
    os_map = {e["category"]: e["enabled"] for e in desired["runnableSettings"]["unifiOS"]}
    assert net_map == {"device": True, "security_detections": False}
    assert os_map == {"system": True, "admins": False, "users": True}


def test_siem_has_drift():
    desired = _build_desired_siem_payload(
        {
            "siem_enabled": True,
            "ip": "192.168.60.71",
            "port": 10516,
            "include_cef_log": True,
            "log_all_contents": True,
            "network_categories": None,
            "unifi_os_categories": None,
        },
        SAMPLE_SIEM_EXTERNAL,
    )
    assert _siem_has_drift(SAMPLE_SIEM_EXTERNAL, desired) is False
    assert _siem_has_drift(SAMPLE_SIEM_INTERNAL, desired) is True


def test_rsyslog_siem_update():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.60.71",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
        "siem_enabled": True,
        "include_cef_log": True,
        "network_categories": None,
        "unifi_os_categories": None,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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

        # Legacy rsyslogd already matches; SIEM is still internal -> PATCH /api/system
        mock_api.request.side_effect = [
            (
                [
                    {
                        "_id": "rsys1",
                        "key": "rsyslogd",
                        "enabled": True,
                        "ip": "192.168.60.71",
                        "port": 10516,
                        "log_all_contents": True,
                        "debug": False,
                        "netconsole_enabled": False,
                        "this_controller": False,
                        "this_controller_encrypted_only": False,
                    }
                ],
                {"status": 200},
            ),
            (SAMPLE_SIEM_INTERNAL, {"status": 200}),
            ({}, {"status": 200}),
            (SAMPLE_SIEM_EXTERNAL, {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 4
        patch_call = mock_api.request.call_args_list[2]
        assert patch_call[0][0] == "/api/system"
        assert patch_call[1]["method"] == "PATCH"
        assert patch_call[1]["data"]["syslogSettings"]["mode"] == "external"
        assert patch_call[1]["data"]["syslogSettings"]["serverAddress"] == "192.168.60.71"
        assert patch_call[1]["data"]["syslogSettings"]["serverPort"] == 10516
        assert patch_call[1]["data"]["syslogSettings"]["includeCefLog"] is True

        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert kwargs["siem"]["senderSettings"]["mode"] == "external"


def test_rsyslog_siem_no_change():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.60.71",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
        "siem_enabled": True,
        "include_cef_log": True,
        "network_categories": None,
        "unifi_os_categories": None,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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
                        "_id": "rsys1",
                        "key": "rsyslogd",
                        "enabled": True,
                        "ip": "192.168.60.71",
                        "port": 10516,
                        "log_all_contents": True,
                        "debug": False,
                        "netconsole_enabled": False,
                        "this_controller": False,
                        "this_controller_encrypted_only": False,
                    }
                ],
                {"status": 200},
            ),
            (SAMPLE_SIEM_EXTERNAL, {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is False


def test_rsyslog_siem_check_mode():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.60.71",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
        "siem_enabled": True,
        "include_cef_log": True,
        "network_categories": None,
        "unifi_os_categories": None,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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
            (
                [
                    {
                        "_id": "rsys1",
                        "key": "rsyslogd",
                        "enabled": True,
                        "ip": "192.168.60.71",
                        "port": 10516,
                        "log_all_contents": True,
                        "debug": False,
                        "netconsole_enabled": False,
                        "this_controller": False,
                        "this_controller_encrypted_only": False,
                    }
                ],
                {"status": 200},
            ),
            (SAMPLE_SIEM_INTERNAL, {"status": 200}),
        ]

        run_module()

        assert mock_api.request.call_count == 2
        mock_module.exit_json.assert_called_once()
        kwargs = mock_module.exit_json.call_args[1]
        assert kwargs["changed"] is True
        assert kwargs["siem"]["senderSettings"]["mode"] == "external"


def test_rsyslog_siem_requires_ip():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": None,
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
        "siem_enabled": True,
        "include_cef_log": True,
        "network_categories": None,
        "unifi_os_categories": None,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI"),
    ):
        mock_module = mock_module_class.return_value
        mock_module.params = params
        mock_module.check_mode = False
        mock_module.fail_json.side_effect = Exception("fail_json")

        import pytest

        with pytest.raises(Exception, match="fail_json"):
            run_module()

        mock_module.fail_json.assert_called_once()
        assert "ip" in mock_module.fail_json.call_args[1]["msg"].lower()


def test_rsyslog_siem_fetch_error():
    params = {
        "host": "192.0.2.1",
        "username": "admin",
        "password": "password",
        "site": "default",
        "validate_certs": False,
        "enabled": True,
        "ip": "192.168.60.71",
        "port": 10516,
        "log_all_contents": True,
        "debug": False,
        "netconsole_enabled": False,
        "siem_enabled": True,
        "include_cef_log": True,
        "network_categories": None,
        "unifi_os_categories": None,
    }

    with (
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.AnsibleModule") as mock_module_class,
        patch("ansible_collections.hellqvio86.unifi.plugins.modules.unifi_rsyslog.UnifiAPI") as mock_api_class,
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
                        "_id": "rsys1",
                        "key": "rsyslogd",
                        "enabled": True,
                        "ip": "192.168.60.71",
                        "port": 10516,
                        "log_all_contents": True,
                        "debug": False,
                        "netconsole_enabled": False,
                        "this_controller": False,
                        "this_controller_encrypted_only": False,
                    }
                ],
                {"status": 200},
            ),
            (None, {"status": 404, "msg": "Not Found"}),
        ]

        import pytest

        with pytest.raises(Exception, match="fail_json"):
            run_module()

        mock_module.fail_json.assert_called_once()
        assert "siem" in mock_module.fail_json.call_args[1]["msg"].lower()
