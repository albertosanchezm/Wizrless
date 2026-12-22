# ADR-0017: Dialogue System Contract

## Status
Accepted

## Date
2026-07-18

## Engine Compatibility

| Field | Value |
|-------|-------|
| **Engine** | Godot 4.6 |
| **Domain** | Feature (Dialogue / UI) |
| **Knowledge Risk** | HIGH — Dialogue Manager addon (v3.10.2, confirmed installed per ADR-0001; GDD's "v2" label is stale) Godot 4.6 compatibility is **unverified**. Unlike LimboAI (verified 2026-06-25, ADR-0009) and PhantomCamera2D (verified 2026-06-25, ADR-0006), no compatibility check has been run for this addon this session. |
| **References Consulted** | `docs/engine-reference/godot/VERSION.md`, `docs/engine-reference/godot/modules/ui.md`, `docs/engine-reference/godot/breaking-changes.md`, `design/gdd/dialogue-system.md`, `docs/architecture/adr-0001-autoload-singleton-architecture.md` |
| **Post-Cutoff APIs Used** | `DialogueManager.show_dialogue_balloon()` / `signal dialogue_started` / `signal dialogue_ended` (addon-owned, not engine core). `Control` dual-focus system (4.6 — mouse/keyboard focus now separate; balloon's `ui_accept`/`ui_cancel` input handling should be unaffected since it reads actions, not focus state, but verify no regression). `RichTextLabel` typewriter (`DialogueLabel` custom subclass, addon-owned) — no engine-level breaking change found in `ui.md`. |
| **Verification Required** | **BLOCKING**: (1) Confirm Dialogue Manager v3.10.2 (or latest) is listed compatible with Godot 4.6 on its GitHub/Asset Library page — same check pattern as LimboAI/PhantomCamera2D. (2) Confirm `show_dialogue_balloon()` return value and `balloon.tree_exited` signal behave identically to pre-4.6 versions. (3) Dual-focus change (4.6) reviewed by godot-specialist — non-issue at MVP since linear-only dialogue reads `ui_accept`/`ui_cancel` as actions, not focus state; re-verify only if post-MVP branching dialogue adds a focus-navigable choice list. |
| **Verification Status** | ❌ NOT VERIFIED — flagged as a blocking risk, same severity class LimboAI carried before its 2026-06-25 verification. No boss dialogue story may start implementation until this is resolved. |

## ADR Dependencies

| Field | Value |
|-------|-------|
| **Depends On** | ADR-0001 (Autoload roster — DialogueManager addon slot #8, `dialogue_active` ownership already assigned to GameManager, addon interface already declared), ADR-0002 (GameManager contract — `dialogue_started`/`dialogue_ended` signal surface), ADR-0003 (Input System — must suppress player input while `dialogue_active`), ADR-0005 (Save/Load — `seen_dialogues` payload key) |
| **Enables** | ADR-0019 (Boss System — `show_dialogue_balloon()` pattern, `mark_dialogue_seen()`/`is_dialogue_seen()`, already Accepted and consuming this contract), ADR-0024 (Boss Dialogue UI — post-defeat dialogue display, pending) |
| **Blocks** | No dialogue-triggering story (boss intro sequences) may start implementation until this ADR is Accepted AND the addon 4.6 compatibility verification above is resolved |
| **Ordering Note** | ADR-0019 (Boss) was written and Accepted before this ADR, referencing it as "ADR pending." This ADR must not contradict the interface ADR-0019 already assumed (`mark_dialogue_seen`/`is_dialogue_seen`, `show_dialogue_balloon()`/`await balloon.tree_exited` pattern) — it formalizes what ADR-0019 already assumed, correcting only the parameter type (see Decision). |

## Context

### Problem Statement

`dialogue-system.md` fully specifies dialogue triggering, persistence, and UI, and the pattern is already live in `devium.gd` — but no ADR exists to lock the contract. ADR-0001 pre-declared `GameManager.dialogue_active` and the addon's autoload interface as a stopgap, and ADR-0019 (Boss, Accepted) already built on an assumed `mark_dialogue_seen()`/`is_dialogue_seen()` API. Without this ADR, the assumed API has no canonical owner, the addon's Godot 4.6 compatibility is unverified, and the GDD's stale `String`-typed dialogue ID contradicts what ADR-0019 already implemented with `StringName`.

### Constraints

- `GameManager` is the sole owner of `dialogue_active` and the sole re-broadcaster of `dialogue_started`/`dialogue_ended` (registered in ADR-0001's `gamemanager_event_signals` registry entry) — no other system reads the addon's signals directly
- Dialogue Manager addon (v3.10.2) is the only dialogue runtime — no custom balloon UI framework
- All dialogue content lives in external `.dialogue` files, never inline strings (GDD requirement)
- No branching dialogue at MVP — linear `~ start` → `=> END` only
- Player must be fully invulnerable and input-suppressed for the entire `dialogue_active` window (GDD EC-05 decision: invulnerability over deferred-death)
- Dialogue completion persists across sessions via `SaveManager`

### Requirements

- Boss idle states trigger dialogue by calling a shared `start_intro_sequence()`-style pattern (already codified in ADR-0019) — this ADR defines the underlying primitives that pattern depends on
- `seen_dialogues` dictionary persists via `SaveManager.register_save_provider()`
- Portrait lookup is data-driven (dictionary), not hardcoded per-character branches
- Input and combat AI fully suppressed while any balloon is open

## Decision

`GameManager` wraps the Dialogue Manager addon: it subscribes to the addon's `dialogue_started`/`dialogue_ended` signals, owns `dialogue_active: bool`, owns `seen_dialogues: Dictionary`, and re-broadcasts its own `dialogue_started`/`dialogue_ended` signals to the rest of the project (already registered in ADR-0001's `gamemanager_event_signals`). Callers never touch the addon's signals directly — only `DialogueManager.show_dialogue_balloon()` (the call, not the signals) and `GameManager`'s wrapped state.

### Dialogue ID type correction

`dialogue-system.md` specifies `mark_dialogue_seen(id: String)` / `is_dialogue_seen(id: String) -> bool`. ADR-0019 (Accepted) already calls `GameManager.mark_dialogue_seen(config.intro_dialogue_key)` where `intro_dialogue_key: StringName`. This ADR makes **`StringName` canonical** for both methods — consistent with every other id-like field in the project (`boss_id`, `ability_id`, `status`). The GDD's `String` signature is stale and flagged for revision below.

### Key Interfaces

```gdscript
# ── GameManager additions (canonical, supersedes dialogue-system.md's String signature) ──
var dialogue_active: bool = false          # read-only for all non-GameManager systems (per ADR-0001)
var seen_dialogues: Dictionary = {}        # { StringName: bool }

func mark_dialogue_seen(id: StringName) -> void:
    seen_dialogues[id] = true

func is_dialogue_seen(id: StringName) -> bool:
    return seen_dialogues.get(id, false)

func _ready() -> void:
    # DialogueManager (#8) and SaveManager (#3) load AFTER GameManager (#2) per
    # ADR-0001's roster — an earlier autoload can never reference a later one
    # synchronously in _ready(). call_deferred() runs after all 11 autoloads
    # finish loading, before the first frame.
    _connect_dialogue_manager.call_deferred()
    _register_save_provider.call_deferred()

func _connect_dialogue_manager() -> void:
    DialogueManager.dialogue_started.connect(_on_dialogue_started)
    DialogueManager.dialogue_ended.connect(_on_dialogue_ended)

func _register_save_provider() -> void:
    SaveManager.register_save_provider("dialogue", _save_dialogue, _load_dialogue)

func _on_dialogue_started(_resource: DialogueResource) -> void:
    dialogue_active = true
    dialogue_started.emit()

func _on_dialogue_ended(_resource: DialogueResource) -> void:
    dialogue_active = false
    dialogue_ended.emit()

func _save_dialogue() -> Dictionary:
    return { "seen_dialogues": seen_dialogues }

func _load_dialogue(data: Dictionary) -> void:
    seen_dialogues = data.get("seen_dialogues", {})   # EC-07: defaults to {} on old saves
```

```gdscript
# ── Caller pattern (boss idle states, per ADR-0019 — unchanged by this ADR) ──
var resource := load("res://dialogue/bosses/boss_%s.dialogue" % boss_id)
assert(resource != null, "Dialogue file not found: " + str(boss_id))   # EC-03
var balloon := DialogueManager.show_dialogue_balloon(resource, &"start")
await balloon.tree_exited
GameManager.mark_dialogue_seen(dialogue_id)   # StringName
```

### Portrait Registry (data-driven, per GDD)

```gdscript
# res://addons/dialogue_manager/example_balloon/example_balloon.gd (customized)
const PORTRAIT_REGISTRY: Dictionary = {
    "devium": "res://assets/sprites/bosses/boss_devium_portrait.png",
}

func _update_portrait(character_name: String) -> void:
    var path: String = PORTRAIT_REGISTRY.get(character_name.to_lower(), "")
    portrait.visible = path != ""
    portrait.texture = load(path) if path != "" else null
```

Replaces the existing hard-coded `if character == "devium"` branch. Adding a new speaking character requires only a dictionary entry — no code change (EC-06: unregistered character shows name label, no portrait, no crash).

### Input & Combat Suppression (per ADR-0003 dependency)

- Player script checks `GameManager.dialogue_active` in `_physics_process()` — movement and spell-cast input skipped while true
- Boss HSM: `IdleState`/combat states halt (`velocity = Vector2.ZERO`) while `dialogue_active`; enforced by the boss owning its own trigger (ADR-0019) and never dispatching `fight_start` until after `balloon.tree_exited`
- Player invulnerability: Health System (ADR-0008, once written) must check `GameManager.dialogue_active` before applying damage — full invulnerability during dialogue, no deferred-death queue (GDD EC-05 decision)

### Architecture Diagram

```
DialogueManager (addon autoload, slot #8)
  │ dialogue_started(resource) / dialogue_ended(resource)
  ▼
GameManager (autoload, slot #2)
  │ owns: dialogue_active: bool, seen_dialogues: Dictionary
  │ re-emits: dialogue_started, dialogue_ended  (per ADR-0001 gamemanager_event_signals)
  ▼
Consumers (read GameManager, never the addon directly):
  ├─ Player script          → dialogue_active gates movement/spell input
  ├─ Health System           → dialogue_active gates damage application
  ├─ Boss HSM (IdleState)    → owns trigger; awaits balloon.tree_exited before fight_start
  ├─ HUD                     → dialogue_started/ended hides/shows HUD elements
  └─ SaveManager             → seen_dialogues via register_save_provider("dialogue", ...)

Caller flow (boss intro, unchanged from ADR-0019):
  IdleState._update() → start_intro_sequence()
    → load dialogue resource → assert not null (EC-03)
    → DialogueManager.show_dialogue_balloon(resource, &"start")
    → await balloon.tree_exited
    → GameManager.mark_dialogue_seen(dialogue_id: StringName)
    → _start_combat()
```

## Alternatives Considered

### Alternative A: Consumers read DialogueManager addon directly
- **Description**: HUD, Health System, Movement each subscribe to the addon's `dialogue_started`/`dialogue_ended` directly; no GameManager wrapping.
- **Pros**: One less indirection layer.
- **Cons**: Contradicts ADR-0001, which already registered `GameManager.dialogue_active` as the read-only interface for all non-GameManager systems and listed `dialogue_started`/`dialogue_ended` as GameManager-produced signals in the `gamemanager_event_signals` registry entry. Would require reopening an Accepted ADR.
- **Rejection Reason**: Already foreclosed by ADR-0001's registered interface contract.

### Alternative B: Dedicated DialogueState autoload (not GameManager)
- **Description**: New singleton owns `dialogue_active` and `seen_dialogues`, separate from GameManager.
- **Pros**: Keeps GameManager's surface smaller.
- **Cons**: ADR-0001's autoload roster is locked at 11 slots; adding a 12th requires amending an Accepted ADR. `dialogue_active` is already registered in `docs/registry/architecture.yaml` as GameManager-owned.
- **Rejection Reason**: Registry conflict — `state_ownership: dialogue_active` already names GameManager as `owner_system`.

### Alternative C: `String` dialogue IDs per GDD literal text
- **Description**: Keep `mark_dialogue_seen(id: String)` matching the GDD verbatim.
- **Pros**: No GDD revision needed.
- **Cons**: ADR-0019 (Accepted) already calls the method with a `StringName` argument (`config.intro_dialogue_key`); GDScript's implicit `StringName`→`String` coercion works at the call site but leaves the canonical type undocumented and inconsistent with every other id field in the project.
- **Rejection Reason**: User confirmed `StringName` as canonical (see Decision) to match established project convention and the already-Accepted ADR-0019 call site.

## Consequences

### Positive
- Single wrapping point (GameManager) — HUD, Health, Movement never touch the addon's signals, matching the exclusive-broadcaster pattern already used for boss and spell-interaction signals
- Formalizes the API ADR-0019 already assumed — no rework needed there
- Data-driven portrait registry removes the last hardcoded per-character branch in dialogue UI
- `seen_dialogues` persistence follows the established `register_save_provider()` pattern — no new save mechanism

### Negative
- GameManager's surface grows further (already large per ADR-0002) — dialogue wrapping adds 2 fields + 2 methods + 2 signal handlers
- Addon compatibility with Godot 4.6 remains unverified — real risk of blocking implementation start (see Risks)

### Risks

- **Addon 4.6 incompatibility (HIGH, unmitigated)**: Unlike LimboAI/PhantomCamera2D, Dialogue Manager v3.10.2's Godot 4.6 support has not been checked this session. If incompatible, the entire boss intro flow (and thus every boss story) is blocked until either a compatible version is found or the addon is replaced. **Mitigation**: run the same verification pass LimboAI received (check GitHub/Asset Library listing) before any dialogue story starts implementation — tracked as a blocking item, not resolved by this ADR.
- **Dual-focus regression (4.6)**: Non-issue at MVP — linear-only dialogue (no branching choices) advances via `Input.is_action_just_pressed("ui_accept"/"ui_cancel")`, not `Control.has_focus()`, so the 4.6 mouse/keyboard focus split does not apply. **Forward-looking note**: if post-MVP branching dialogue adds a focus-navigable choice list, re-verify focus behavior then.
- **GameManager → later-autoload load-order bug (CONFIRMED by godot-specialist review)**: `GameManager` is autoload #2; `DialogueManager` (#8) and `SaveManager` (#3) load after it. Godot instantiates autoloads sequentially — an earlier autoload's `_ready()` cannot synchronously reference a later one; both calls would hit a null/not-yet-existing autoload at startup. **Mitigation (applied in Key Interfaces above)**: `GameManager._ready()` defers both the `DialogueManager` signal connection and the `SaveManager.register_save_provider()` call via `call_deferred()`, which runs after all 11 autoloads finish loading. This is a load-order bug, not merely a "code bug" — future GameManager additions that reference later-loading autoloads from `_ready()` must use the same pattern.
- **`assert()` stripped in release builds**: The `assert(resource != null, ...)` null-guard in the caller pattern only fires in debug/editor runs — exported release builds silently continue with a null resource, which will error inside `show_dialogue_balloon(null)`. Acceptable per EC-03's "fail loud in dev" intent, but implementers should not assume it protects shipped builds.
- **`StringName` → `String` coercion at `show_dialogue_balloon()` call site**: `&"start"` is passed where the addon's `title` param is typed `String` — works via Godot's implicit coercion, same as the `mark_dialogue_seen` case addressed in Decision. Noted for consistency, not a functional risk.
- **EC-10 (addon error exit)**: If the addon exits a balloon via an error path instead of `=> END`, `dialogue_ended` may not fire, leaving `dialogue_active` stuck true. **Mitigation** (per GDD): also clear `dialogue_active = false` from the Boss `DeathState` and any other terminal state, not solely from `_on_dialogue_ended`.

## GDD Requirements Addressed

| TR-ID | GDD | Requirement | How This ADR Addresses It |
|-------|-----|-------------|--------------------------|
| TR-dialogue-001 | dialogue-system.md | Dialogue Manager addon is the dialogue runtime | Confirmed as v3.10.2 (already corrected in ADR-0001); no custom balloon framework |
| TR-dialogue-002 | dialogue-system.md | `show_dialogue_balloon()` / `await balloon.tree_exited` is the only trigger mechanism | Codified in Key Interfaces and Architecture Diagram; matches ADR-0019's existing usage |
| TR-dialogue-003 | dialogue-system.md | Dialogue content external, one `.dialogue` file per boss | Unchanged from GDD; `load()` + `assert(resource != null)` guard (EC-03) |
| TR-dialogue-004 | dialogue-system.md | `GameManager.dialogue_active` suppresses gameplay input | Field owned by GameManager per ADR-0001; wrapping logic defined here |
| TR-dialogue-005 | dialogue-system.md | Portrait registry is data-driven, not hardcoded per character | `PORTRAIT_REGISTRY` dictionary replaces `if character == "devium"` branch |
| TR-dialogue-006 | dialogue-system.md | `seen_dialogues` persists across sessions via save system | `SaveManager.register_save_provider("dialogue", ...)` per ADR-0001 pattern |
| TR-dialogue-007 | dialogue-system.md | Player invulnerable during `dialogue_active` (EC-05 decision) | Documented as a Health System (ADR-0008) constraint in Decision section |
| TR-dialogue-008 | dialogue-system.md | Boss idle state owns trigger, not a central `BossTrigger` Area2D | Matches ADR-0019's already-Accepted trigger pattern; this ADR does not reintroduce the stale `BossTrigger` description |

## Performance Implications

- **CPU**: Signal-driven — zero polling. `_physics_process()` check of `dialogue_active` is a single bool read per frame in Player/Boss scripts — negligible.
- **Memory**: `seen_dialogues` dictionary — one bool per boss (7 bosses max at MVP) — negligible. `PORTRAIT_REGISTRY` — one string path per speaking character — negligible.
- **Load Time**: `.dialogue` files loaded on-demand per boss room entry, not preloaded at game start — no impact on initial load time.
- **Frame**: No per-frame GameManager polling from the dialogue wrapper itself — all transitions are signal-driven (`dialogue_started`/`dialogue_ended`).

## Migration Plan

`devium.gd` already contains an ad-hoc version of this pattern (`_get_dialogue_manager()` fallback, inline portrait check). Migration:

1. Add `dialogue_active`, `seen_dialogues`, `mark_dialogue_seen()`, `is_dialogue_seen()` to `game_manager.gd`
2. Connect `DialogueManager.dialogue_started`/`dialogue_ended` in `GameManager._ready()`; re-emit GameManager's own signals
3. Register `SaveManager.register_save_provider("dialogue", ...)` in `GameManager._ready()`
4. Replace `example_balloon.gd`'s hardcoded `if character == "devium"` with `PORTRAIT_REGISTRY` dictionary lookup
5. Remove `devium.gd`'s `_get_dialogue_manager()` fallback if it duplicates GameManager's connection logic; verify DialogueManager autoload is always present per ADR-0001 slot #8 before removing (EC-02 still requires a null-safety guard if the addon is ever disabled)
6. Run the addon Godot 4.6 compatibility check (Verification Required) before any new boss story starts

## Validation Criteria

- AC-01: `GameManager.dialogue_active` flips true within one frame of `DialogueManager.dialogue_started` firing
- AC-02: `GameManager.dialogue_active` flips false within one frame of `DialogueManager.dialogue_ended` firing
- AC-03: `mark_dialogue_seen(id: StringName)` / `is_dialogue_seen(id: StringName)` round-trip correctly within a session
- AC-04: `seen_dialogues` persists through `SaveManager.save_game()` / `load_game()` and survives an app restart
- AC-05: Old save files (missing `dialogue` key) load with `seen_dialogues = {}` (EC-07), no crash
- AC-06: Portrait shows for registered characters (case-insensitive), hidden with no crash for unregistered characters (EC-06)
- AC-07: Player movement and spell input fully suppressed while `dialogue_active == true`
- AC-08: Player takes zero damage from an active hazard while `dialogue_active == true`
- AC-09: `dialogue_active` clears even if a balloon exits via a non-`=> END` path (EC-10) — verified via forced `queue_free()` on the balloon in a test scene
- AC-10 (BLOCKING, pre-implementation): Dialogue Manager v3.10.2 (or the version actually installed) confirmed compatible with Godot 4.6 via Asset Library/GitHub listing
- AC-11: Empty-scene startup produces zero null-autoload errors from `GameManager._connect_dialogue_manager()` / `_register_save_provider()` — confirms the `call_deferred()` fix resolves the load-order bug identified in Risks

## Related Decisions

- ADR-0001: Autoload Singleton Architecture — DialogueManager addon slot #8, `dialogue_active` state ownership, addon interface declaration (this ADR formalizes the wrapping logic ADR-0001 assumed)
- ADR-0002: GameManager Contract — `dialogue_started`/`dialogue_ended` signal surface
- ADR-0003: Input System Context Manager — must consult `dialogue_active` to suppress input
- ADR-0005: Save/Load System Contract — `register_save_provider()` pattern this ADR follows for `seen_dialogues`
- ADR-0019: Boss System Contract (Accepted) — consumer of `mark_dialogue_seen()`/`is_dialogue_seen()`/`show_dialogue_balloon()` pattern this ADR formalizes; no changes required to ADR-0019 as a result of this ADR
- `design/gdd/dialogue-system.md` — TR-dialogue-001 through TR-dialogue-008. **`mark_dialogue_seen`/`is_dialogue_seen` signature is stale** (specifies `String`, this ADR makes `StringName` canonical) — flagged for GDD revision.
