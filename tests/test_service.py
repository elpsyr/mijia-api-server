import unittest

from app.service import MijiaService


class FakeApi:
    def __init__(self) -> None:
        self.owned_devices = [{"did": "owned-1", "model": "demo.model", "name": "Owned Device", "home_id": 1}]
        self.shared_devices = [{"did": "shared-1", "model": "demo.model", "name": "Shared Device", "home_id": "shared"}]
        self.last_prop_request = None
        self.last_action_request = None

    def get_devices_list(self, home_id=None):
        if home_id is None:
            return list(self.owned_devices)
        return [device for device in self.owned_devices if str(device.get("home_id")) == str(home_id)]

    def get_shared_devices_list(self):
        return list(self.shared_devices)

    def get_devices_prop(self, items):
        self.last_prop_request = items
        return [
            {
                "did": item["did"],
                "siid": item["siid"],
                "piid": item["piid"],
                "code": 0,
                "value": f'{item["did"]}:{item["siid"]}:{item["piid"]}',
            }
            for item in items
        ]

    def run_action(self, item):
        self.last_action_request = item
        return {
            "did": item["did"],
            "siid": item["siid"],
            "aiid": item["aiid"],
            "code": 0,
            "out": [item.get("in", [])],
        }


class FakeMijiaDevice:
    instances = 0

    def __init__(self, api, did=None, dev_name=None, sleep_time=0.5):
        type(self).instances += 1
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
        FakeMijiaDevice.instances = 0
        self.service = MijiaService()
        self.api = FakeApi()
        self.service._import_sdk = lambda: (object, FakeMijiaDevice)  # type: ignore[method-assign]
        self.service._require_api = lambda: self.api  # type: ignore[method-assign]

    def test_build_device_supports_shared_devices(self):
        device = self.service._build_device(self.api, "shared-1")
        self.assertEqual(device.name, "Shared Device")

    def test_get_all_devices_deduplicates_by_did(self):
        self.api.shared_devices.append({"did": "owned-1", "model": "demo.model", "name": "Dup", "home_id": "shared"})
        devices = self.service._get_all_devices(self.api)
        self.assertEqual([device["did"] for device in devices], ["owned-1", "shared-1"])

    def test_get_device_info_delegates_to_sdk_helper(self):
        self.service._import_get_device_info = lambda: (  # type: ignore[method-assign]
            lambda device_model: {"model": device_model, "services": [], "actions": []}
        )

        info = self.service.get_device_info("yeelink.light.lamp4")

        self.assertEqual(
            info,
            {"model": "yeelink.light.lamp4", "services": [], "actions": []},
        )

    def test_get_properties_uses_api_batch_call(self):
        items = [
            {"did": "owned-1", "siid": 2, "piid": 1},
            {"did": "shared-1", "siid": 3, "piid": 2},
        ]

        results = self.service.get_properties(items)

        self.assertEqual(self.api.last_prop_request, items)
        self.assertEqual(
            results,
            [
                {"did": "owned-1", "siid": 2, "piid": 1, "code": 0, "value": "owned-1:2:1"},
                {"did": "shared-1", "siid": 3, "piid": 2, "code": 0, "value": "shared-1:3:2"},
            ],
        )

    def test_run_action_uses_api_run_action(self):
        result = self.service.run_action("shared-1", siid=3, aiid=1, in_params=[10, True])

        self.assertEqual(
            self.api.last_action_request,
            {"did": "shared-1", "siid": 3, "aiid": 1, "in": [10, True]},
        )
        self.assertEqual(
            result,
            {"did": "shared-1", "siid": 3, "aiid": 1, "code": 0, "out": [[10, True]], "success": True},
        )


if __name__ == "__main__":
    unittest.main()
