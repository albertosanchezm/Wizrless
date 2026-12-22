# ADR-0018: Material System Contract

## Status
Accepted

## Date
2026-07-18

## Engine Compatibility

| Field | Value |
|-------|-------|
| **Engine** | Godot 4.6 |
| **Domain** | Feature (Economy / Pickups) |
| **Knowledge Risk** | LOW — pure GDScript + `Area2D`/`CharacterBody2D` collision, no post-cutoff APIs involved |
| **References Consulted** | `docs/engine-reference/godot/VERSION.md`, `docs/engine-reference/godot/breaking-changes.md`, `design/gdd/material-system.md`, `docs/architecture/adr-0001-autoload-singleton-architecture.md`, `docs/architecture/adr-0011-enemy-base-system-contract.md` |
| **Post-Cutoff APIs Used** | None — `Area2D.body_entered`, `CircleShape2D`, `AnimationPlayer`, `get_tree().current_scene` are all stable since Godot 4.0 |
| **Verification Required** | None |

## ADR Dependencies

| Field | Value |
|-------|-------|
| **Depends On** | ADR-0001 (Autoload roster — `GameManager.materials: Dictionary` already declared as a read-only stub interface), ADR-0005 (Save/Load — `register_save_provider()` pattern for the `"materials"` payload), ADR-0011 (Enemy Base — `BaseEnemy.die()` is the canonical death hook this ADR attaches drop-spawning to) |
| **Enables** | ADR-0020 (Spell Upgrade System — sole consumer of `get_material_count()`/`spend_material()`), ADR-0021 (HUD System — subscribes to `material_collected` for pickup feedback) |
| **Blocks** | No material-drop or spell-upgrade story may start until this ADR is Accepted |
| **Ordering Note** | ADR-0019 (Boss, Accepted) already calls `BaseBoss.die() → _spawn_material_drop()` as a black-box function. This ADR defines that function's behavior — ADR-0019 requires no changes as a result. |

## Context

### Problem Statement

`material-system.md` fully specifies the materials dictionary, drop/pickup/cache flow, and spend/add API, and the pattern is referenced by two Accepted ADRs (ADR-0001's stub interface, ADR-0019's `_spawn_material_drop()` call) — but no ADR formalizes it. The GDD also contains two internal inconsistencies that block clean implementation: (1) the Enemy Drops section names the death hook `_on_die()`, but ADR-0011 (Accepted) established `BaseEnemy.die()` as the canonical death method; (2) the Enemy Drops section spawns a single `MaterialDrop` scene with `amount` set to `drop_amount`, but AC-09 describes Devium spawning "8 MaterialDrop nodes" — two different drop-spawning shapes for the same underlying mechanism.

### Constraints

- `GameManager` is the sole owner of `materials: Dictionary` (already declared read-only-to-others in ADR-0001) — no other system writes to it directly
- No inventory cap per type at MVP; economy is balanced by finite world supply (no enemy respawn, per Zone/Room System)
- Materials are deterministic — no randomized drop rolls, no random cache contents
- `MaterialDrop` and `MaterialCache` are the only two pickup scene types; both funnel through `GameManager.add_material()`
- Cache collection must survive save/load and never re-grant on re-entry

### Requirements

- `add_material()`, `spend_material()`, `get_material_count()` available globally via `GameManager`
- `material_collected` signal fires on every pickup for HUD feedback
- Boss defeats produce a visually distinct "loot burst" (see Decision) rather than a single anonymous pickup
- `materials` and `collected_caches` persist via `SaveManager.register_save_provider("materials", ...)`

## Decision

`GameManager` owns the `materials: Dictionary` and `collected_caches: Dictionary`, exposing `add_material()` / `spend_material()` / `get_material_count()` / `mark_cache_collected()` / `is_cache_collected()`. `MaterialDrop` (enemy kills, world caches use the same underlying `add_material()` call via `MaterialCache`) and `MaterialCache` are both thin `Area2D` pickup scenes that call into GameManager on `body_entered` — neither scene tracks its own state beyond a `queue_free()` guard.

### Death hook correction (resolves GDD inconsistency #1)

Material drop spawning attaches to `BaseEnemy.die()` (the canonical death method per ADR-0011), not a separate `_on_die()`. `BaseEnemy` gains `drop_material`/`drop_amount` exports and a `_spawn_material_drop()` method called from `die()` before `queue_free()`:

```gdscript
# res://scripts/enemies/base_enemy.gd — additions per this ADR
@export var drop_material: StringName = &""   # empty = no drop
@export var drop_amount:   int        = 1

const MATERIAL_DROP_SCENE := preload("res://scenes/pickups/material_drop.tscn")

var _drop_spawned: bool = false

func die() -> void:
    died.emit()
    _spawn_material_drop()
    queue_free()   # existing ADR-0011 behavior, after death animation per HSM DeathState

func _spawn_material_drop() -> void:
    # Idempotency guard: BaseBoss.die() (ADR-0019) calls _spawn_material_drop()
    # directly, then calls super() which reaches this same method again via
    # BaseEnemy.die(). Without this guard bosses would spawn double drops
    # (e.g. Devium: 16 Frost Crystals instead of 8, violating TR-boss-007/AC-09).
    if _drop_spawned: return
    _drop_spawned = true
    if drop_material == &"": return   # EC-03
    for i in range(drop_amount):
        var drop := MATERIAL_DROP_SCENE.instantiate() as MaterialDrop
        drop.material_type = drop_material
        drop.amount = 1
        var offset := Vector2(randf_range(-12.0, 12.0), randf_range(-12.0, 12.0)) if drop_amount > 1 else Vector2(0, -8)
        drop.global_position = global_position + offset
        get_tree().current_scene.add_child(drop)   # level root — survives room cleanup (EC-02)
```

`BaseBoss` (ADR-0019) inherits `_spawn_material_drop()` unchanged — no override needed, since `BossConfig.drop_material`/`drop_amount` already populate the same `@export` fields via `_ready()`.

### Scatter pattern for multi-amount drops (resolves GDD inconsistency #2)

`_spawn_material_drop()` spawns `drop_amount` separate `MaterialDrop` nodes (`amount = 1` each) at small randomized offsets when `drop_amount > 1` — this is the general-purpose implementation that produces AC-09's "8 MaterialDrop nodes" for Devium (`drop_amount = 8`) while regular enemies (`drop_amount = 1`, the common case) spawn exactly one node with no behavioral change from the GDD's original single-instantiate description. `MaterialCache` is unaffected — it remains a single node with an `amount` export (caches are a fixed find, not a burst).

### Key Interfaces

```gdscript
# ── GameManager additions (canonical) ──────────────────────────────────────────
var materials: Dictionary = {}          # { StringName: int } — read-only for non-GameManager systems
var collected_caches: Dictionary = {}   # { String: bool }

signal material_collected(type: StringName, amount: int, new_total: int)

func add_material(type: StringName, amount: int) -> void:
    materials[type] = get_material_count(type) + amount
    material_collected.emit(type, amount, materials[type])

func spend_material(type: StringName, amount: int) -> bool:
    if get_material_count(type) < amount: return false
    materials[type] -= amount
    return true

func get_material_count(type: StringName) -> int:
    return materials.get(type, 0)

func mark_cache_collected(id: String) -> void:
    collected_caches[id] = true

func is_cache_collected(id: String) -> bool:
    return collected_caches.get(id, false)

func _ready() -> void:
    _register_material_save_provider.call_deferred()   # SaveManager (#3) loads after GameManager (#2) — see ADR-0017's load-order fix

func _register_material_save_provider() -> void:
    SaveManager.register_save_provider("materials", _save_materials, _load_materials)

func _save_materials() -> Dictionary:
    return { "materials": materials, "collected_caches": collected_caches }

func _load_materials(data: Dictionary) -> void:
    materials = data.get("materials", {})                    # EC-06
    collected_caches = data.get("collected_caches", {})       # EC-07
```

```gdscript
# res://scripts/pickups/material_drop.gd — unchanged from GDD except added class_name
# class_name required so BaseEnemy._spawn_material_drop() can cast instantiate()'s
# Node return type to MaterialDrop for typed member access (material_type, amount)
class_name MaterialDrop
extends Area2D

@export var material_type: StringName = &""
@export var amount: int = 1

func _ready() -> void:
    collision_layer = 0
    collision_mask  = 2
    body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node2D) -> void:
    if not body.is_in_group(&"player"): return
    GameManager.add_material(material_type, amount)
    queue_free()
```

```gdscript
# res://scripts/pickups/material_cache.gd — unchanged from GDD
@export var cache_id:      String     = ""
@export var material_type: StringName = &""
@export var amount:        int        = 3

func _ready() -> void:
    assert(cache_id != "", "MaterialCache has no cache_id set")   # EC-04
    if GameManager.is_cache_collected(cache_id):
        queue_free()
        return
    body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node2D) -> void:
    if not body.is_in_group(&"player"): return
    GameManager.add_material(material_type, amount)
    GameManager.mark_cache_collected(cache_id)
    queue_free()
```

### Architecture Diagram

```
BaseEnemy.die() (ADR-0011 canonical death hook)
  └─ _spawn_material_drop()
       ├─ drop_amount == 1 → 1× MaterialDrop @ death_pos + Vector2(0,-8)
       └─ drop_amount  > 1 → N× MaterialDrop @ death_pos + random offset (±12px)
            each added to get_tree().current_scene (level root — survives room cleanup)

BaseBoss.die() (ADR-0019, inherits BaseEnemy._spawn_material_drop() unchanged)

MaterialDrop.body_entered(player) ──┐
MaterialCache.body_entered(player) ─┼─→ GameManager.add_material(type, amount)
                                     │     └─ material_collected.emit(type, amount, new_total)
                                     └─→ GameManager.mark_cache_collected(id)  [cache only]

GameManager.materials, collected_caches
  └─ SaveManager.register_save_provider("materials", _save_materials, _load_materials)

Consumers:
  HUD System           ← material_collected signal
  Spell Upgrade System ← get_material_count(), spend_material()
```

## Alternatives Considered

### Alternative A: Single MaterialDrop with `amount = N` for all cases (including bosses)
- **Description**: `_spawn_material_drop()` always instantiates exactly one node, setting `amount = drop_amount`.
- **Pros**: One code path, simplest possible implementation.
- **Cons**: Contradicts AC-09's explicit "8 MaterialDrop nodes" wording; loses the "loot burst" visual read for boss kills that makes an 8-material reward feel proportionate to the fight.
- **Rejection Reason**: User selected the scatter pattern to preserve AC-09's intent and give bosses a distinct, satisfying reward moment.

### Alternative B: Dedicated MaterialSystem autoload
- **Description**: New singleton separate from GameManager owns materials/caches.
- **Pros**: Keeps GameManager's surface smaller (already a recurring concern — see ADR-0017).
- **Cons**: ADR-0001's 11-slot autoload roster is locked; ADR-0001 already registered `GameManager.materials` as the canonical interface. A 12th autoload would require reopening an Accepted ADR for a system with no independent lifecycle needs.
- **Rejection Reason**: Registry conflict — no compelling justification to reopen ADR-0001's roster for this.

## Consequences

### Positive
- Resolves both GDD internal inconsistencies (death hook name, boss drop shape) before any implementation starts
- `_spawn_material_drop()` is shared by all `BaseEnemy` subclasses including bosses — zero boss-specific drop code needed
- Deterministic economy (no RNG in amounts) makes level-designer supply calculations (per GDD's `T_materials(type)` formula) exact
- Reuses the `call_deferred()` load-order pattern already established in ADR-0017 for the same GameManager → SaveManager wiring

### Negative
- `BaseEnemy` gains two more exported fields (`drop_material`, `drop_amount`) and one more method, growing an already-central base class
- Randomized scatter offsets mean boss material drops are not pixel-deterministic in position (though count and type remain fully deterministic) — acceptable since GDD's determinism requirement is about *what* drops, not exact pixel placement

### Risks

- **Double-spawn on boss death (CONFIRMED by godot-specialist review, FIXED)**: `BaseBoss.die()` (ADR-0019) calls `_spawn_material_drop()` directly, then calls `super()` which reaches `BaseEnemy.die()` — which itself calls `_spawn_material_drop()` again. Without a guard, this doubles every boss's drop count (Devium: 16 Frost Crystals instead of the specified 8, violating TR-boss-007/AC-09). **Mitigation (applied in Key Interfaces above)**: `_drop_spawned: bool` guard inside `_spawn_material_drop()` makes the method idempotent — no change needed to ADR-0019's already-Accepted call site.
- **Typed-GDScript compile error (CONFIRMED by godot-specialist review, FIXED)**: `PackedScene.instantiate()` returns `Node`; without a `class_name` on `material_drop.gd`, `drop.material_type = ...` fails GDScript's static analyzer. **Mitigation (applied above)**: `class_name MaterialDrop` added to the scene script; instantiation cast as `MATERIAL_DROP_SCENE.instantiate() as MaterialDrop`.
- **`get_tree().current_scene` as "level root"**: The GDD's `get_level()` helper (referenced here and in `hazard-system.md` for `GroundSpike` persistence) is not defined by any Accepted ADR. This ADR concretely defines it as `get_tree().current_scene` for `MaterialDrop` parenting. If Zone/Room System (ADR-0012) or a future ADR introduces a different level-root convention (e.g., a dedicated `RoomContainer` reference), this call site must be updated to match — flagged as an open cross-ADR naming gap, not unique to materials.
- **Scatter offset overlap with walls/hazards**: A boss dying near a wall could scatter drops into unreachable geometry (±12px is small, but not zero risk in tight boss-room corners). **Mitigation**: level designers should keep an unobstructed radius around boss death positions; no code-level collision check performed (matches GDD's "no collision resolution for drops" implicit assumption).
- **EC-09 restated**: Multiple overlapping drops (now more likely with the scatter pattern) each fire `body_entered` independently — already handled correctly per GDD, no change needed.

## GDD Requirements Addressed

| TR-ID | GDD | Requirement | How This ADR Addresses It |
|-------|-----|-------------|--------------------------|
| TR-material-001 | material-system.md | `GameManager.materials: Dictionary` stores counts by `StringName` type | Declared as canonical field in Key Interfaces, matches ADR-0001 stub exactly |
| TR-material-002 | material-system.md | `add_material()`/`spend_material()`/`get_material_count()` API | Defined verbatim in Key Interfaces |
| TR-material-003 | material-system.md | Enemy death spawns `MaterialDrop` via `drop_material`/`drop_amount` exports | `BaseEnemy._spawn_material_drop()`, hooked into `BaseEnemy.die()` (ADR-0011 canonical hook, corrects GDD's `_on_die()` naming) |
| TR-material-004 | material-system.md | `MaterialCache` one-time world pickups, persisted by `cache_id` | Unchanged from GDD; `mark_cache_collected()`/`is_cache_collected()` defined in Key Interfaces |
| TR-material-005 | material-system.md | Materials + caches persist via Save/Load System | `SaveManager.register_save_provider("materials", ...)`, deferred per ADR-0017's load-order pattern |
| TR-material-006 | material-system.md | AC-09: boss defeat spawns 8 distinct Frost Crystal pickups | Scatter pattern in `_spawn_material_drop()` — N nodes when `drop_amount > 1` |

## Performance Implications

- **CPU**: `_spawn_material_drop()` runs once per enemy death — instantiates at most `drop_amount` nodes (max 8 at MVP, Devium). Negligible.
- **Memory**: `materials`/`collected_caches` dictionaries — at most 6 material types + ~10s of cache IDs. Negligible.
- **Load Time**: `MATERIAL_DROP_SCENE` preloaded once per `BaseEnemy` script load — standard Godot scene caching, no repeated disk reads.
- **Frame**: No per-frame polling — all pickup logic is `Area2D.body_entered` signal-driven.

## Migration Plan

No live material-drop code currently exists (Devium's `_spawn_material_drop()` call in ADR-0019 is not yet implemented). Migration:

1. Add `materials`, `collected_caches`, and the five API methods to `game_manager.gd`
2. Register the deferred save provider in `GameManager._ready()`
3. Create `MaterialDrop` and `MaterialCache` scenes/scripts at the canonical paths
4. Add `drop_material`/`drop_amount` exports and `_spawn_material_drop()` to `base_enemy.gd`; wire into existing `die()`
5. Assign `drop_material`/`drop_amount` per enemy instance in room scenes per the MVP drop table (GDD)
6. Verify `BossConfig.drop_material`/`drop_amount` (already defined in ADR-0019) populate `BaseBoss`'s inherited exports correctly at `_ready()`

## Validation Criteria

- AC-01 (GDD): Enemy with `drop_material = &"ember"`, `drop_amount = 1` dies → exactly one `MaterialDrop` spawns at level root
- AC-02 (GDD): Player proximity triggers auto-collect; `materials[&"ember"]` increments; node freed
- AC-03 (GDD): `material_collected(type, amount, new_total)` fires with correct values on every pickup
- AC-04 (GDD): `MaterialCache` collects once; does not reappear on room re-entry
- AC-06/AC-07 (GDD): `spend_material()` returns false and leaves counts unchanged when insufficient; deducts correctly on success
- AC-09 (GDD, clarified by this ADR): Devium (`drop_amount = 8`) spawns exactly 8 separate `MaterialDrop` nodes scattered around the death position, each `amount = 1`, all collectible
- AC-NEW-01: Regular enemy with `drop_amount = 1` spawns exactly 1 node at `death_pos + Vector2(0, -8)` — confirms the scatter branch does not change single-drop behavior
- AC-NEW-02: `GameManager._register_material_save_provider()` executes without a null-autoload error at startup (confirms the `call_deferred()` fix is applied consistently with ADR-0017)
- AC-NEW-03: Devium defeat spawns exactly 8 `MaterialDrop` nodes, not 16 — confirms the `_drop_spawned` idempotency guard prevents the `BaseBoss.die() → _spawn_material_drop()` + `super() → BaseEnemy.die() → _spawn_material_drop()` double-fire

## Related Decisions

- ADR-0001: Autoload Singleton Architecture — `GameManager.materials: Dictionary` stub interface this ADR formalizes
- ADR-0005: Save/Load System Contract — `register_save_provider()` pattern followed here
- ADR-0011: Enemy Base System Contract — `BaseEnemy.die()` canonical death hook this ADR attaches to (corrects GDD's `_on_die()` naming)
- ADR-0017: Dialogue System Contract — origin of the `call_deferred()` load-order pattern reused here for `GameManager` → `SaveManager` wiring
- ADR-0019: Boss System Contract (Accepted) — `_spawn_material_drop()` call site this ADR defines; no changes required to ADR-0019
- `design/gdd/material-system.md` — TR-material-001 through TR-material-006. **Two inconsistencies corrected**: (1) death hook renamed `_on_die()` → `BaseEnemy.die()` to match ADR-0011; (2) AC-09's "8 MaterialDrop nodes" clarified as the canonical multi-drop scatter pattern, applied whenever `drop_amount > 1`.
