import importlib
import inspect
from pathlib import Path


def test_pyinstaller_packages_localized_entry_point():
    spec = Path("SerrebiTorrent.spec").read_text(encoding="utf-8")
    assert "['app_entry.py']" in spec
    assert "['main.py']" not in spec


def test_localized_entry_point_imports_without_starting_gui():
    module = importlib.import_module("app_entry")
    assert module.LocalizedMainFrame.__name__ == "LocalizedMainFrame"
    assert callable(module.main)


def test_import_keeps_legacy_mainframe_constructor_inspectable():
    import main

    source = inspect.getsource(main.MainFrame.__init__)
    assert "wx.EVT_LIST_ITEM_FOCUSED" in source
    assert "self._closing = False" in source


def test_localized_entry_point_uses_extracted_dialogs_and_subclass():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "class LocalizedMainFrame(legacy.MainFrame):" in source
    assert "from preferences_dialog import PreferencesDialog" in source
    assert "from connection_dialog import ConnectDialog" in source
    assert "frame = LocalizedMainFrame()" in source


def test_localized_entry_point_activates_extracted_torrent_list():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "from torrent_list import TorrentListCtrl as LocalizedTorrentListCtrl" in source
    assert "self._install_localized_torrent_list()" in source
    assert "new_list = LocalizedTorrentListCtrl(" in source
    assert "self.right_splitter.ReplaceWindow(old_list, new_list)" in source
    assert "self.torrent_list = new_list" in source


def test_localized_entry_point_preserves_keyboard_accelerators():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    for accelerator in (
        "ord(\"A\")",
        "wx.ACCEL_CTRL | wx.ACCEL_SHIFT",
        "ord(\"S\")",
        "ord(\"P\")",
        "ord(\"R\")",
        "wx.WXK_DELETE",
        "ord(\"O\")",
        "ord(\"U\")",
        "ord(\"N\")",
        "ord(\"I\")",
        "ord(\"M\")",
        "ord(\",\")",
        "ord(\"F\")",
    ):
        assert accelerator in source


def test_translated_sidebar_does_not_become_filter_key():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "for key, item_id in self.cat_ids.items():" in source
    assert "self.current_filter = key" in source


def test_localized_entry_point_installs_external_catalogs_before_i18n_helpers():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    install = source.index("install_external_catalogs()")
    helpers = source.index("from main_ui_i18n import sidebar_label, tr_main")
    preferences = source.index("from preferences_dialog import PreferencesDialog")

    assert install < helpers
    assert install < preferences



def test_download_completion_announcements_use_accessibility_event_without_stealing_focus():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "CompletionTracker" in source
    assert '"announce_download_complete", True' in source
    assert '"Download complete: {name}"' in source
    assert '"{count} downloads completed."' in source
    assert "legacy.notify_win_event(" in source
    assert "0x800C" in source
    assert "self.statusbar.SetName(message)" in source
    assert "self._completion_tracker.reset()" in source


def test_completion_system_notification_uses_native_notification_message():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "def _show_download_completion_notification(self, completed):" in source
    assert "wx.adv.NotificationMessage(" in source
    assert '"show_download_complete_notification", False' in source
    assert "self._completion_message(completed)" in source


def test_pause_on_completion_runs_client_action_in_background():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "def _pause_completed_background(" in source
    assert 'client.stop_torrent(event["hash"])' in source
    assert '"pause_on_download_complete", False' in source
    assert "self.thread_pool.submit(" in source
    assert "completion_events = self._completion_tracker.update_events(torrents)" in source


def test_watch_profile_switch_is_retryable_not_permanent_failure():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "watch_folder.RetryImportLater" in source


def test_localized_entry_point_can_clear_torrent_selection_without_moving_focus():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "def on_select_none(self, event):" in source
    assert "self.torrent_list.Select(index, False)" in source
    assert "_(\"Select &none\")" in source


def test_main_actions_expose_start_and_stop_all():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert '_("Start All")' in source
    assert '_("Stop All")' in source
    assert "self.start_all_torrents()" in source
    assert "self.stop_all_torrents()" in source
    assert "wx.ACCEL_CTRL | wx.ACCEL_ALT" in source
def test_desktop_torrent_name_filter_combines_with_existing_sidebar_filter():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert 'self._name_filter_query = ""' in source
    assert "def on_filter_torrents_by_name(self, event):" in source
    assert "def on_clear_torrent_name_filter(self, event):" in source
    assert "filtered_display_data = display_data" in source
    assert 'torrent.get("name")' in source
    assert "casefold()" in source
    assert "filtered_display_data," in source
    assert 'ord("L")' in source
    assert "wx.ACCEL_CTRL | wx.ACCEL_SHIFT" in source


def test_torrent_diagnosis_action_is_keyboard_accessible():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    assert "from torrent_diagnostics import diagnose_torrent" in source
    assert '_("Diagnose &Torrent\\tCtrl+D")' in source
    assert "def on_diagnose_torrent(self, event):" in source
    assert "diagnose_torrent(torrent)" in source
    assert 'ord("D")' in source
    assert 'self._("Torrent Diagnosis")' in source



def test_torrent_queue_controls_are_keyboard_accessible():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    for handler in ("on_queue_top", "on_queue_up", "on_queue_down", "on_queue_bottom"):
        assert f"def {handler}(self, event):" in source
    assert "supports_queue_reordering" in source
    assert "wx.WXK_HOME" in source
    assert "wx.WXK_UP" in source
    assert "wx.WXK_DOWN" in source
    assert "wx.WXK_END" in source
    assert "self.thread_pool.submit(" in source


def test_move_torrent_data_action_runs_in_background():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert '_("Move torrent &data...")' in source
    assert "supports_move_storage" in source
    assert "wx.TextEntryDialog(" in source
    assert '"Destination folder is required."' in source
    assert "def _move_torrent_data_background(" in source
    assert "client.move_torrent_data(torrent_hash, destination)" in source
    assert "self.thread_pool.submit(" in source


def test_per_torrent_rate_limit_action_is_accessible_and_backgrounded():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "class TorrentRateLimitDialog(wx.Dialog):" in source
    assert '"Download limit (bytes/s):"' in source
    assert '"Upload limit (bytes/s):"' in source
    assert "self.download_limit.SetName(download_label)" in source
    assert "self.upload_limit.SetName(upload_label)" in source
    assert '_("Set torrent speed &limits...\\tCtrl+Alt+L")' in source
    assert "supports_torrent_rate_limits" in source
    assert "def _set_torrent_rate_limits_background(" in source
    assert "client.set_torrent_rate_limits(" in source
    assert "self.thread_pool.submit(" in source


def test_disk_space_protection_runs_before_torrent_file_add():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "def _check_disk_space_before_add(" in source
    assert 'preferences.get("disk_space_reserve_mib", 0)' in source
    assert "supports_free_space_query" in source
    assert "torrent_required_bytes(data, priorities)" in source
    assert "client.get_free_space(target_path)" in source
    assert "def _add_torrent_file_background(" in source
    assert "self._check_disk_space_before_add(" in source
    assert "client.add_torrent_file_if_new(" in source
    assert "before_add=lambda: self._check_disk_space_before_add(" in source


def test_activity_history_is_keyboard_accessible_and_records_user_events():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "from activity_history import BufferedActivityHistory" in source
    assert "class ActivityHistoryDialog(wx.Dialog):" in source
    assert '_("Activity &History...\\tCtrl+Shift+H")' in source
    assert 'ord("H")' in source
    assert "wx.ACCEL_CTRL | wx.ACCEL_SHIFT" in source
    assert 'self.activity_list.SetName(self._("Activity History"))' in source
    assert "def _record_activity(" in source
    assert "def _on_action_complete(" in source
    assert "def _on_action_error(" in source
    assert 'self._record_activity(message, kind="success")' in source
    assert 'self._("Download complete: {name}")' in source


def test_torrent_categories_are_profile_scoped_and_keyboard_accessible():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "from torrent_categories import TorrentCategoryStore" in source
    assert "self.torrent_categories = TorrentCategoryStore()" in source
    assert '_("Set &Category...\\tCtrl+Alt+C")' in source
    assert 'ord("C")' in source
    assert "wx.ACCEL_CTRL | wx.ACCEL_ALT" in source
    assert "def on_set_torrent_category(self, event):" in source
    assert "def on_clear_torrent_category(self, event):" in source
    assert "self.current_profile_id" in source
    assert 'self.current_filter.startswith("category:")' in source
    assert "self._refresh_category_sidebar(torrents)" in source
    assert 'self._("Torrent Categories")' in source


def test_move_completed_downloads_runs_before_optional_pause():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert 'preferences.get("move_completed_to_path", "")' in source
    assert "def _move_completed_background(" in source
    assert "client.move_torrent_data(event[\"hash\"], destination)" in source
    assert "client.stop_torrent(event[\"hash\"])" in source
    move_pos = source.index('client.move_torrent_data(event["hash"], destination)')
    pause_pos = source.index('client.stop_torrent(event["hash"])', move_pos)
    assert move_pos < pause_pos
    assert "supports_move_storage" in source
    assert "self.thread_pool.submit(" in source


def test_category_and_name_filters_compose():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert 'self.current_filter.startswith("category:")' in source
    assert "for torrent in filtered_display_data" in source


def test_recent_save_paths_are_scoped_to_current_profile():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "from recent_save_paths import RecentSavePaths" in source
    assert "self.recent_save_paths = RecentSavePaths()" in source
    assert "def get_recent_save_paths(self):" in source
    assert "def remember_recent_save_path(self, value):" in source
    assert "self.current_profile_id" in source
    assert "self.recent_save_paths.paths(self.current_profile_id)" in source
    assert "self.recent_save_paths.remember(self.current_profile_id, value)" in source


def test_stalled_torrent_recovery_is_safe_keyboard_accessible_and_backgrounded():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert '_("Try to &Fix Stalled Torrent\\tCtrl+Shift+D")' in source
    assert "def on_try_fix_stalled_torrents(self, event):" in source
    assert "def _recover_stalled_torrents_background(" in source
    assert 'finding_codes.intersection({"complete", "checking", "receiving_data"})' in source
    assert "client.start_torrent(torrent_hash)" in source
    assert "client.reannounce_torrent(torrent_hash)" in source
    assert "client.recheck_torrent" not in source[source.index("def _recover_stalled_torrents_background("):source.index("def on_diagnose_torrent(")]
    assert "self.thread_pool.submit(" in source
    assert 'ord("D")' in source
    assert "wx.ACCEL_CTRL | wx.ACCEL_SHIFT" in source


def test_seed_ratio_target_pause_runs_in_background():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "self._ratio_pause_pending = set()" in source
    assert "def _ratio_target_events(" in source
    assert "def _pause_seed_ratio_background(" in source
    assert 'preferences.get("pause_at_seed_ratio", 0.0)' in source
    assert "ratio / 1000.0" in source
    assert "done < size or state != 1 or ratio < threshold" in source
    assert "client.stop_torrent(torrent_hash)" in source
    assert "self.thread_pool.submit(" in source
    assert "self._record_activity" in source


def test_disk_space_guard_pauses_active_downloads_in_background():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "from disk_space_guard import active_download_groups" in source
    assert "self._disk_space_guard_busy = False" in source
    assert "def _schedule_disk_space_guard(" in source
    assert "def _disk_space_guard_background(" in source
    assert "active_download_groups(torrents)" in source
    assert "client.get_free_space(save_path)" in source
    assert 'client.stop_torrent(event["hash"])' in source
    assert "self.thread_pool.submit(" in source
    assert "legacy.notify_win_event(" in source
    assert '"disk_space_reserve_mib", 0' in source



def test_category_management_menu_is_accessible_and_updates_filters():
    source = Path("app_entry.py").read_text(encoding="utf-8")
    dialog = Path("torrent_category_manager_dialog.py").read_text(encoding="utf-8")

    assert "from torrent_category_manager_dialog import TorrentCategoryManagerDialog" in source
    assert '_("Manage Torrent &Categories...")' in source
    assert "def on_manage_torrent_categories(self, event):" in source
    assert "self.torrent_categories, profile_id, self._" in source
    assert 'self.current_filter = f"category:{new}"' in source
    assert 'self.current_filter = "All"' in source
    assert 'self._record_activity(last_message, kind="success")' in source
    assert "self.category_list.SetName(label)" in dialog
    assert "self.category_list.SetFocus()" in dialog
    assert "wx.YES_NO | wx.NO_DEFAULT" in dialog
    assert "self.store.rename_category(" in dialog
    assert "self.store.delete_category(" in dialog


def test_torrent_file_duplicate_detection_reuses_magnet_prompt():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "client.add_torrent_file_if_new(" in source
    assert "before_add=lambda: self._check_disk_space_before_add(" in source
    assert "def _prompt_duplicate_torrent_file(" in source
    assert "self._prompt_duplicate_magnet(" in source
    assert "self.pending_hash_starts.discard(original_hash)" in source
    assert "wx.CallAfter(" in source

    duplicate_check = source.index("client.add_torrent_file_if_new(")
    prompt = source.index("self._prompt_duplicate_torrent_file", duplicate_check)
    success = source.index("self._on_action_complete", duplicate_check)
    assert duplicate_check < prompt < success


def test_batch_torrent_file_add_uses_duplicate_guard():
    source = Path("runtime_file_add_i18n.py").read_text(encoding="utf-8")

    assert "client.add_torrent_file_if_new(" in source
    assert "before_add=lambda data=data: self._check_disk_space_before_add(" in source
    assert "self._prompt_duplicate_torrent_file" in source
    assert "duplicates += 1" in source
    assert "len(paths) - len(failed) - duplicates" in source
    assert "client.add_torrent_file(data, save_path, None)" not in source


def test_connected_host_shown_persistently_in_title_and_status_field():
    source = Path("app_entry.py").read_text(encoding="utf-8")

    assert "from ui_formatting import connection_label" in source
    assert "def _update_connection_display(self, profile=None):" in source
    assert "self.statusbar.SetFieldsCount(3)" in source
    assert "self.statusbar.SetStatusText(text, 2)" in source
    assert 'self.SetTitle(f"{legacy.APP_NAME} - {text}")' in source
    assert "self._update_connection_display(profile)" in source

def test_packaged_shortcut_is_bound_to_the_sort_handler():
    import app_entry

    menu = inspect.getsource(app_entry.LocalizedMainFrame._build_menu_bar)
    assert 'self.on_sort_current_list, sort_current_list_item' in menu
    assert '(wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord("O"), sort_current_list_item.GetId())' in menu


def test_keyboard_sort_keeps_focus_and_cancel_does_not_sort(monkeypatch):
    from types import SimpleNamespace
    import main

    calls = []
    target = SimpleNamespace(
        apply_sort=lambda col, asc: calls.append(("sort", col, asc)),
        GetName=lambda: "Lista de torrents; ordenação por Nome, crescente",
        GetColumnCount=lambda: 2,
        SetFocus=lambda: calls.append("focus"),
        GetFocusedItem=lambda: -1,
    )
    frame = SimpleNamespace(
        _focused_sortable_list=lambda: target,
        _sort_language=lambda: "pt-BR",
        statusbar=SimpleNamespace(SetStatusText=lambda text, _: calls.append(text)),
    )
    result = main.wx.ID_CANCEL
    monkeypatch.setattr(main, "SortListDialog", lambda *_: SimpleNamespace(
        ShowModal=lambda: result,
        get_sort=lambda: (0, True),
        Destroy=lambda: calls.append("destroy"),
    ))
    main.MainFrame.on_sort_current_list(frame, None)
    assert calls == ["destroy", "focus"]
    calls.clear()
    result = main.wx.ID_OK
    main.MainFrame.on_sort_current_list(frame, None)
    assert calls == ["destroy", ("sort", 0, True), target.GetName(), "focus"]


def test_overlapping_status_messages_restore_original_accessible_name(monkeypatch):
    from types import SimpleNamespace as N
    import app_entry as app
    callbacks, events = [], []

    class Frame:
        _announce_status = app.LocalizedMainFrame._announce_status
        _restore_statusbar_accessible_name = app.LocalizedMainFrame._restore_statusbar_accessible_name
        _status_announcement = None
        _closing = False
        name = "Application status"

    frame = Frame()
    frame.statusbar = N(GetName=lambda: frame.name,
                        SetName=lambda value: setattr(frame, "name", value),
                        SetStatusText=lambda *_: None, GetHandle=lambda: 1)
    monkeypatch.setattr(app.legacy, "notify_win_event", lambda *_: events.append(frame.name))
    monkeypatch.setattr(app.wx, "CallLater", lambda _, fn, token: callbacks.append((fn, token)))
    frame._announce_status("First")
    frame._announce_status("First")
    frame._announce_status("Second")
    for fn, token in callbacks[:2]:
        fn(token)
        assert frame.name == "Second"
    callbacks[-1][0](callbacks[-1][1])
    assert frame.name == "Application status"
    assert events == ["First", "First", "Second"]
