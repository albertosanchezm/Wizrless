# ADR-0022: Audio Feedback System Contract

## Status
Accepted

## Date
2026-09-25

## Engine Compatibility

| Field | Value |
|-------|-------|
| **Engine** | Godot 4.6 |
| **Domain** | Audio |
| **Knowledge Risk** | LOW — no audio-specific breaking changes recorded for 4.4, 4.5, or 4.6 |
| **References Consulted** | `docs/engine-reference/godot/modules/audio.md`, `docs/engine-reference/godot/breaking-changes.md`, `docs/engine-reference/godot/deprecated-apis.md` |
| **Post-Cutoff APIs Used** | None — `randf_range()`, `clamp()`, and `SceneTree.node_added` are stable GDScript/Godot APIs unchanged since well before 4.3 |
| **Verification Required** | None — AudioFeedbackSystem calls only `AudioSystem.play_sfx()` (ADR-0004's public API) and standard signal connections; no direct `AudioServer`/`AudioStreamPlayer` usage |

## ADR Dependencies

| Field | Value |
|-------|-------|
| **Depends On** | ADR-0001 (Autoload Singleton Architecture — `AudioFeedbackSystem` is autoload #9, after `AudioSystem` #5 and `SpellInteractionEngine` #6), ADR-0004 (Audio System — sole consumer of `play_sfx(stream, priority, pitch_scale)`, Accepted), ADR-0002/ADR-0008 (GameManager/Health signal source — `player_damaged`, `player_died`), ADR-0001's `spell_interaction_signals` registry entry (`interaction_triggered`, `status_applied`, `status_expired` — Accepted), ADR-0011 (Enemy Base — `BaseEnemy.died` signal), ADR-0019 (Boss System — `BaseBoss.die()` calls `super()` → emits the same `died` signal) |
| **Enables** | Nothing downstream — GDD confirms AudioFeedbackSystem is a terminal Presentation-layer system |
| **Blocks** | Any story implementing `res://scripts/systems/audio_feedback_system.gd` cannot be started until this ADR is Accepted |
| **Ordering Note** | `AudioFeedbackSystem` (#9) must load after `AudioSystem` (#5) and `SpellInteractionEngine` (#6) so its `_ready()` can safely connect to both without a `call_deferred()` wrapper — confirmed by ADR-0001's autoload roster ordering. `GameManager` (#2) also precedes it. |

## Context

### Problem Statement

`design/gdd/audio-feedback-system.md` fully specifies AudioFeedbackSystem's behavior: a four-category SFX routing table, a pitch-variance formula, dynamic enemy/boss subscription via `node_added`, and 13 acceptance criteria. No ADR yet locks this as a binding contract, and — because the GDD (last updated 2026-05-05) predates two signal contracts that were subsequently locked by ADR-0001 (2026-05-10) and ADR-0008 (2026-05-23) — it references two signatures that no longer match the accepted interfaces:

1. **`status_applied` signature drift.** The GDD's "Signal Requirements on Upstream Systems" section describes `status_applied(enemy: BaseEnemy, status_id: StringName)` as a "New signal" still to be added. ADR-0001's registered `spell_interaction_signals` contract already locked this as `status_applied(enemy: BaseEnemy, status: StringName, duration: float)` — a third `duration` parameter the GDD's handler code does not account for.
2. **`HealthSystem` does not exist as a separate autoload.** The GDD's architecture diagram and Dependencies table both say `HealthSystem.player_damaged` / `HealthSystem.player_died`. ADR-0008 (Health System Contract) explicitly settled this: health logic lives inside `GameManager` (autoload #2), not a standalone Health System autoload. The correct subscription targets are `GameManager.player_damaged` and `GameManager.player_died`.

Without this ADR, the first implementer of `audio_feedback_system.gd` would wire signal connections that fail at `_ready()` (wrong autoload name) or drop a parameter silently (extra `duration` arg on `status_applied` — GDScript would raise a signal/callable arity mismatch).

### Constraints

- AudioFeedbackSystem must never touch `AudioServer` or `AudioStreamPlayer` directly — the registry's `sfx_routing` contract (ADR-0001) locks `AudioSystem.play_sfx()` as the single entry point
- AudioFeedbackSystem is a terminal system — nothing subscribes to it, so its own signal surface is empty by design
- Autoload load order requires `AudioSystem` and `SpellInteractionEngine` to exist before `AudioFeedbackSystem._ready()` runs — already guaranteed by ADR-0001's roster (#9 after #5 and #6)

### Requirements

- Route all four SFX categories (interaction, status, combat feedback, and their pitch variation) through `AudioSystem.play_sfx()` exclusively
- Subscribe dynamically to every `BaseEnemy`/`BaseBoss` instance's `died` signal, including runtime-spawned ones, via group membership (`&"enemies"`, `&"boss"`)
- Consume `interaction_triggered`, `status_applied`, and `status_expired` using the exact signatures ADR-0001 already registered — not the stale GDD signatures
- Consume `player_damaged`/`player_died` from `GameManager`, not a nonexistent `HealthSystem` autoload

## Decision

`AudioFeedbackSystem` is autoload #9 (per ADR-0001). It is a pure signal-routing layer: it connects to producer signals in `_ready()`, looks up each event in a static SFX routing table, computes a randomized pitch via the formula below, and calls `AudioSystem.play_sfx(stream, priority, pitch_scale)`. It owns no state other than the routing table constants and never manages `AudioStreamPlayer` nodes.

This ADR adopts `design/gdd/audio-feedback-system.md` as written, with the two corrections below applied to bring it into agreement with ADR-0001 and ADR-0008.

### Corrected Signal Wiring

```gdscript
# audio_feedback_system.gd — _ready()
func _ready() -> void:
    SpellInteractionEngine.interaction_triggered.connect(_on_interaction)   # ADR-0001 spell_interaction_signals
    SpellInteractionEngine.status_applied.connect(_on_status_applied)       # ADR-0001 spell_interaction_signals — CORRECTED to 3-arg
    GameManager.player_damaged.connect(_on_player_damaged)                  # ADR-0008 — CORRECTED from HealthSystem
    GameManager.player_died.connect(_on_player_died)                        # ADR-0008 — CORRECTED from HealthSystem
    get_tree().node_added.connect(_on_node_added)

func _on_interaction(enemy: BaseEnemy, interaction_name: StringName, final_damage: int) -> void:
    _play_routed(&"interaction", interaction_name)

# CORRECTED: 3-arg signature per ADR-0001's spell_interaction_signals contract.
# duration is accepted but unused — AudioFeedbackSystem does not need it for
# a one-shot apply cue; status_expired is intentionally NOT connected (GDD:
# "No separate expire sound at MVP").
func _on_status_applied(enemy: BaseEnemy, status: StringName, duration: float) -> void:
    _play_routed(&"status", status)

# CORRECTED: source is GameManager, not a HealthSystem autoload (ADR-0008).
func _on_player_damaged(amount: int) -> void:
    _play_routed(&"combat", &"player_hurt")

func _on_player_died() -> void:
    _play_routed(&"combat", &"player_death")

func _on_node_added(node: Node) -> void:
    if node.is_in_group(&"enemies") or node.is_in_group(&"boss"):
        node.died.connect(_on_enemy_died)   # BaseEnemy.died — BaseBoss inherits via super() (ADR-0019)

func _on_enemy_died() -> void:
    _play_routed(&"combat", &"enemy_death")
```

`_play_routed(category, key)` looks up `(category, key)` in the static routing table (GDD's four tables — Interaction, Status, Combat Feedback, plus the implicit boss/enemy death entries), computes `pitch_scale` via the Pitch Scale formula, and calls `AudioSystem.play_sfx(stream, priority, pitch_scale)`. Table contents (resource paths, priorities, base pitch, variance) are exactly as specified in the GDD's SFX Routing Table — this ADR does not change any of those values.

### Pitch Scale Formula

```gdscript
pitch_scale = clamp(base_pitch + randf_range(-variance, variance), 0.5, 2.0)
```

Per-SFX `base_pitch`/`variance` constants come from the routing table. `player_death` has `variance = 0.0` — always plays at exactly `1.0`, per GDD design intent (fixed, recognizable death cue).

### Key Interfaces

AudioFeedbackSystem exposes no public methods or signals — it is a pure sink, consistent with the GDD's "Downstream: None" declaration. Its only external-facing contract is which producer signals it connects to, corrected above.

### Architecture Diagram

```
SpellInteractionEngine ──interaction_triggered(enemy, interaction_name, final_damage)──┐
                        ──status_applied(enemy, status, duration)──────────────────────┤
GameManager             ──player_damaged(amount)────────────────────────────────────────┼──▶ AudioFeedbackSystem (autoload #9)
                        ──player_died─────────────────────────────────────────────────┤        │
BaseEnemy/BaseBoss      ──died (per-instance, via node_added group subscription)───────┘        ▼
                                                                                    AudioSystem.play_sfx(stream, priority, pitch_scale)
                                                                                         (ADR-0004, autoload #5)
```

## Alternatives Considered

### Alternative 1: Hardcode SFX calls at each event's call site
- **Description**: `SpellInteractionEngine` calls `AudioSystem.play_sfx()` directly when it emits `interaction_triggered`; `GameManager` does the same for `player_damaged`/`player_died`; `BaseEnemy` does the same in `die()`
- **Pros**: One fewer autoload; no signal-routing indirection
- **Cons**: Scatters SFX resource paths and priority/pitch tuning across four+ unrelated systems; any audio designer wanting to retune a sound must edit gameplay code instead of one routing table; breaks the GDD's explicit single-responsibility design ("context-aware layer between game state and the Audio System's stateless playback infrastructure")
- **Rejection Reason**: The GDD's routing-table design is deliberate and already Accepted by ADR-0004's Architecture Diagram, which shows `AudioFeedback` as a distinct producer into `play_sfx()`. Reversing this now would contradict an Accepted ADR.

### Alternative 2: AudioFeedbackSystem polls a per-frame event queue instead of connecting signals
- **Description**: Producers push events to a shared queue; AudioFeedbackSystem drains it in `_process()`
- **Pros**: Decouples emit-time from handle-time, useful if audio dispatch needed to be batched or throttled
- **Cons**: Adds a frame of latency to every SFX (audio feedback GDD explicitly wants "the same frame as the impact"); no requirement for batching/throttling exists; violates the project's established signal-first pattern (ADR-0001, ADR-0002, ADR-0021)
- **Rejection Reason**: GDD's Player Fantasy section is explicit that sound must register "before the VFX burst resolves" — same-frame signal dispatch is a hard requirement, not a nice-to-have.

## Consequences

### Positive
- Two latent signal-signature bugs (stale `status_applied` arity, nonexistent `HealthSystem` autoload) are caught and corrected before any implementation exists, avoiding a runtime connection failure at first playtest
- Zero new state ownership — AudioFeedbackSystem remains a pure terminal sink, consistent with the state-ownership graph established by prior ADRs
- Routing table stays the single point of audio-tuning truth, matching ADR-0004's `play_sfx()` design intent

### Negative
- `_on_status_applied` silently discards the `duration` parameter — acceptable per GDD design (no timed status SFX at MVP), but a future feature (e.g., a status-about-to-expire warning cue) would need to route through this same handler's `duration` argument rather than adding a second connection

### Risks
- **GDD's own diagram still says `HealthSystem`**: readers of the raw GDD without this ADR could still wire the wrong autoload. Mitigation: GDD sync applied alongside this ADR (see GDD Requirements Addressed / write approval below)
- **`node_added` fires for every node in the scene tree, not just enemies**: `_on_node_added` runs a two-group check on every node addition project-wide (UI elements, projectiles, pickups, etc.). Mitigation: the check is two `is_in_group()` calls — O(1) each — negligible even at high node-churn moments (GDD's own risk acceptance, unchanged from the GDD's design); no change needed
- **Missing/null AudioStream in routing table**: GDD's EC-09 already specifies the mitigation (dev-time `_ready()` assertion that all routing table paths load via `load()`, stripped in release builds) — carried forward unchanged into this ADR's implementation
- **Duplicate-connect noise if enemies are ever object-pooled**: `Object`/`Signal` connection teardown on `queue_free()` is automatic — no leak risk for the current freed-and-reinstantiated enemy lifecycle (confirmed by godot-specialist 2026-09-25). If enemy pooling is introduced later (reparenting via `remove_child`/`add_child` instead of freeing), `node_added` would re-fire on re-add and a second `connect()` to an already-connected `died→_on_enemy_died` pair raises a harmless but noisy `ERR_INVALID_PARAMETER` log. Not a concern today — no pooling is planned per GDD/ADR-0011 — but `_on_node_added` should guard with `if not node.died.is_connected(_on_enemy_died):` before connecting if pooling is ever added.
- **Shared global RNG stream**: `randf_range()` draws from Godot's shared global RNG (confirmed by godot-specialist 2026-09-25). Fine for cosmetic pitch variance today. If the project ever needs a seeded/deterministic RNG sequence elsewhere (seeded runs, replay verification), AudioFeedbackSystem's draws would perturb that shared stream's order — switch to a private `RandomNumberGenerator` instance at that point. No such requirement exists currently.

## GDD Requirements Addressed

| GDD System | Requirement | How This ADR Addresses It |
|------------|-------------|--------------------------|
| audio-feedback-system.md | Interaction/Status/Combat SFX routing tables, pitch variation formula | Adopted verbatim — this ADR locks them as Accepted, no value changes |
| audio-feedback-system.md | Dynamic enemy/boss subscription via `node_added` + group check | Corrected Signal Wiring section, unchanged from GDD's design |
| audio-feedback-system.md (stale) | `status_applied(enemy, status_id)` — 2-arg, described as "New signal" | Corrected to `status_applied(enemy, status, duration)` — 3-arg, matching ADR-0001's already-Accepted `spell_interaction_signals` registry entry |
| audio-feedback-system.md (stale) | `HealthSystem.player_damaged` / `HealthSystem.player_died` | Corrected to `GameManager.player_damaged` / `GameManager.player_died` per ADR-0008 (health logic lives inside GameManager, no separate autoload) |
| audio-system.md | `play_sfx(stream, priority, pitch_scale)` is the sole SFX entry point | AudioFeedbackSystem uses no other AudioSystem/AudioServer API, consistent with ADR-0004 |

## Performance Implications
- **CPU**: Signal-driven, zero per-frame cost outside the `node_added` group-membership check (two `is_in_group()` calls per node addition project-wide, O(1) each)
- **Memory**: Static routing table constants only — no runtime allocation, no pooling (AudioSystem owns the pool per ADR-0004)
- **Load Time**: Negligible — autoload `_ready()` connects ~5 signals and optionally asserts routing table paths (dev builds only)

## Migration Plan

No migration — `audio_feedback_system.gd` does not yet exist. First implementation must use the Corrected Signal Wiring above, not the GDD's as-written (stale) signal names/signatures.

## Validation Criteria
- `AudioFeedbackSystem._ready()` connects `SpellInteractionEngine.status_applied` with a 3-parameter callable (`enemy`, `status`, `duration`) — connecting a 2-parameter callable would raise a signal arity error at runtime
- `AudioFeedbackSystem._ready()` connects `GameManager.player_damaged` and `GameManager.player_died` — grep confirms no reference to a `HealthSystem` identifier anywhere in `audio_feedback_system.gd`
- All 13 GDD acceptance criteria (AC-AFB-001–AC-AFB-013) pass as written
- `grep -n "AudioServer\.\|AudioStreamPlayer" res://scripts/systems/audio_feedback_system.gd` returns zero matches (GDD's own AC-AFB-011, carried forward)

## Related Decisions
- ADR-0001: Autoload Singleton Architecture — `AudioFeedbackSystem` autoload #9; source of the already-Accepted `spell_interaction_signals` and `sfx_routing` registry contracts this ADR consumes
- ADR-0004: Audio System Contract — source of `play_sfx()`, explicitly lists this ADR (0022) as an enabled consumer
- ADR-0002 / ADR-0008: GameManager / Health System Contract — corrected signal source for `player_damaged`/`player_died`; ADR-0008 explicitly lists this ADR (0022) as an enabled consumer of `player_damaged`
- ADR-0011: Enemy Base System Contract — source of `BaseEnemy.died`
- ADR-0019: Boss System Contract — confirms `BaseBoss.die()` calls `super()`, emitting the same `died` signal
- `design/gdd/audio-feedback-system.md` — full behavioral specification this ADR locks as binding, with two signature corrections
