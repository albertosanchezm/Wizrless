# ADR-0019: Boss System Contract

## Status
Accepted

## Date
2026-06-25 (revised 2026-07-12 — corrected boss intro trigger pattern; see ADR Dependencies)

## Engine Compatibility

| Field | Value |
|-------|-------|
| **Engine** | Godot 4.6 |
| **Domain** | Feature (Boss / AI) |
| **Knowledge Risk** | MEDIUM — LimboAI addon (LimboHSM); verified v1.6.0 compatible with Godot 4.6 (see ADR-0009). Runtime HSM usage unverified in-engine. |
| **References Consulted** | `docs/engine-reference/godot/VERSION.md`, `docs/engine-reference/godot/breaking-changes.md`, `design/gdd/boss-system.md` |
| **Post-Cutoff APIs Used** | `LimboHSM` / `LimboState` ANYSTATE dispatch (LimboAI addon — same dependency as ADR-0009/0011/0014). `create_tween()` for barrier fade — stable since 4.0. `await get_tree().create_timer().timeout` — stable since 4.0. |
| **Verification Required** | (1) Confirm LimboHSM ANYSTATE dispatch fires correctly mid-state without re-entering the current state. (2) Confirm `create_tween().tween_property().parallel()` chain works as expected in 4.6 (no API change in breaking-changes.md). (3) Confirm `Area2D.body_entered` fires once-per-body-enter (not per frame) in 4.6. |
| **Verification Status** | LimboAI v1.6.0 required. See ADR-0009 Verification Status for full addon notes. |

## ADR Dependencies

| Field | Value |
|-------|-------|
| **Depends On** | ADR-0001 (Autoload roster — GameManager autoload #2), ADR-0002 (GameManager contract — boss signals, `is_boss_defeated()`, `save_boss_defeated()`), ADR-0007 (SIE — `process_hit()` replaces Devium legacy burn), ADR-0009 (LimboHSM pattern — HSM fight loop), ADR-0011 (BaseEnemy — `BaseBoss extends BaseEnemy`), ADR-0012 (Zone/Room System — room hosts CombatBarrier), ADR-0014 (Enemy AI System — attack state pattern, parabolic projectile formula), ADR-0017 (Dialogue System Contract — `show_dialogue_balloon()` pattern, `mark_dialogue_seen()`/`is_dialogue_seen()`, ADR pending) |
| **Enables** | ADR-0024 (Boss Dialogue UI — `death_dialogue_key` post-defeat display) |
| **Blocks** | No boss story (Devium implementation, attack states, CombatBarrier) may start until this ADR is Accepted |
| **Ordering Note** | BaseBoss cannot be implemented until BaseEnemy (ADR-0011) and LimboHSM (ADR-0009) are confirmed in project. DialogueManager autoload (#8) must be active before `start_intro_sequence()` is implemented. **Trigger pattern correction (2026-07-12)**: this ADR originally specified a `BossTrigger` Area2D + `DialogueManager.start()`/`dialogue_finished` API, copied from stale `boss-system.md` text. Corrected to match the shipped `devium.gd`/`idle_state.gd` pattern (boss-idle-state-owned trigger, `show_dialogue_balloon()`/`await balloon.tree_exited`) and `dialogue-system.md`, ahead of authoring ADR-0017. |

## Context

### Problem Statement

The boss encounter system — combat barrier, intro sequence, phase architecture, attack selection, and defeat flow — is fully specified in the GDD but has no architectural contract. Without this ADR, programmers implementing Devium will invent their own signal shapes, barrier patterns, and resource structures, diverging from the shared design and blocking HUD, Audio Feedback, and Boss Dialogue UI systems from using stable interfaces.

### Constraints

- `BaseBoss extends BaseEnemy` — cannot introduce a parallel class hierarchy
- LimboAI addon required; all boss state machines use LimboHSM ANYSTATE dispatch (no custom event system)
- GameManager is the exclusive boss signal broadcaster — boss scenes never emit boss lifecycle signals directly to HUD or Audio
- Boss defeat triggers an immediate `save_game()` (not deferred to checkpoint) — EC-14 requirement from GDD
- Data-driven: no per-boss code beyond LimboHSM state scripts; all tuning in `.tres` resource files
- Barrier deactivation on `player_died` is mandatory — EC-02 requirement; barrier must not permanently seal the room on player death

### Requirements

- 7 total bosses supportable without re-engineering the base (Devium is reference implementation)
- Phase transitions via health threshold — configurable per boss in data
- Attack selection: weighted random + no-repeat-last + distance bias — all configurable in data
- Boss defeat persisted immediately (auto-save on `die()`)
- All boss lifecycle signals conform to ADR-0002 signal signatures

## Decision

Boss encounters are implemented as a **data-driven inheritance stack** on top of BaseEnemy, with three nested resource types (`BossAttackConfig`, `BossPhaseConfig`, `BossConfig`) driving all per-boss configuration. No per-boss code is required except LimboHSM state scripts.

### Resource Types

```gdscript
# res://resources/bosses/boss_attack_config.gd
class_name BossAttackConfig
extends Resource

@export var attack_id:              StringName
@export var state_name:             StringName  # LimboState node name on boss HSM
@export var weight:                 float = 1.0
@export var preferred_dist_min:     float = 0.0
@export var preferred_dist_max:     float = 9999.0
@export var preference_weight_mult: float = 1.5
```

```gdscript
# res://resources/bosses/boss_phase_config.gd
class_name BossPhaseConfig
extends Resource

@export var phase_id:             StringName
@export var health_threshold:     float = 1.0    # transition when health/max_health <= this
@export var attack_pool:          Array[BossAttackConfig]
@export var transition_animation: StringName = &""
@export var music_layer:          int = 0        # 0 = no change
```

```gdscript
# res://resources/bosses/boss_config.gd
class_name BossConfig
extends Resource

@export var boss_id:            StringName
@export var display_name:       String
@export var max_health:         int
@export var activation_distance: float = 200.0
@export var intro_dialogue_key: StringName   # = seen_dialogues key; convention "boss_<boss_id>_intro"
@export var death_dialogue_key: StringName   # optional post-defeat dialogue
@export var element:            SpellElement
@export var drop_material:      StringName
@export var drop_amount:        int
@export var phases:             Array[BossPhaseConfig]  # ordered threshold descending
```

### BaseBoss Class

```gdscript
# res://scripts/bosses/base_boss.gd
class_name BaseBoss
extends BaseEnemy

@export var config: BossConfig

var current_phase_index: int = 0
var last_attack_id:      StringName = &""
var _intro_started:      bool = false
var _combat_started:     bool = false

@onready var _barrier: CombatBarrier = get_node("../CombatBarrier")

func _ready() -> void:
    assert(config != null, "BaseBoss: BossConfig not assigned on " + name)
    if GameManager.is_boss_defeated(config.boss_id):
        queue_free()
        return
    health = config.max_health
    max_health = config.max_health
    super()
    GameManager.boss_appeared.emit(config.boss_id, config.display_name, config.max_health)

func take_damage(amount: int, element: StringName = &"") -> void:
    super(amount, element)
    GameManager.boss_health_changed.emit(health, config.max_health)
    _check_phase_transition()

func _check_phase_transition() -> void:
    var ratio := float(health) / float(config.max_health)
    for i in range(current_phase_index + 1, config.phases.size()):
        if ratio <= config.phases[i].health_threshold:
            current_phase_index = i
            _hsm.dispatch(&"phase_transition")
            break

func select_attack() -> BossAttackConfig:
    var pool := config.phases[current_phase_index].attack_pool
    var dist  := global_position.distance_to(player.global_position)
    var candidates: Array[Dictionary] = []
    for atk: BossAttackConfig in pool:
        if atk.attack_id == last_attack_id: continue
        var w := atk.weight
        if dist >= atk.preferred_dist_min and dist <= atk.preferred_dist_max:
            w *= atk.preference_weight_mult
        candidates.append({ "atk": atk, "weight": w })
    if candidates.is_empty():
        candidates = [{"atk": pool[0], "weight": 1.0}]
    var total := candidates.reduce(func(acc, c): return acc + c["weight"], 0.0)
    var roll  := randf() * total
    var cum   := 0.0
    for c in candidates:
        cum += c["weight"]
        if roll <= cum:
            last_attack_id = c["atk"].attack_id
            return c["atk"]
    return pool[0]

func die() -> void:
    GameManager.boss_defeated.emit(config.boss_id)
    GameManager.save_boss_defeated(config.boss_id)
    GameManager.save_game()
    _barrier.deactivate()
    _spawn_material_drop()
    await get_tree().create_timer(1.5).timeout
    super()

func set_invincible(value: bool) -> void:
    _invincible = value  # checked at top of take_damage() in BaseEnemy

func start_intro_sequence() -> void:
    if _intro_started: return
    _intro_started = true
    velocity = Vector2.ZERO
    if GameManager.is_dialogue_seen(config.intro_dialogue_key):
        _start_combat()
        return
    _play_intro_sequence()

func _play_intro_sequence() -> void:
    var resource := load("res://dialogue/bosses/boss_%s.dialogue" % config.boss_id)
    assert(resource != null, "Dialogue file not found for boss: " + config.boss_id)
    var balloon := DialogueManager.show_dialogue_balloon(resource, &"start")
    await balloon.tree_exited
    GameManager.mark_dialogue_seen(config.intro_dialogue_key)
    _start_combat()

func _start_combat() -> void:
    if _combat_started: return
    _combat_started = true
    _barrier.activate()
    _hsm.dispatch(&"fight_start")
```

**Trigger ownership**: the boss itself owns its intro sequence — `IdleState._update()` checks player distance and calls `start_intro_sequence()` (matches the live `idle_state.gd`/`devium.gd` pattern and `dialogue-system.md`'s Trigger Architecture). There is no separate trigger node; `boss-system.md`'s `BossTrigger` Area2D description does not match the shipped code and is superseded by this ADR (see GDD revision flag below).

```gdscript
# res://scripts/bosses/states/idle_state.gd (shared, per-boss ACTIVATION_DISTANCE)
func _update(_delta: float) -> void:
    if not _e.player: return
    var dist := _e.global_position.distance_to(_e.player.global_position)
    if dist <= _e.config.activation_distance:
        _e.start_intro_sequence()
```

### CombatBarrier

Scene placed in every boss room by level designers. Managed entirely by the boss system — no other system calls `activate()` directly.

```gdscript
# res://scripts/bosses/combat_barrier.gd
# Scene: CombatBarrier (Node2D)
#   ├─ LeftBarrier  (StaticBody2D + CollisionShape2D + Sprite2D)
#   └─ RightBarrier (StaticBody2D + CollisionShape2D + Sprite2D)

func _ready() -> void:
    GameManager.player_died.connect(_on_player_died)
    # Barrier starts inactive (hidden, collision off)
    LeftBarrier.hide()
    RightBarrier.hide()
    LeftBarrier.get_child(0).disabled = true
    RightBarrier.get_child(0).disabled = true

func activate() -> void:
    LeftBarrier.show()
    RightBarrier.show()
    LeftBarrier.get_child(0).disabled  = false
    RightBarrier.get_child(0).disabled = false

func deactivate() -> void:
    var tween := create_tween()
    tween.tween_property(LeftBarrier,  "modulate:a", 0.0, 0.5)
    tween.parallel().tween_property(RightBarrier, "modulate:a", 0.0, 0.5)
    await tween.finished
    LeftBarrier.get_child(0).disabled  = true
    RightBarrier.get_child(0).disabled = true
    LeftBarrier.hide()
    RightBarrier.hide()

func _on_player_died() -> void:
    deactivate()  # EC-02: barrier must not trap player on respawn
```

`deactivate()` is idempotent — calling it on an already-inactive barrier is a no-op (tweening a hidden, already-zero modulate is harmless; disabling an already-disabled shape is a no-op).

### PhaseTransitionState (Shared)

Single shared state script used by all boss HSMs.

```gdscript
# res://scripts/bosses/states/phase_transition_state.gd
func _enter() -> void:
    _e.set_invincible(true)
    var phase := _e.config.phases[_e.current_phase_index]
    if phase.transition_animation != &"":
        _e.anim.play(phase.transition_animation)
        await _e.anim.animation_finished
    if phase.music_layer > 0:
        AudioSystem.activate_layer(phase.music_layer)
    _e.set_invincible(false)
    _hsm.dispatch(&"fight_resume")
```

### LimboHSM Fight Loop (Standard Pattern)

All boss HSMs follow this structure. States are implemented per-boss; the pattern is shared.

```
IdleState
  │  _update(): player within activation_distance → start_intro_sequence()
  │  (dialogue plays if unseen, else skipped) → _start_combat()
  ↓  fight_start
LevitateState  ←────────────────────────────────────┐
  │  calls select_attack() → dispatches state_name  │
  ↓                                                  │
AttackState(N)  →  end_attack ──────────────────────┘

[ANYSTATE] phase_transition → PhaseTransitionState → fight_resume → LevitateState
[ANYSTATE] die              → DeathState
```

`LevitateState` has an `@export var cooldown: float = 1.2` timer before calling `select_attack()`. All attack states implement `_exit()` to cancel in-flight timers or spawns (EC-12 guard).

### GameManager Additions (Canonical per ADR-0002)

```gdscript
# New fields on GameManager:
var defeated_bosses: Dictionary = {}  # { StringName: bool }

func is_boss_defeated(id: StringName) -> bool:
    return defeated_bosses.get(id, false)

func save_boss_defeated(id: StringName) -> void:
    defeated_bosses[id] = true
    # Caller (BaseBoss.die()) must also call save_game() immediately after
```

`mark_dialogue_seen(id: String)` / `is_dialogue_seen(id: String) -> bool` (used by `start_intro_sequence()` above) are canonical per ADR-0017 (Dialogue System Contract) — not redefined here.

Save schema key `"bosses"`:
```json
{ "bosses": { "defeated_bosses": { "devium": true } } }
```

### Devium — Reference Implementation

**File:** `res://resources/bosses/devium.tres` (BossConfig)

| Field | Value |
|-------|-------|
| `boss_id` | `&"devium"` |
| `display_name` | `"Devium"` |
| `max_health` | `200` |
| `intro_dialogue_key` | `&"devium_intro"` |
| `death_dialogue_key` | `&"devium_death"` |
| `element` | `ICE` |
| `drop_material` | `&"frost"` |
| `drop_amount` | `8` |

**Phase 1** (`health_threshold: 1.0`):

| Attack ID | State Name | Weight | Preferred Range |
|-----------|-----------|--------|-----------------|
| `atk_ice_ball` | `IceBallState` | 1.0 | dist > 200 px (mult 1.5) |
| `atk_ice_rocks` | `IceRocksState` | 1.0 | dist < 150 px (mult 1.5) |

**Phase 2** (`health_threshold: 0.6` → triggers at ≤120 HP):

| Attack ID | State Name | Weight | Preferred Range |
|-----------|-----------|--------|-----------------|
| `atk_ice_ball` | `IceBallState` | 0.8 | dist > 200 px (mult 1.5) |
| `atk_ice_rocks` | `IceRocksState` | 0.8 | dist < 150 px (mult 1.5) |
| `atk_ground_spikes` | `GroundSpikesState` | 1.2 | dist < 180 px (mult 1.3) |
| `atk_parabolic_spread` | `ParabolicSpreadState` | 1.0 | dist > 180 px (mult 1.3) |

**Devium scene structure:**
```
Devium (CharacterBody2D, class Devium extends BaseBoss)
├─ AnimatedSprite2D
├─ Hitbox (Area2D + CollisionShape2D)
├─ BurnIndicator (Node2D)          -- visible when BURNING status active
├─ LimboHSM
│   ├─ IdleState
│   ├─ LevitateState
│   ├─ IceBallState
│   ├─ IceRocksState
│   ├─ GroundSpikesState
│   ├─ ParabolicSpreadState
│   ├─ PhaseTransitionState        -- shared scene, re-used by all bosses
│   └─ DeathState
└─ @export config: BossConfig      -- devium.tres
```

### Architecture Diagram

```
Boss Room (scene)
├─ CombatBarrier (Node2D)            -- inactive at scene load
│   ├─ LeftBarrier  (StaticBody2D)   -- collision_layer: 1+3
│   └─ RightBarrier (StaticBody2D)
└─ Devium (CharacterBody2D)
     └─ LimboHSM
           ├─ IdleState                          -- owns intro trigger (player_in_range → start_intro_sequence())
           ├─ [ANYSTATE] phase_transition → PhaseTransitionState
           ├─ [ANYSTATE] die → DeathState
           └─ fight_start → LevitateState → select_attack() → AttackState(N)

Signal flow:
  IdleState._update() → BaseBoss.start_intro_sequence()
                       → DialogueManager.show_dialogue_balloon(...) → await balloon.tree_exited
                       → GameManager.mark_dialogue_seen(...)
                       → BaseBoss._start_combat() → CombatBarrier.activate() → _hsm.dispatch(fight_start)
  BaseBoss._ready()    → GameManager.boss_appeared.emit(...)
  BaseBoss.take_damage → GameManager.boss_health_changed.emit(...)
  BaseBoss.die()       → GameManager.boss_defeated.emit(...)
                       → GameManager.save_boss_defeated(...)
                       → GameManager.save_game()
                       → CombatBarrier.deactivate()
                       → MaterialDrop instantiate

  CombatBarrier ← GameManager.player_died (deactivates on player death — EC-02)

  HUD              ← boss_appeared, boss_health_changed, boss_defeated
  AudioFeedback    ← boss_appeared, boss_defeated
  BossDialogueUI   ← death_dialogue_key (via BaseBoss.die() → DialogueManager post-defeat, ADR-0024)
```

## Alternatives Considered

### Alternative A: Code-centric (each boss standalone script)
- **Description**: Each boss is a self-contained scene with no shared base class. Devium re-implements its own barrier, phase, and signal logic.
- **Pros**: No coupling between bosses. Each boss is independently deployable.
- **Cons**: 7 bosses × N systems = massive duplication. Signal shape divergence guaranteed. HUD and Audio cannot subscribe to a stable interface.
- **Rejection Reason**: GDD explicitly specifies shared BaseBoss. Duplication cost unacceptable for a 7-boss project.

### Alternative B: Component composition (no inheritance)
- **Description**: Boss behavior as composable `Node` children (PhaseComponent, AttackComponent, etc.) added to any BaseEnemy scene.
- **Pros**: More flexible. No deep inheritance.
- **Cons**: Component coordination via signals adds latency. `select_attack()` needs to cross component boundaries. Godot's scene system makes this noisy without a clear host node. GDD does not call for this.
- **Rejection Reason**: Inheritance depth (Player → CharacterBody2D, BaseEnemy → CharacterBody2D, BaseBoss → BaseEnemy) is only 3 levels — not problematic. GDD approach is cleaner for this scale.

## Consequences

### Positive
- Single `BossConfig.tres` per boss — tuning requires no code changes
- PhaseTransitionState is a shared scene, instantiated once and reused
- All boss lifecycle signals routed through GameManager — HUD and Audio subscribe once
- `is_boss_defeated()` check in `_ready()` prevents re-fight without additional game state machinery

### Negative
- All bosses must extend `BaseBoss` — a third-party-addon-dependent class. LimboAI API break requires rewriting all boss state classes (mitigated: v1.6.0 verified)
- `start_intro_sequence()`/`_start_combat()` each need re-entry guards (`_intro_started`, `_combat_started`) since `IdleState._update()` calls `start_intro_sequence()` every physics frame the player is in range until the HSM leaves IdleState

### Risks

- **LimboHSM ANYSTATE mid-state**: If ANYSTATE dispatch fires `phase_transition` while already in `PhaseTransitionState` (EC-04), `_check_phase_transition()` guard on `current_phase_index` prevents double-dispatch. Verify ANYSTATE does not re-enter state.
- **Dialogue resource path convention**: `start_intro_sequence()` loads `res://dialogue/bosses/boss_%s.dialogue % config.boss_id` by convention rather than an explicit export — if a boss's `.dialogue` file doesn't match the `boss_<boss_id>.dialogue` naming, `load()` returns null. Mitigation: `assert(resource != null, ...)` guard already in `_play_intro_sequence()`; fails loud in dev per dialogue-system.md EC-03.
- **Devium burn legacy code**: Old Devium `_fire_marked` / `_burn_timer` must be removed. BURNING status is now driven by `SpellInteractionEngine.status_applied` signal → `BurnIndicator.show()`. If legacy code is not removed, BURNING applies twice.
- **`deactivate()` called from `player_died`**: If player dies after boss death (theoretically impossible in linear design but EC-08), `deactivate()` on already-inactive barrier is idempotent — no crash.

## GDD Requirements Addressed

| TR-ID | GDD | Requirement | How This ADR Addresses It |
|-------|-----|-------------|--------------------------|
| TR-boss-001 | boss-system.md | BaseBoss extends BaseEnemy as common boss base class | `BaseBoss extends BaseEnemy` defined with canonical file path |
| TR-boss-002 | boss-system.md | BossConfig resource (.tres) drives per-boss configuration | Three resource classes: BossConfig, BossPhaseConfig, BossAttackConfig |
| TR-boss-003 | boss-system.md | CombatBarrier seals the boss room on dialogue end and deactivates on player_died | CombatBarrier.activate() called from BaseBoss._start_combat() after balloon.tree_exited; connects to GameManager.player_died |
| TR-boss-004 | boss-system.md | Intro sequence: dialogue → fight-lock trigger → combat begins | **Deviates from GDD text** (which describes a `BossTrigger` Area2D + `DialogueManager.start()`/`dialogue_finished`) — that pattern does not match the shipped `devium.gd`/`idle_state.gd` code or `dialogue-system.md`. This ADR instead codifies the boss-idle-state-owned pattern already live: `IdleState._update()` → `start_intro_sequence()` → `show_dialogue_balloon()`/`await balloon.tree_exited` → `_start_combat()`. `boss-system.md` flagged for revision (see GDD revision flag below). |
| TR-boss-005 | boss-system.md | Phase transitions via LimboHSM ANYSTATE dispatch on HP threshold | `_check_phase_transition()` in `take_damage()`; ANYSTATE `phase_transition` → PhaseTransitionState |
| TR-boss-006 | boss-system.md | Attack selection: weighted random + no-repeat-last + distance bias | `select_attack()` implementation: no-repeat-last exclusion, `preferred_dist_*` fields, cumulative roll |
| TR-boss-007 | boss-system.md | die() flow: emit boss_defeated → barrier fade → spawn material drop → wait 1.5s → queue_free | `BaseBoss.die()` sequence defined exactly |
| TR-boss-008 | boss-system.md | Signals: boss_appeared(id, name, max_hp), boss_health_changed(current, max), boss_defeated(id) | Emitted in _ready(), take_damage(), die() respectively; canonical shapes per ADR-0002 |
| TR-boss-009 | boss-system.md | Boss defeat triggers immediate save_game() | `die()` calls `GameManager.save_game()` immediately after `save_boss_defeated()` |

## Performance Implications

- **CPU**: `select_attack()` runs once per `LevitateState` entry (≈every 1.2s). Array size ≤8 attacks per phase. O(n) with tiny n — negligible.
- **Memory**: 3 resource classes per boss × 7 bosses = 21 `.tres` files. All loaded at game start via `BossConfig` export. Total memory: < 50 KB estimated.
- **Load Time**: Boss scene (`Devium.tscn`) loaded when room is entered. No impact on non-boss room loads.
- **Frame**: No per-frame GameManager polling. All events are signal-driven. `_check_phase_transition()` runs only inside `take_damage()`, not per frame.

## Migration Plan

Devium exists as live code. Migration required before any new boss story starts:

1. Create `BossAttackConfig`, `BossPhaseConfig`, `BossConfig` resource scripts at canonical paths
2. Create `devium.tres` with Devium data (HP 200, 2 phases, attack pool per GDD table)
3. Implement `BaseBoss` at `res://scripts/bosses/base_boss.gd`, including `start_intro_sequence()`/`_play_intro_sequence()`/`_start_combat()` (existing `Devium._play_intro_sequence()` logic moves up into `BaseBoss`, generalized to load `res://dialogue/bosses/boss_%s.dialogue % config.boss_id`)
4. Implement `CombatBarrier` scene and script (net-new — no barrier exists in current Devium room)
5. Update `idle_state.gd` to use `_e.config.activation_distance` instead of the hardcoded `ACTIVATION_DISTANCE` constant
6. Implement `PhaseTransitionState` shared state script
7. Refactor existing Devium scene to extend `BaseBoss`, assign `devium.tres` to `config`
8. **Remove** Devium's legacy `_fire_marked` / `_burn_timer` fields — BURNING now via SIE
9. Add `GameManager.is_boss_defeated()`, `save_boss_defeated()`, `mark_dialogue_seen()`, `is_dialogue_seen()` methods
10. Verify `player_died` signal wired to `CombatBarrier._on_player_died()`
11. Migrate `boss_appeared`/`boss_defeated` emit call sites to the 3-param/1-param signatures per ADR-0002 (current live code still emits the old 2-param/0-param shapes)

## Validation Criteria

- AC-01: Intro dialogue plays when player enters `activation_distance` of an undefeated boss (confirms IdleState-owned trigger)
- AC-02: Barrier activates after `balloon.tree_exited`
- AC-03: Boss enters LevitateState after `fight_start` dispatch
- AC-04: `boss_appeared` fires in `BaseBoss._ready()` — HUD bar visible
- AC-05: `boss_health_changed` fires on each `take_damage()` call with correct values
- AC-06: No two identical attacks in sequence (no-repeat-last rule, 10-iteration check)
- AC-07: Distance bias correct at controlled distances (≥55% preferred attack at matching range)
- AC-08: Phase 2 triggers at exactly ≤120 HP for Devium
- AC-09: Projectiles pass through boss during `PhaseTransitionState` (i-frames active)
- AC-10: Ground spikes fire left-to-right at 0.15s interval, jumpable
- AC-11: ParabolicSpread spawns exactly 5 projectiles at ±30° spread
- AC-12: Defeat sequence: death animation → `boss_defeated` → barrier fade → 8 Frost Crystals → `queue_free()`
- AC-13: Boss bar hides within one frame of `boss_defeated`
- AC-14: Boss defeat persists across quit-reload (auto-save, re-enter = no boss, no barrier)
- AC-15: Barrier deactivates within 0.5s of `player_died`; boss HP unchanged on re-entry
- AC-16: No intro re-fires on re-entry after defeat
- AC-17: Spell interactions work on boss (FROZEN + Fireball → Steam Burst double damage)
- AC-18: `set_invincible(false)` confirmed after PhaseTransitionState exits; damage lands in all other states

## Related Decisions

- ADR-0001: Autoload Singleton Architecture — GameManager at slot #2
- ADR-0002: GameManager Contract — canonical boss signal shapes, `is_boss_defeated()`, `save_boss_defeated()`
- ADR-0007: Damage API & SpellInteractionEngine — `process_hit()` replaces legacy Devium burn logic
- ADR-0009: Movement System — LimboHSM pattern origin; BaseBoss HSM follows same conventions
- ADR-0011: Enemy Base System — `BaseBoss extends BaseEnemy`; `take_damage(amount, element)` signature
- ADR-0014: Enemy AI System — attack state pattern; parabolic projectile formula used by Devium
- ADR-0017: Dialogue System Contract — `show_dialogue_balloon()`/`balloon.tree_exited` pattern, `mark_dialogue_seen()`/`is_dialogue_seen()` methods, dialogue file convention (ADR pending)
- ADR-0024: Boss Dialogue UI — `death_dialogue_key` post-defeat display (ADR pending)
- `design/gdd/boss-system.md` — TR-boss-001 through TR-boss-009. **TR-boss-004's BossTrigger/DialogueManager.start() description is stale** — flagged for GDD revision; this ADR's actual pattern matches `design/gdd/dialogue-system.md` and shipped code instead.
- `design/gdd/dialogue-system.md` — Trigger Architecture section (boss-idle-state-owned pattern this ADR adopts)
