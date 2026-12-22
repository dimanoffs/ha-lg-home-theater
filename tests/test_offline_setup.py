"""Regression test of the setup contract, using a minimal HA coordinator double."""
import importlib
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch


class UpdateFailed(Exception):
    pass


class FakeCoordinator:
    def __init__(self, *args, **kwargs):
        self.last_update_success = True
        self.data = None
        self.update_interval = kwargs["update_interval"]

    async def async_refresh(self):
        try:
            self.data = await self._async_update_data()
        except UpdateFailed:
            self.last_update_success = False
        else:
            self.last_update_success = True

    async def async_config_entry_first_refresh(self):
        await self.async_refresh()
        if not self.last_update_success:
            raise RuntimeError("Configuration entry would retry instead of loading")


class SetupTests(unittest.IsolatedAsyncioTestCase):
    async def test_offline_start_then_recovery(self):
        platform = types.SimpleNamespace(MEDIA_PLAYER="media_player", BUTTON="button")
        ha = types.ModuleType("homeassistant")
        ha.__path__ = []
        const = types.ModuleType("homeassistant.const")
        const.Platform = platform
        helpers = types.ModuleType("homeassistant.helpers")
        helpers.__path__ = []
        coordinator = types.ModuleType("homeassistant.helpers.update_coordinator")
        coordinator.DataUpdateCoordinator = FakeCoordinator
        coordinator.UpdateFailed = UpdateFailed
        path = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "lg_home_theater"
        with patch.dict(sys.modules, {"homeassistant": ha, "homeassistant.const": const,
                                     "homeassistant.helpers": helpers,
                                     "homeassistant.helpers.update_coordinator": coordinator}):
            spec = importlib.util.spec_from_file_location(
                "lg_setup_test", path / "__init__.py", submodule_search_locations=[str(path)])
            integration = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = integration
            spec.loader.exec_module(integration)
            api = importlib.import_module("lg_setup_test.api")
            client = types.SimpleNamespace(capabilities=AsyncMock(side_effect=[
                api.LGError("receiver offline"), {"services": ["netrcu"]},
                api.LGError("receiver offline")]), status=AsyncMock(side_effect=[{"mode": "radio"}, api.LGError("receiver offline")]))
            hass = types.SimpleNamespace(data={}, config_entries=types.SimpleNamespace(
                async_forward_entry_setups=AsyncMock()))
            entry = types.SimpleNamespace(data={"host": "192.0.2.10"})
            registry = types.ModuleType("lg_setup_test.registry")
            registry.ensure_registry_entries = lambda *args: None
            with patch.object(api, "LGClient", return_value=client), patch.dict(sys.modules, {"lg_setup_test.registry": registry}):
                self.assertTrue(await integration.async_setup_entry(hass, entry))
            hass.config_entries.async_forward_entry_setups.assert_awaited_once_with(
                entry, ["media_player", "button"])
            self.assertFalse(entry.runtime_data.last_update_success)
            self.assertIsNone(entry.runtime_data.data)
            self.assertEqual(entry.runtime_data.update_interval.total_seconds(), 10)
            await entry.runtime_data.async_refresh()
            self.assertTrue(entry.runtime_data.last_update_success)
            await entry.runtime_data.async_refresh()
            self.assertFalse(entry.runtime_data.last_update_success)
