"""Stable, language-independent entity IDs and scoped registry migration."""
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, LEGACY_KEYS, REMOTE_KEYS


def _owned(registry, entry, domain, unique_id):
    entity_id = registry.async_get_entity_id(domain, DOMAIN, unique_id)
    if entity_id is None:
        return None
    entity = registry.async_get(entity_id)
    if entity is None or entity.config_entry_id != entry.entry_id or entity.platform != DOMAIN:
        raise ValueError("LG entity registry ownership mismatch")
    return entity


def _ensure(registry, entry, domain, unique_id, object_id):
    existing = _owned(registry, entry, domain, unique_id)
    return existing or registry.async_get_or_create(
        domain, DOMAIN, unique_id, config_entry=entry,
        suggested_object_id=object_id,
    )


def _rename(registry, entity, object_id, unique_id):
    desired = f"{entity.domain}.{object_id}"
    changes = {}
    if entity.entity_id != desired:
        changes["new_entity_id"] = registry.async_generate_entity_id(entity.domain, object_id)
    if entity.unique_id != unique_id:
        changes["new_unique_id"] = unique_id
    if changes:
        return registry.async_update_entity(entity.entity_id, **changes)
    return entity


def _player(registry, entry, migrate=False):
    player = _ensure(registry, entry, "media_player", entry.entry_id, DOMAIN)
    # Keep an already coherent English device prefix, including collision suffix.
    object_id = player.entity_id.split(".", 1)[1]
    if migrate and not (object_id == DOMAIN or
                        (object_id.startswith(DOMAIN + "_") and
                         object_id[len(DOMAIN) + 1:].isdigit())):
        player = _rename(registry, player, DOMAIN, entry.entry_id)
    return player.entity_id.split(".", 1)[1]


def ensure_registry_entries(hass, entry):
    """Pre-register new entries without translating IDs or resetting user settings."""
    registry = er.async_get(hass)
    prefix = _player(registry, entry)
    for name in (*REMOTE_KEYS, "power_off"):
        _ensure(registry, entry, "button", f"{entry.entry_id}_{name}", f"{prefix}_{name}")


def migrate_registry(hass, entry):
    """Rename old IDs in place; remove only known duplicate legacy records."""
    registry = er.async_get(hass)
    prefix = _player(registry, entry, migrate=True)
    for name in (*REMOTE_KEYS, "power_off"):
        unique_id = f"{entry.entry_id}_{name}"
        canonical = _owned(registry, entry, "button", unique_id)
        old_name = next((old for old, new in LEGACY_KEYS.items() if new == name), None)
        old = _owned(registry, entry, "button", f"{entry.entry_id}_{old_name}") if old_name else None
        if canonical is not None and old is not None:
            registry.async_remove(old.entity_id)
        entity = canonical or old
        if entity is not None:
            _rename(registry, entity, f"{prefix}_{name}", unique_id)
        else:
            _ensure(registry, entry, "button", unique_id, f"{prefix}_{name}")
