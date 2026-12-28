# ADR-0021: HUD System Contract

## Status
Accepted

## Date
2026-09-25

## Engine Compatibility

| Field | Value |
|-------|-------|
| **Engine** | Godot 4.6 |
| **Domain** | UI |
| **Knowledge Risk** | HIGH — Godot 4.6 is post-LLM-cutoff (cutoff ≈ 4.3); UI domain carries the dual-focus change |
| **References Consulted** | `docs/engine-reference/godot/modules/ui.md`, `docs/engine-reference/godot/breaking-changes.md`, `docs/engine-reference/godot/deprecated-apis.md` |
| **Post-Cutoff APIs Used** | None directly — HUD is display-only (no `Control` accepts focus). Godot 4.6's dual-focus split (mouse/touch vs. keyboard/gamepad) does not apply: no HUD element is focusable, clickable, or navigable. |
| **Verification Required** | Confirm `TextureProgressBar.tint_progress` and radial `FILL_MODE` used for the cooldown/boss bar overlays are unchanged in 4.6 (no breaking-changes.md entry found for `TextureProgressBar`; treat as stable pending a quick editor check). |

## ADR Dependencies

| Field | Value |
|-------|-------|
| **Depends On** | ADR-0002 (GameManager signal surface — HUD subscribes to `health_changed` is actually owned by ADR-0008, all others by ADR-0002's `GameManager`), ADR-0008 (Health System — `health_changed`), ADR-0013 (Spell Slot System — `active_spell_changed`, `slot_unlocked`, `loadout_changed`), ADR-0017 (Dialogue System — `dialogue_ended`, dim-overlay layer), ADR-0018 (Material System — `material_collected`), ADR-0019 (Boss System — `boss_appeared`, `boss_health_changed`, `boss_defeated`), ADR-0020 (Spell Upgrade System — `upgrade_applied`, modal-UI layer precedent) |
| **Enables** | ADR-0022 (Audio Feedback — may mirror this ADR's signal-subscriber pattern), ADR-0024 (Boss Dialogue UI — inherits the Canvas Layer Ordering table this ADR registers) |
| **Blocks** | Any story implementing `res://scenes/ui/hud.tscn`, `health_pip.tscn`, or `spell_slot_frame.tscn` cannot be started until this ADR is Accepted |
| **Ordering Note** | This ADR is the first to formalize numeric `CanvasLayer` values project-wide. ADR-0017 and ADR-0020 shipped without locking a layer number for the dialogue balloon or the Upgrade UI — this ADR back-fills that gap via the Canvas Layer Ordering table below. ADR-0017/ADR-0020 are not reopened; their scenes must simply be built to these numbers going forward. |

## Context

### Problem Statement

`design/gdd/hud-system.md` fully specifies the HUD's behavior — six signal sources, a `hud.gd` script with concrete implementations, formulas, and 15 acceptance criteria. What it does not do is lock the pieces that other systems must agree on before they can be built safely:

1. **Canvas layer ordering.** The GDD asserts `HUD` is `CanvasLayer, layer = 10` and that it renders above "the dialogue dim overlay (layer 5)" — but no dialogue ADR (ADR-0017) or upgrade ADR (ADR-0020) ever registered numeric layer values. ADR-0020 only says the Upgrade UI is "above HUD." Without a locked table, the next Presentation-layer ADR (Boss Dialogue UI, Audio Feedback) has no fixed reference point and risks picking a colliding number.
2. **Signal-subscriber contract.** The GDD states the HUD "never polls game state directly," but this is a design intent, not an enforced architectural rule other systems can rely on. Nothing prevents a future contributor from adding a `_process()` poll.
3. **Initial-state sync timing.** `_sync_initial_state()` is the only defense against missed signals fired before `HUD._ready()`. This needs to be a documented contract, not an implementation detail, because Health/Spell/SpellSlot ADRs must guarantee their state is readable synchronously at that point.

### Constraints

- HUD is pure UI — no gameplay state is owned here (confirmed: GDD Dependencies section states "Reverse dependencies: none")
- Godot 4.6's dual-focus split (mouse/touch vs. keyboard/gamepad) does not affect this ADR — no HUD `Control` is ever focused or clicked
- All six signal producers (Health, Spell/GameManager, SpellSlot, Boss, Material, SpellUpgrade) are already Accepted ADRs with locked signal signatures — this ADR must consume those signatures exactly as registered, not redefine them

### Requirements

- HUD must be a pure signal subscriber: zero per-frame polling of any autoload state
- HUD must render correctly above the dialogue dim overlay and below any modal UI (Upgrade Shrine, future pause menu)
- HUD must recover correct state on load without requiring the player to trigger any action (no signal replay mechanism exists in this project)
- HUD must not crash or leave stale UI when any of its six producer systems emit signals in an unexpected order or with null/empty payloads (see GDD Edge Cases EC-01–EC-10)

## Decision

The HUD is a single `CanvasLayer` scene (`res://scenes/ui/hud.tscn`, layer 10) that connects to all six producer signals in `_ready()` and never reads producer state outside of signal callbacks and one bootstrap call, `_sync_initial_state()`. This formalizes exactly the design already specified in `design/gdd/hud-system.md` as a binding architectural contract, and additionally locks the project's first canonical **Canvas Layer Ordering** table.

### Canvas Layer Ordering (new project-wide contract)

| Layer | Owner | Contents | Rationale |
|-------|-------|----------|-----------|
| 0 | World | Gameplay sprites, tilemaps, in-world nodes | Godot default; unchanged |
| 5 | Dialogue System (ADR-0017) | Dim/darken overlay shown during `dialogue_active` | Must sit above world, below HUD, so HUD elements remain legible per GDD's "Dialogue Suppression" section |
| 10 | HUD System (this ADR) | Health pips, mana bar, spell slot row, boss bar, toast stack | Persistent overlay; must be visible over the dialogue dim, invisible under any modal UI |
| 15 | Dialogue System (ADR-0017) | `ExampleBalloon` dialogue text box | Must render above HUD (HUD boss bar, health pips remain visible per GDD, but dialogue text must never be occluded by them) |
| 20 | Modal/Pause UI (ADR-0020 and future pause menu) | Upgrade Shrine UI, any future pause menu | Topmost — the only layer where `get_tree().paused = true` is legitimately set; must occlude everything below |

This table is retroactively binding on ADR-0017 (dialogue balloon must be built at layer 15, not left as an unspecified `CanvasLayer` default) and ADR-0020 (Upgrade UI must be built at layer 20). Neither ADR's existing content is amended — their scenes are simply built to these numbers when implemented, per the story that constructs them.

### Signal-Subscriber Contract (enforced pattern)

```gdscript
# hud.gd — the ONLY place HUD reads producer state outside of a signal callback
func _ready() -> void:
    GameManager.health_changed.connect(_on_health_changed)              # ADR-0008
    GameManager.mana_changed.connect(_on_mana_changed)                  # ADR-0002
    GameManager.attack_cooldown_changed.connect(_on_attack_cooldown_changed)  # ADR-0002
    SpellSlotSystem.active_spell_changed.connect(_on_active_spell_changed)   # ADR-0013
    SpellSlotSystem.slot_unlocked.connect(_on_slot_unlocked)                 # ADR-0013
    SpellSlotSystem.loadout_changed.connect(_on_loadout_changed)            # ADR-0013
    GameManager.boss_appeared.connect(_on_boss_appeared)                # ADR-0019
    GameManager.boss_health_changed.connect(_on_boss_health_changed)    # ADR-0019
    GameManager.boss_defeated.connect(_on_boss_defeated)                # ADR-0019
    GameManager.player_died.connect(_on_player_died)                    # ADR-0002
    GameManager.dialogue_ended.connect(_on_dialogue_ended)              # ADR-0017
    GameManager.material_collected.connect(_on_material_collected)      # ADR-0018
    GameManager.upgrade_applied.connect(_on_upgrade_applied)            # ADR-0020
    _sync_initial_state()

# _sync_initial_state() is the ONLY non-signal read HUD performs. It runs once,
# at the end of _ready(), after all six autoloads have already initialized
# (Godot instantiates autoloads before scene _ready() calls — see ADR-0001).
func _sync_initial_state() -> void:
    _on_health_changed(GameManager.current_health, GameManager.max_health)
    _on_mana_changed(GameManager.current_mana, 100.0)
    _rebuild_slots(SpellSlotSystem.slot_count, SpellSlotSystem.slots)
```

**Forbidden pattern**: any `_process()` or `_physics_process()` override in `hud.gd` or any child scene (`health_pip.tscn`, `spell_slot_frame.tscn`) that reads `GameManager`, `SpellSlotSystem`, or any other autoload state directly. All state changes must arrive via a connected signal. This is registered as a forbidden pattern (see Registry Update below) so future HUD-adjacent stories (damage numbers, minimap, future status-effect icons) inherit the same rule.

### Key Interfaces

HUD defines no new signals or methods consumed by other systems (GDD confirms: "Reverse dependencies: none — HUD is a pure subscriber"). Its only external-facing contract is the Canvas Layer Ordering table above, which is a coordination interface, not a code interface.

### Architecture Diagram

```
GameManager ──health_changed──────────────┐
            ──mana_changed────────────────┤
            ──attack_cooldown_changed─────┤
            ──boss_appeared───────────────┤
            ──boss_health_changed─────────┤
            ──boss_defeated───────────────┼──▶ HUD (CanvasLayer, layer 10)
            ──player_died─────────────────┤      ├─ TopLeft: HealthRow, ManaBar
            ──dialogue_ended──────────────┤      ├─ BottomCenter: SpellSlotRow
            ──material_collected──────────┤      ├─ TopCenter: BossBarContainer
            ──upgrade_applied─────────────┘      └─ ToastStack

SpellSlotSystem ──active_spell_changed────┐
                ──slot_unlocked───────────┼──▶ (same HUD node, same _ready())
                ──loadout_changed─────────┘

HUD reads NOTHING outside signal payloads + one _sync_initial_state() bootstrap call.
HUD writes NOTHING to any other system's state (pure sink).
```

## Alternatives Considered

### Alternative 1: Polling HUD (`_process()` reads GameManager each frame)
- **Description**: HUD reads `GameManager.current_health`, `.current_mana`, etc. every frame in `_process()` instead of connecting to signals
- **Pros**: No signal-connection boilerplate; trivially handles the "signal fired before `_ready()`" edge case without a separate sync method
- **Cons**: Wastes CPU every frame for state that changes rarely (health/mana update at most a few times per second); violates the event-driven pattern already established project-wide (ADR-0001, ADR-0002); GDD explicitly designed against this
- **Rejection Reason**: GDD already commits to zero polling ("It reads exclusively from signals — it never polls game state directly. Every HUD element is a subscriber, not an inspector."). Adopting polling here would silently contradict the shipped GDD and every other Accepted ADR's signal-first pattern.

### Alternative 2: Per-element independent CanvasLayers
- **Description**: Instead of one `HUD` CanvasLayer at layer 10 containing all elements, give each element (health row, mana bar, spell slot row, boss bar, toast stack) its own top-level `CanvasLayer`
- **Pros**: Elements could be shown/hidden or reordered independently without touching a shared parent scene
- **Cons**: 5 layer numbers to coordinate instead of 1; GDD's `_sync_initial_state()` and signal-connection pattern assumes a single `hud.gd` script owning all `@onready` references; no element in this project needs independent z-ordering from its siblings
- **Rejection Reason**: No requirement drives the extra complexity. The GDD's single-scene structure (`HUD → TopLeft/BottomCenter/TopCenter/ToastStack`) is sufficient and already fully specified.

## Consequences

### Positive
- Canvas Layer Ordering table gives every future Presentation-layer ADR (Audio Feedback, Spell VFX, Boss Dialogue UI, Progression) a fixed reference instead of ad hoc guessing
- Signal-subscriber contract is now enforceable in code review, not just GDD intent — a `_process()` poll on HUD state is a reviewable, ADR-documented violation
- Zero new autoload, zero new state ownership — HUD stays a pure sink, keeping the state-ownership graph (ADR-0001/0002/0008/0013/0018/0020) unchanged

### Negative
- Retroactively constrains ADR-0017 and ADR-0020 implementations to specific layer numbers (15, 20) that were not specified when those ADRs were Accepted — if either system's story was already implemented with a different layer number, it needs a one-line fix before HUD stories can verify AC-08/AC-10/AC-11 (boss bar visibility during dialogue/upgrade transitions)
- Toast system (material + upgrade) has no visual distinction between toast types at MVP (GDD-acknowledged limitation, not introduced by this ADR)

### Risks
- **Layer collision if a future ADR ignores the table**: Mitigation — the table is registered in `docs/registry/architecture.yaml` as an interface contract; `/architecture-decision` checks the registry before authoring new ADRs, surfacing a conflict automatically
- **Signal connection order in `_ready()` matters less than expected — but `_sync_initial_state()` timing does**: If a producer autoload has not finished its own internal initialization before HUD's `_ready()` runs (e.g., `SpellSlotSystem.slots` is still empty), `_sync_initial_state()` reads stale/empty data. Mitigation: autoloads initialize in `project.godot` order before any scene `_ready()` runs (Godot guarantee, confirmed ADR-0001); `SpellSlotSystem` must populate `slots` in its own `_ready()`, not lazily — this is already true per ADR-0013.
- **`Range.value` scale mismatch on `TextureProgressBar`**: `TextureProgressBar` extends `Range`, which defaults to `min_value = 0, max_value = 100`. The GDD's mana/boss bar code assigns a 0.0–1.0 ratio directly (`_mana_bar.value = current / maximum`) — unless the `.tscn` explicitly sets `max_value = 1.0` on `ManaBar` and `BossHealthBar`, the bar fills to ~1%. Confirmed by godot-specialist 2026-09-25; not a version-specific bug, unchanged Godot 4.x `Range` behavior, but easy to miss during scene setup. Mitigation: see Validation Criteria.
- **HUD `Control` nodes may swallow gameplay mouse/touch input**: `Panel` (used by `SpellSlotFrame`, `ActiveBorder`) defaults to `MOUSE_FILTER_STOP`. Sitting at layer 10 above World (layer 0), an unset `mouse_filter` could silently block mouse/touch input meant for gameplay. Confirmed by godot-specialist 2026-09-25. Mitigation: see Validation Criteria.
- **`CanvasLayer.layer` silently defaults to `1` if left unset in the editor**: nothing enforces the Canvas Layer Ordering table at the engine level — a scene that forgets to set `layer` renders at `1` (between World and the Dialogue dim overlay) without erroring, which can look plausible enough in a quick playtest to go unnoticed. Confirmed by godot-specialist 2026-09-25. Mitigation: see Validation Criteria.

## GDD Requirements Addressed

| GDD System | Requirement | How This ADR Addresses It |
|------------|-------------|--------------------------|
| hud-system.md | HUD reads exclusively from signals, never polls | Signal-Subscriber Contract formalizes this as an enforced architectural rule with a named forbidden pattern |
| hud-system.md | HUD CanvasLayer, layer = 10, renders above dialogue dim overlay (layer 5) | Canvas Layer Ordering table locks both numbers and adds the previously-unspecified dialogue balloon (15) and modal UI (20) layers |
| hud-system.md | EC-02: `_sync_initial_state()` covers signals fired before `_ready()` | Signal-Subscriber Contract documents this as the one sanctioned non-signal read, with the autoload-init-order guarantee it depends on |
| hud-system.md | EC-10: HUD loads before GameManager signals are available — guaranteed false by autoload order | Architecture Diagram + Risks section cite ADR-0001's autoload ordering guarantee explicitly |
| dialogue-system.md | Boss bar must not appear over the dialogue dim overlay until `dialogue_ended` | Canvas Layer Ordering resolves the layer-5-vs-10 relationship that made this deferral rule necessary in the first place |
| spell-upgrade-system.md | Upgrade UI opens "above HUD" | Canvas Layer Ordering assigns this a concrete number (20) instead of a relative description |

## Performance Implications
- **CPU**: Zero per-frame cost — all HUD updates are signal-driven, consistent with GDD's explicit design goal
- **Memory**: Toast stack is unbounded per GDD (EC-08 accepts visual crowding at MVP); each toast is a `Label` freed via `tween_callback` after its lifetime — no leak, bounded by realistic pickup rate
- **Load Time**: Negligible — HUD scene is small (a handful of `Control` nodes, no heavy resources); `_sync_initial_state()` is O(1) plus O(max_health) for the pip rebuild

## Migration Plan

No migration — `hud.gd` does not yet exist in a form that violates this contract (the "existing hardcoded `_fireball_portrait`" the GDD references is migrated to the SpellSlotRow as part of implementing this GDD, not as a change this ADR requires separately). If `hud.tscn`/`hud.gd` already exist with a different `CanvasLayer` value, update to layer 10 before the first HUD story is marked done.

## Validation Criteria
- `hud.tscn` root `CanvasLayer.layer == 10`, explicitly set in the `.tscn` (never left at the Godot editor default of `1`)
- `grep -n "_process\|_physics_process" res://scripts/ui/hud.gd` (and any HUD child script) returns no state-reading logic — only signal callbacks and `_sync_initial_state()`
- Dialogue balloon scene's `CanvasLayer.layer == 15`, Upgrade UI scene's `CanvasLayer.layer == 20`, both explicitly set (verified when those stories are implemented/re-verified against this ADR)
- `ManaBar.max_value == 1.0` and `BossHealthBar.max_value == 1.0` set in their respective `.tscn` files (Range default of 100 would otherwise cap visible fill at ~1%)
- All HUD `Control` nodes (`SpellSlotFrame`, `ActiveBorder`, and any future interactive-looking element) have `mouse_filter = MOUSE_FILTER_IGNORE` set, so HUD never intercepts gameplay mouse/touch input
- All 15 GDD acceptance criteria (AC-01–AC-15) pass as written

## Related Decisions
- ADR-0001: Autoload Singleton Architecture — guarantees autoload init order HUD's `_sync_initial_state()` depends on
- ADR-0002: GameManager Contract — source of `health_changed`(via ADR-0008)/`mana_changed`/`attack_cooldown_changed`/`player_died`/`dialogue_ended`/`material_collected`/`upgrade_applied`/boss signals
- ADR-0008: Health System Contract — explicitly lists this ADR (0021) as an enabled consumer of `health_changed`
- ADR-0013: Spell Slot System Contract — source of `active_spell_changed`/`slot_unlocked`/`loadout_changed`
- ADR-0017: Dialogue System Contract — dim overlay + balloon layers now locked by this ADR's table
- ADR-0018: Material System Contract — source of `material_collected`, explicitly lists this ADR as an enabled consumer
- ADR-0019: Boss System Contract — source of boss lifecycle signals
- ADR-0020: Spell Upgrade System Contract — source of `upgrade_applied`, modal-UI layer precedent formalized here
- `design/gdd/hud-system.md` — full behavioral specification this ADR locks as binding
