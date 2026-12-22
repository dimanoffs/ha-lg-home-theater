"""Registry migration contract tests (HA API double, no running HA required)."""
import importlib
import pathlib
import sys
import types
import unittest
from unittest.mock import patch


class Registry:
    def __init__(self):
        self.entries = {}

    def async_get_entity_id(self, domain, platform, unique_id):
        return next((e.entity_id for e in self.entries.values()
                     if (e.domain, e.platform, e.unique_id) == (domain, platform, unique_id)), None)

    def async_get(self, entity_id):
        return self.entries.get(entity_id)

    def async_generate_entity_id(self, domain, object_id):
        base = f"{domain}.{object_id}"
        candidate, index = base, 2
        while candidate in self.entries:
            candidate = f"{base}_{index}"
            index += 1
        return candidate

    def async_get_or_create(self, domain, platform, unique_id, *, config_entry, suggested_object_id):
        existing = self.async_get_entity_id(domain, platform, unique_id)
        if existing:
            return self.entries[existing]
        entity_id = self.async_generate_entity_id(domain, suggested_object_id)
        entity = types.SimpleNamespace(entity_id=entity_id, domain=domain, platform=platform,
                                       unique_id=unique_id, config_entry_id=config_entry.entry_id,
                                       name=None, area_id=None)
        self.entries[entity_id] = entity
        return entity

    def async_update_entity(self, entity_id, *, new_entity_id=None, new_unique_id=None):
        entity = self.entries.pop(entity_id)
        entity.entity_id = new_entity_id or entity_id
        entity.unique_id = new_unique_id or entity.unique_id
        self.entries[entity.entity_id] = entity
        return entity

    def async_remove(self, entity_id):
        del self.entries[entity_id]


class RegistryTests(unittest.TestCase):
    def setUp(self):
        path = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "lg_home_theater"
        package = types.ModuleType("lg_registry_test")
        package.__path__ = [str(path)]
        ha = types.ModuleType("homeassistant")
        helpers = types.ModuleType("homeassistant.helpers")
        er = types.ModuleType("homeassistant.helpers.entity_registry")
        er.async_get = lambda hass: hass.registry
        self.mock = patch.dict(sys.modules, {"lg_registry_test": package, "homeassistant": ha,
                                             "homeassistant.helpers": helpers,
                                             "homeassistant.helpers.entity_registry": er})
        self.mock.start()
        self.addCleanup(self.mock.stop)
        self.module = importlib.import_module("lg_registry_test.registry")
        self.registry = Registry()
        self.hass = types.SimpleNamespace(registry=self.registry)
        self.entry = types.SimpleNamespace(entry_id="entry1")

    def add(self, domain, key, object_id, entry=None):
        return self.registry.async_get_or_create(domain, self.module.DOMAIN, key,
                                                config_entry=entry or self.entry,
                                                suggested_object_id=object_id)

    def test_existing_entries_are_renamed_in_place(self):
        module = self.module
        reverse = {new: old for old, new in module.LEGACY_KEYS.items()}
        player = self.add("media_player", "entry1", "gostinaia_kino")
        player.area_id = "living"
        for index, name in enumerate((*module.REMOTE_KEYS, "power_off")):
            button = self.add("button", f"entry1_{reverse.get(name, name)}", f"old_{index}")
            button.name = "custom"
        module.migrate_registry(self.hass, self.entry)
        module.ensure_registry_entries(self.hass, self.entry)
        self.assertEqual(len(self.registry.entries), 46)
        self.assertEqual(player.entity_id, "media_player.lg_home_theater")
        self.assertEqual(player.area_id, "living")
        for name in (*module.REMOTE_KEYS, "power_off"):
            entity = self.registry.entries[f"button.lg_home_theater_{name}"]
            self.assertEqual(entity.unique_id, f"entry1_{name}")
            self.assertEqual(entity.name, "custom")
        module.migrate_registry(self.hass, self.entry)
        self.assertEqual(len(self.registry.entries), 46)

    def test_scoped_duplicate_cleanup(self):
        old = self.add("button", "entry1_up", "old_up")
        canonical = self.add("button", "entry1_navigation_up", "lg_home_theater_navigation_up")
        other_entry = types.SimpleNamespace(entry_id="entry2")
        other = self.add("button", "entry2_up", "other_up", other_entry)
        self.module.migrate_registry(self.hass, self.entry)
        self.assertNotIn(old.entity_id, self.registry.entries)
        self.assertIs(self.registry.entries[canonical.entity_id], canonical)
        self.assertIs(self.registry.entries[other.entity_id], other)
        self.assertEqual(len(self.registry.entries), 47)

    def test_fresh_multiple_receivers_and_custom_id(self):
        self.module.ensure_registry_entries(self.hass, self.entry)
        other = types.SimpleNamespace(entry_id="entry2")
        self.module.ensure_registry_entries(self.hass, other)
        self.assertEqual(len(self.registry.entries), 92)
        self.assertIn("media_player.lg_home_theater_2", self.registry.entries)
        self.assertIn("button.lg_home_theater_2_navigation_down", self.registry.entries)
        self.registry.async_update_entity("button.lg_home_theater_navigation_up", new_entity_id="button.custom")
        self.module.ensure_registry_entries(self.hass, self.entry)
        self.assertIn("button.custom", self.registry.entries)
        self.assertEqual(len(self.registry.entries), 92)
