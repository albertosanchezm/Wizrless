# ADR-0020: Spell Upgrade System Contract

## Status
Accepted

## Date
2026-07-18

## Engine Compatibility

| Field | Value |
|-------|-------|
| **Engine** | Godot 4.6 |
| **Domain** | Feature (Progression / UI) |
| **Knowledge Risk** | LOW-MEDIUM — core mechanics (dictionaries, signals, `Area2D` interaction) are stable since 4.0; the pause contract (`get_tree().paused` + `process_mode`) is unchanged since 4.0, but this is the project's first ADR to define a pause pattern, so it must be gotten right the first time — future pause menus (settings, death screen) will copy this contract. |
| **References Consulted** | `docs/engine-reference/godot/VERSION.md`, `docs/engine-reference/godot/modules/ui.md`, `docs/engine-reference/godot/breaking-changes.md`, `design/gdd/spell-upgrade-system.md`, `docs/architecture/adr-0001-autoload-singleton-architecture.md`, `docs/architecture/adr-0018-material-system-contract.md` |
| **Post-Cutoff APIs Used** | None — `Node.process_mode`, `SceneTree.paused`, `Area2D.body_entered`, `Control` input handling all unchanged in 4.4–4.6 per `breaking-changes.md` |
| **Verification Required** | Confirm `PROCESS_MODE_ALWAYS` on the Upgrade UI `CanvasLayer` correctly receives `_unhandled_input`/button `pressed` signals while `get_tree().paused == true`, and that no sibling `Control` accidentally also processes (e.g. HUD elements bleeding through if they lack explicit `PROCESS_MODE_PAUSABLE`). |

## ADR Dependencies

| Field | Value |
|-------|-------|
| **Depends On** | ADR-0001 (Autoload roster — `GameManager` slot #2), ADR-0002 (GameManager signal surface — this ADR adds `open_upgrade_ui`, `upgrade_applied`), ADR-0003 (Input System — `interact` action), ADR-0018 (Material System, Accepted — `spend_material()`/`get_material_count()` this ADR consumes) |
| **Enables** | Any story implementing per-spell upgrade tier effects (Fireball/Ice Shard/Light Bolt/Shadow Tendril/Conjure/Rupture tier behavior) |
| **Blocks** | No Upgrade Shrine or tier-effect story may start until this ADR is Accepted |
| **Ordering Note** | Requires at least one `SpellResource` with a valid `id` (Spell System, ADR-0010) and `SpellSlotSystem`'s unlock state (ADR-0013) to gate UI rows (EC-11/EC-21) — both should be Accepted before implementation, though this ADR's own contract does not require them to draft. |

## Context

### Problem Statement

`spell-upgrade-system.md` fully specifies the Upgrade Shrine, `spell_upgrades` dictionary, cost schedule, and all 18 per-tier spell effects — but no ADR exists to lock the ownership and pause contract. Two ambiguities block clean implementation: (1) the GDD's `apply_upgrade()` pseudocode is presented under a "Stored in GameManager" heading but internally calls `GameManager.spend_material()` with a self-referencing prefix, leaving unclear whether this logic is meant to live inside `GameManager` or a separate class; (2) EC-03 requires the game to fully pause while the Upgrade UI is open, but no ADR in this project has yet defined how Godot's tree-wide pause interacts with autoloads and UI input — this ADR is the first to set that pattern, and future pause surfaces (settings menu, death screen) will copy it.

### Constraints

- `GameManager` is the sole owner of `spell_upgrades: Dictionary` (consistent with `materials`/`seen_dialogues`/`dialogue_active` — all GameManager-owned per the established registry pattern)
- ADR-0001's 11-slot autoload roster is locked — no new autoload for this system
- Upgrade purchase must route through `GameManager.spend_material()` (ADR-0018) — no parallel material-spend path
- Projectiles read upgrade tier at `_ready()` only — no runtime `.tres` mutation (GDD requirement, avoids save/load complexity)
- Upgrade UI must fully pause gameplay (enemies, timers, player) while remaining interactive itself

### Requirements

- `GameManager.get_upgrade_tier(spell_id: StringName) -> int` readable from any projectile script
- `GameManager.apply_upgrade(spell_id: StringName) -> bool` is the sole purchase entry point, enforcing tier cap (3) and material cost atomically
- `spell_upgrades` persists via `SaveManager.register_save_provider("upgrades", ...)`, restored before first physics frame, with tier values clamped 0–3 on load (EC-12)
- Upgrade UI pauses the game while open; only the UI itself remains input-responsive

## Decision

`GameManager` owns `spell_upgrades: Dictionary`, `apply_upgrade()`, and `get_upgrade_tier()` directly — no dedicated autoload, no self-referencing calls. The Upgrade UI is a single `CanvasLayer` scene, instanced once in the game scene (matching the HUD pattern from ADR-0001's Non-Autoload Systems table), shown/hidden via `GameManager.open_upgrade_ui` signal. It sets `process_mode = PROCESS_MODE_ALWAYS` so it remains interactive while `get_tree().paused = true` freezes everything else; `GameManager` itself needs no process-mode change since `apply_upgrade()` is a direct method call triggered by a button press, not something driven by `_process()`.

### Key Interfaces

```gdscript
# ── GameManager additions (canonical, self-reference removed from GDD's pseudocode) ──
var spell_upgrades: Dictionary = {}   # { StringName: int } spell_id → tier (0-3)

signal upgrade_applied(spell_id: StringName, new_tier: int)
signal open_upgrade_ui

const UPGRADE_COSTS: Array[int] = [0, 5, 8, 12]   # index = tier being purchased

const SPELL_MATERIAL: Dictionary = {
    &"fireball":       &"ember",
    &"ice_shard":      &"frost",
    &"light_bolt":     &"radiance",
    &"shadow_tendril": &"void_shard",
    &"conjure":        &"aether",
    &"rupture":        &"shatter",
}

func get_upgrade_tier(spell_id: StringName) -> int:
    return spell_upgrades.get(spell_id, 0)

func apply_upgrade(spell_id: StringName) -> bool:
    var tier: int = get_upgrade_tier(spell_id)
    if tier >= 3: return false                                    # EC-02
    var cost: int = UPGRADE_COSTS[tier + 1]
    var mat: StringName = SPELL_MATERIAL.get(spell_id, &"")
    if not spend_material(mat, cost): return false                # EC-01 — same-object call, no self-prefix
    spell_upgrades[spell_id] = tier + 1
    upgrade_applied.emit(spell_id, tier + 1)
    return true

func _ready() -> void:
    _register_upgrade_save_provider.call_deferred()   # SaveManager (#3) loads after GameManager (#2) — ADR-0017's load-order pattern

func _register_upgrade_save_provider() -> void:
    SaveManager.register_save_provider("upgrades", _save_upgrades, _load_upgrades)

func _save_upgrades() -> Dictionary:
    return { "upgrades": spell_upgrades }

func _load_upgrades(data: Dictionary) -> void:
    var raw: Dictionary = data.get("upgrades", {})
    spell_upgrades.clear()
    for id in raw:
        spell_upgrades[id] = clampi(raw[id], 0, 3)   # EC-12 — corrupted save tier clamp
```

```gdscript
# res://scripts/interactables/upgrade_shrine.gd — unchanged from GDD, canonical trigger
func _on_body_entered(body: Node2D) -> void:
    if not body.is_in_group(&"player"): return
    InteractLabel.visible = true

func _on_body_exited(body: Node2D) -> void:
    InteractLabel.visible = false

func _unhandled_input(event: InputEvent) -> void:
    if not _player_in_range: return
    if event.is_action_pressed(&"interact"):
        GameManager.open_upgrade_ui.emit()
```

```gdscript
# res://scenes/ui/UpgradeUI.tscn root script — pause contract (this ADR's core decision)
extends CanvasLayer

func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS   # keeps this UI responsive while tree is paused
    visible = false
    GameManager.open_upgrade_ui.connect(_open)

func _open() -> void:
    visible = true
    get_tree().paused = true
    _refresh_rows()
    %FirstUpgradeButton.grab_focus()   # gamepad is this project's primary input (technical-preferences.md) —
                                        # 4.6's mouse/keyboard-gamepad focus split means nothing is focused by
                                        # default; without this, ui_accept does nothing for a gamepad-only player

func _close() -> void:
    visible = false
    get_tree().paused = false

func _unhandled_input(event: InputEvent) -> void:
    if not visible: return
    if event.is_action_pressed(&"ui_cancel") or event.is_action_pressed(&"interact"):
        _close()

func _on_upgrade_button_pressed(spell_id: StringName) -> void:
    GameManager.apply_upgrade(spell_id)
    _refresh_rows()   # re-read tiers/material counts, update button states (EC-04, EC-05)
```

### Architecture Diagram

```
UpgradeShrine (Area2D, per-zone, world-placed)
  └─ interact pressed → GameManager.open_upgrade_ui.emit()

UpgradeUI (CanvasLayer, single instance, process_mode = ALWAYS)
  ├─ open_upgrade_ui received → visible=true, get_tree().paused=true
  ├─ button pressed(spell_id) → GameManager.apply_upgrade(spell_id) → refresh rows
  └─ ui_cancel/interact while open → visible=false, get_tree().paused=false

GameManager (autoload #2, default process_mode — no change needed)
  ├─ spell_upgrades: Dictionary  (owned, StringName → int tier 0-3)
  ├─ apply_upgrade(spell_id) → spend_material() [ADR-0018] → spell_upgrades[id]++ → upgrade_applied.emit()
  └─ SaveManager.register_save_provider("upgrades", ...)  [deferred, ADR-0017 pattern]

Everything else (enemies, player, Timers, projectiles):
  default process_mode PAUSABLE → frozen while UpgradeUI is open — no code changes needed,
  this is Godot's default behavior for every node that doesn't opt out

Consumers:
  Projectile scripts (fireball.gd, etc.) ← GameManager.get_upgrade_tier(spell_id) at _ready()
  HUD System                              ← GameManager.upgrade_applied (confirmation toast)
```

## Alternatives Considered

### Alternative A: Dedicated `SpellUpgradeSystem` autoload
- **Description**: New singleton owns `spell_upgrades`, separate from GameManager.
- **Pros**: Smaller GameManager surface (recurring concern, noted in ADR-0017/ADR-0018 too).
- **Cons**: ADR-0001's 11-slot roster is locked; reopening it for a system with no independent lifecycle need (no `_process()`, no cross-autoload subscription of its own) has no payoff.
- **Rejection Reason**: Consistent with the pattern established for `materials`/`seen_dialogues` — GameManager already owns every other player-progression dictionary.

### Alternative B: `GameManager` also set to `PROCESS_MODE_ALWAYS`
- **Description**: Both the UI and GameManager opt out of pause, defensively covering any future GameManager feature that might need to tick during pause.
- **Pros**: More defensive; one less thing to remember if a future feature needs it.
- **Cons**: `apply_upgrade()` is invoked directly by a button's `pressed` signal, not by `_process()` — GameManager doesn't need to keep "running" during pause for this feature to work. Broadening scope now is speculative generality for a need that doesn't exist yet.
- **Rejection Reason**: User selected the minimal-scope option; violates "no hypothetical future requirements" — can be revisited in whichever future ADR actually needs it.

## Consequences

### Positive
- Standard Godot pause-menu pattern (`process_mode = ALWAYS` on the pausing UI only) — well-understood, easy to verify, and reusable as-is for future pause surfaces (settings, death screen) without inventing a new pattern each time
- Zero autoload growth — reuses GameManager exactly as ADR-0001 anticipated
- `apply_upgrade()` is atomic (tier check → cost lookup → spend → tier increment) — no partial-upgrade state possible even under rapid button double-clicks, since `spend_material()` is itself synchronous and GDScript has no implicit yield here
- Reuses the `call_deferred()` load-order fix from ADR-0017/ADR-0018 for the same GameManager → SaveManager pattern — one consistent idiom project-wide

### Negative
- `GameManager`'s surface grows again (5th consecutive ADR to add to it — dialogue, materials, now upgrades) — surface size is now a recurring architectural cost worth monitoring in a future review
- Every future pause-capable UI must remember to set `process_mode = PROCESS_MODE_ALWAYS` explicitly — no shared base class enforces this; a forgotten flag silently makes a UI unresponsive during its own pause

### Risks

- **Gamepad focus gap (CONFIRMED by godot-specialist review, FIXED)**: Godot 4.6 separates mouse hover from keyboard/gamepad focus (per `docs/engine-reference/godot/modules/ui.md`). Gamepad is this project's primary input method (`technical-preferences.md`). Without an explicit `grab_focus()` call when the UI opens, nothing is focused and a gamepad-only player pressing `ui_accept` does nothing. **Mitigation (applied in Key Interfaces above)**: `_open()` calls `grab_focus()` on the first upgrade row's button. Every future pause-capable UI in this project must do the same — noted alongside the `process_mode = ALWAYS` contract as part of this ADR's reusable pattern.
- **Forgotten `process_mode` on a future pause UI**: Nothing enforces the `PROCESS_MODE_ALWAYS` contract beyond convention. **Mitigation**: this ADR is the canonical reference; future pause-UI ADRs must cite it rather than reinvent the pattern.
- **Double-purchase on rapid double-click**: If `_on_upgrade_button_pressed` fires twice before `_refresh_rows()` disables the button, `apply_upgrade()` could be called twice in one frame. Each call is independently atomic and correctly re-checks `spend_material()`, so a second call simply fails once materials are insufficient or tier is maxed — no double-spend, only a possible redundant no-op call. **Mitigation**: none required; the interface is already safe by construction. Note this explicitly so implementers don't add unnecessary debounce logic.
- **`SPELL_MATERIAL`/`UPGRADE_COSTS` duplicated between GameManager and GDD**: Both now list the same six mappings and four costs. If a future balance pass changes the GDD's `UPGRADE_COSTS` without updating `GameManager`, they'll silently diverge. **Mitigation**: `GameManager`'s copy is the sole runtime source of truth per this ADR — the GDD table becomes documentation, not a second live copy; balance changes must edit `game_manager.gd` directly (data-driven `.tres` externalization is out of scope for this ADR — flagged as a possible future improvement, not required at MVP for a 6-entry, 4-value table).

## GDD Requirements Addressed

| TR-ID | GDD | Requirement | How This ADR Addresses It |
|-------|-----|-------------|--------------------------|
| TR-upgrade-001 | spell-upgrade-system.md | `spell_upgrades` dictionary stored in GameManager | Declared as canonical field; self-referencing pseudocode from GDD corrected |
| TR-upgrade-002 | spell-upgrade-system.md | `apply_upgrade()`/`get_upgrade_tier()` API | Defined verbatim (self-reference removed) in Key Interfaces |
| TR-upgrade-003 | spell-upgrade-system.md | Projectile reads tier via `GameManager.get_upgrade_tier(spell_id)` | Unchanged from GDD — already registered in ADR-0001's Key Interfaces |
| TR-upgrade-004 | spell-upgrade-system.md | Upgrade UI pauses game while open, remains interactive itself | `PROCESS_MODE_ALWAYS` contract defined — first ADR to establish this project's pause pattern |
| TR-upgrade-005 | spell-upgrade-system.md | `spell_upgrades` persists via Save/Load under `"upgrades"` key, tier clamped 0-3 on load | `SaveManager.register_save_provider("upgrades", ...)`, deferred per ADR-0017 pattern; `clampi()` guard (EC-12) |
| TR-upgrade-006 | spell-upgrade-system.md | Upgrade Shrine triggers UI via `interact` action, never disappears | `UpgradeShrine` script unchanged from GDD |

## Performance Implications

- **CPU**: `apply_upgrade()` runs only on button press — negligible. Pause freezes all `_process()`/`_physics_process()` tree-wide except the UI itself — net CPU reduction while UI is open, not a cost.
- **Memory**: `spell_upgrades` — at most 6 entries (int per spell). Negligible.
- **Load Time**: No impact — UI scene loads once with the game scene, not per-shrine.
- **Frame**: Zero per-frame polling; all transitions are signal/input-driven.

## Migration Plan

No live upgrade code exists yet. Migration:

1. Add `spell_upgrades`, `UPGRADE_COSTS`, `SPELL_MATERIAL`, `apply_upgrade()`, `get_upgrade_tier()`, `upgrade_applied`, `open_upgrade_ui` to `game_manager.gd`
2. Register the deferred save provider in `GameManager._ready()`
3. Build `UpgradeShrine` scene/script per GDD (unchanged)
4. Build `UpgradeUI` `CanvasLayer` scene with `process_mode = PROCESS_MODE_ALWAYS`, 6 spell rows, wired to `open_upgrade_ui`
5. Implement per-tier effects in each projectile script, reading `GameManager.get_upgrade_tier()` at `_ready()`
6. Verify pause behavior: open UI mid-combat, confirm enemies/timers/player freeze, UI remains clickable, closing resumes correctly

## Validation Criteria

- AC-01 through AC-21 (GDD) — all carry over unchanged; this ADR does not alter any per-tier effect numbers or shrine behavior
- AC-NEW-01: `GameManager._register_upgrade_save_provider()` executes without a null-autoload error at startup (confirms `call_deferred()` applied consistently with ADR-0017/ADR-0018)
- AC-NEW-02: While `UpgradeUI` is visible and `get_tree().paused == true`, an enemy's `Timer` node (e.g. `burn_timer`) does not advance; the UI's own buttons still respond to clicks
- AC-NEW-03: Rapid double-click on an upgrade button with exactly enough materials for one purchase results in exactly one tier increase and one material deduction, not two
- AC-NEW-04: Opening the Upgrade UI with a gamepad and pressing `ui_accept` with no prior mouse interaction activates the focused (first) upgrade row — confirms `grab_focus()` closes the 4.6 dual-focus gap for gamepad-only play

## Related Decisions

- ADR-0001: Autoload Singleton Architecture — GameManager slot #2, locked 11-autoload roster (no new autoload added here)
- ADR-0002: GameManager Contract — signal surface extended with `open_upgrade_ui`, `upgrade_applied`
- ADR-0017: Dialogue System Contract — origin of the `call_deferred()` load-order pattern reused here
- ADR-0018: Material System Contract (Accepted) — `spend_material()`/`get_material_count()` consumed here
- `design/gdd/spell-upgrade-system.md` — TR-upgrade-001 through TR-upgrade-006. **Self-referencing `GameManager.spend_material()` call in `apply_upgrade()` pseudocode corrected** to a same-object call now that ownership is confirmed canonical.
