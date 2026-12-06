import ui_formatting


def test_fmt_size_uses_binary_steps():
    assert ui_formatting.fmt_size(1024) == "1.0 KB"
    assert ui_formatting.fmt_size(1024 * 1024) == "1.0 MB"


def test_fmt_eta_stays_compact_for_screen_readers():
    assert ui_formatting.fmt_eta(0) == "0s"
    assert ui_formatting.fmt_eta(65) == "1m 5s"
    assert ui_formatting.fmt_eta(3665) == "1h 1m"
    assert ui_formatting.fmt_eta(90000) == "1d 1h"
    assert ui_formatting.fmt_eta(-1) == "—"


def test_fmt_pair_marks_unknown_values():
    assert ui_formatting.fmt_pair(3, 10) == "3/10"
    assert ui_formatting.fmt_pair(None, 10) == "?/10"
    assert ui_formatting.fmt_pair(3, -1) == "3/?"


def test_ratio_supports_scaled_and_float_values():
    assert ui_formatting.fmt_ratio(1500) == "1.50"
    assert ui_formatting.fmt_ratio(1.5) == "1.50"
    assert ui_formatting.fmt_ratio(-10) == "0.00"


def test_clean_status_message_removes_known_noise():
    assert ui_formatting.clean_status_message("The operation completed successfully.") == ""
    assert ui_formatting.clean_status_message("The handle is invalid") == ""
    assert ui_formatting.clean_status_message("Success") == ""
    assert ui_formatting.clean_status_message("Tracker timed out") == "Tracker timed out"


def test_profile_host_extracts_host_and_port_without_credentials():
    profile = {"name": "NAS", "type": "qbittorrent", "url": "http://user:secret@192.168.1.10:8080"}
    assert ui_formatting.profile_host(profile) == "192.168.1.10:8080"
    assert "secret" not in ui_formatting.connection_label(profile)


def test_profile_host_supports_scgi_and_transmission_urls():
    assert ui_formatting.profile_host({"type": "rtorrent", "url": "scgi://seed.example.com:5000"}) == "seed.example.com:5000"
    assert ui_formatting.profile_host({"type": "transmission", "url": "http://box:9091/transmission/rpc"}) == "box:9091"


def test_connection_label_shows_name_and_host_for_remote_profiles():
    profile = {"name": "Seedbox", "type": "rtorrent", "url": "scgi://seed.example.com:5000"}
    assert ui_formatting.connection_label(profile) == "Seedbox (seed.example.com:5000)"


def test_connection_label_local_profile_has_no_host():
    profile = {"name": "Local", "type": "local", "url": "/home/user/Downloads"}
    assert ui_formatting.profile_host(profile) == ""
    assert ui_formatting.connection_label(profile) == "Local"


def test_connection_label_tolerates_missing_data():
    assert ui_formatting.profile_host(None) == ""
    assert ui_formatting.profile_host({"type": "qbittorrent"}) == ""
    assert ui_formatting.connection_label(None) == ""
    assert ui_formatting.connection_label({}) == "Profile"
