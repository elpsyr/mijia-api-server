from __future__ import annotations

import shutil
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib import parse

import requests

from .config import settings


class DependencyNotInstalledError(RuntimeError):
    pass


class AuthenticationRequiredError(RuntimeError):
    pass


class MijiaService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._login_thread: threading.Thread | None = None
        self._login_error: str | None = None
        self._pending_qr_url: str | None = None
        self._ensure_data_dir()

    def _ensure_data_dir(self) -> None:
        settings.data_dir.mkdir(parents=True, exist_ok=True)

    def _import_sdk(self):
        try:
            from mijiaAPI import mijiaAPI, mijiaDevice  # type: ignore
        except ImportError as exc:
            raise DependencyNotInstalledError(
                "mijiaAPI is not installed. Run `uv sync` or `pip install -e .` first."
            ) from exc
        return mijiaAPI, mijiaDevice

    def _build_api(self):
        mijiaAPI, _ = self._import_sdk()
        return mijiaAPI(str(settings.auth_path))

    def _is_api_available(self, api: Any) -> bool:
        available = getattr(api, "available", False)
        return available() if callable(available) else bool(available)

    def is_logged_in(self) -> bool:
        if not settings.auth_path.exists():
            return False
        try:
            api = self._build_api()
        except DependencyNotInstalledError:
            raise
        except Exception:
            return False
        return self._is_api_available(api)

    def current_qr_file(self) -> Path | None:
        candidates = (
            settings.qr_path,
            Path("qr.png"),
        )
        for path in candidates:
            if path.exists():
                return path
        return None

    def login_state(self) -> tuple[bool, str | None, str]:
        if self.is_logged_in():
            return True, None, "authenticated"
        if self._pending_qr_url:
            return False, self._pending_qr_url, "scan_qr"
        qr_file = self.current_qr_file()
        if qr_file:
            return False, "/assets/qr.png", "scan_qr"
        if self._login_thread and self._login_thread.is_alive():
            return False, None, "starting_login"
        if self._login_error:
            return False, None, self._login_error
        return False, None, "not_authenticated"

    def start_login(self) -> tuple[bool, str | None, str]:
        if self.is_logged_in():
            return True, None, "authenticated"
        with self._lock:
            if self._login_thread and self._login_thread.is_alive():
                return self.login_state()
            self._login_error = None
            self._login_thread = threading.Thread(
                target=self._login_worker,
                name="mijia-login",
                daemon=True,
            )
            self._login_thread.start()
        for _ in range(30):
            state = self.login_state()
            if state[0] or state[1] is not None or state[2] not in {"starting_login", "not_authenticated"}:
                return state
            time.sleep(0.1)
        return self.login_state()

    def _login_worker(self) -> None:
        try:
            api = self._build_api()
            location_data = api._get_location()
            if location_data.get("code", -1) == 0 and location_data.get("message", "") == "刷新Token成功":
                api._save_auth_data()
                api._init_session()
                self._pending_qr_url = None
                return

            location_data.update(
                {
                    "theme": "",
                    "bizDeviceType": "",
                    "_hasLogo": "false",
                    "_qrsize": "240",
                    "_dc": str(int(time.time() * 1000)),
                }
            )
            url = api.login_url + "?" + parse.urlencode(location_data)
            headers = {
                "User-Agent": api.user_agent,
                "Accept-Encoding": "gzip",
                "Content-Type": "application/x-www-form-urlencoded",
                "Connection": "keep-alive",
            }
            login_ret = requests.get(url, headers=headers)
            login_data = api._handle_ret(login_ret)
            self._pending_qr_url = login_data["qr"]

            session = requests.Session()
            try:
                lp_ret = session.get(login_data["lp"], headers=headers, timeout=120)
                lp_data = api._handle_ret(lp_ret)
            finally:
                self._pending_qr_url = None

            auth_keys = ["psecurity", "nonce", "ssecurity", "passToken", "userId", "cUserId"]
            for key in auth_keys:
                api.auth_data[key] = lp_data[key]
            callback_url = lp_data["location"]
            session.get(callback_url, headers=headers)
            cookies = session.cookies.get_dict()
            api.auth_data.update(cookies)
            api.auth_data.update(
                {
                    "expireTime": int((datetime.now() + timedelta(days=30)).timestamp() * 1000),
                }
            )
            api._save_auth_data()
            api._init_session()
            self._persist_qr_if_needed()
        except Exception as exc:
            self._pending_qr_url = None
            self._login_error = str(exc)

    def _persist_qr_if_needed(self) -> None:
        legacy_qr = Path("qr.png")
        if legacy_qr.exists() and legacy_qr.resolve() != settings.qr_path.resolve():
            shutil.copyfile(legacy_qr, settings.qr_path)

    def _require_api(self):
        if not self.is_logged_in():
            raise AuthenticationRequiredError("Not logged in. Call /login and scan the QR code first.")
        return self._build_api()

    def list_devices(self) -> list[dict[str, Any]]:
        api = self._require_api()
        owned_devices = api.get_devices_list()
        shared_devices = api.get_shared_devices_list()

        merged_devices: list[dict[str, Any]] = []
        seen_dids: set[str] = set()
        for device in list(owned_devices) + list(shared_devices):
            did = str(device.get("did", ""))
            if did and did in seen_dids:
                continue
            if did:
                seen_dids.add(did)
            merged_devices.append(device)
        return merged_devices

    def get_property(self, did: str, prop_name: str) -> Any:
        api = self._require_api()
        _, mijiaDevice = self._import_sdk()
        device = mijiaDevice(api, did=did)
        return device.get(prop_name)

    def set_property(self, did: str, prop_name: str, value: Any) -> Any:
        api = self._require_api()
        _, mijiaDevice = self._import_sdk()
        device = mijiaDevice(api, did=did)
        device.set(prop_name, value)
        return device.get(prop_name)


service = MijiaService()
