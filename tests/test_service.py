import unittest

from app.service import MijiaService


class FakeApi:
    def __init__(self) -> None:
        self.owned_devices = [{"did": "owned-1", "model": "demo.model", "name": "Owned Device", "home_id": 1}]
        self.shared_devices = [{"did": "shared-1", "model": "demo.model", "name": "Shared Device", "home_id": "shared"}]

    def get_devices_list(self, home_id=None):
        if home_id is None:
            return list(self.owned_devices)
        return [device for device in self.owned_devices if str(device.get("home_id")) == str(home_id)]

    def get_shared_devices_list(self):
        return list(self.shared_devices)


class FakeMijiaDevice:
    def __init__(self, api, did=None, dev_name=None, sleep_time=0.5):
        devices = api.get_devices_list()
        match = next((device for device in devices if device["did"] == did), None)
        if match is None:
            raise ValueError(f"device not found: {did}")
        self.did = did
        self.name = match["name"]

    def get(self, prop_name):
        return f"{self.did}:{prop_name}"

    def set(self, prop_name, value):
        return None


class MijiaServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = MijiaService()
        self.api = FakeApi()
        self.service._import_sdk = lambda: (object, FakeMijiaDevice)  # type: ignore[method-assign]

    def test_build_device_supports_shared_devices(self):
        device = self.service._build_device(self.api, "shared-1")
        self.assertEqual(device.name, "Shared Device")

    def test_get_all_devices_deduplicates_by_did(self):
        self.api.shared_devices.append({"did": "owned-1", "model": "demo.model", "name": "Dup", "home_id": "shared"})
        devices = self.service._get_all_devices(self.api)
        self.assertEqual([device["did"] for device in devices], ["owned-1", "shared-1"])


if __name__ == "__main__":
    unittest.main()
