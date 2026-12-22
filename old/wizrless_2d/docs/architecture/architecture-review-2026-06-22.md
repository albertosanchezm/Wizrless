# Architecture Review Report

> **Date:** 2026-06-22
> **Engine:** Godot 4.6
> **Reviewer:** /architecture-review (full)
> **Prior Review:** docs/architecture/architecture-review-2026-05-10.md (FAIL — 0 ADRs)

---

## Review Scope

| Item | Count |
|------|-------|
| GDDs reviewed | 23 (22 MVP + progression-system) |
| ADRs reviewed | 16 (ADR-0001 → ADR-0016) |
| TRs in registry (before this run) | 147 |
| New TRs registered this run | 6 (TR-progression-001–006) |
| **Total TRs evaluated** | **153** |

---

## Traceability Summary

| Status | Count | % |
|--------|-------|---|
| ✅ Covered | 101 | 66.0% |
| ⚠️ Partial | 4 | 2.6% |
| ❌ Gap | 48 | 31.4% |
| **Total** | **153** | **100%** |

**Improvement from prior review:** 0% → 66.0% covered (16 ADRs created in May 20 commit)

### Layer Breakdown

| Layer | TRs | Covered | Partial | Gap |
|-------|-----|---------|---------|-----|
| Foundation | 23 | 23 ✅ | 0 | 0 |
| Core | 31 | 31 ✅ | 0 | 0 |
| Feature | 65 | 44 ✅ | 1 ⚠️ | 20 ❌ |
| Presentation | 28 | 2 ✅ | 3 ⚠️ | 23 ❌ |
| Progression (new) | 6 | 0 ✅ | 0 | 6 ❌ |

---

## Coverage Gaps (no ADR exists)

### Feature Layer Gaps

#### Dialogue System — Missing: ADR-0017
```
❌ TR-dialogue-002: Two entry points: show_dialogue_balloon() and show_dialogue_balloon_scene()
   Suggested ADR: "/architecture-decision Dialogue System Contract"
   Domain: UI / Integration
   Engine Risk: MEDIUM (Dialogue Manager v2 addon, 4.6 compatibility unverified)

❌ TR-dialogue-003: PORTRAIT_REGISTRY dictionary maps speaker IDs to portrait textures
   Suggested ADR: "/architecture-decision Dialogue System Contract"
   Domain: Data / UI
   Engine Risk: LOW

❌ TR-dialogue-006: seen_dialogues set persisted in save payload to prevent re-trigger
   Suggested ADR: "/architecture-decision Dialogue System Contract"
   Domain: Persistence
   Engine Risk: LOW
```

#### Material System — Missing: ADR-0018
```
❌ TR-material-001: Six material types, one per spell element
   Suggested ADR: "/architecture-decision Material System Contract"
   Domain: Data
   Engine Risk: LOW

❌ TR-material-003: MaterialDrop Area2D auto-collected on player proximity
   Suggested ADR: "/architecture-decision Material System Contract"
   Domain: Physics / Interaction
   Engine Risk: LOW

❌ TR-material-004: Finite world supply — drops do not respawn
   Suggested ADR: "/architecture-decision Material System Contract"
   Domain: Design / Persistence
   Engine Risk: LOW

❌ TR-material-005: MaterialCache persistence via SaveManager.is_cache_collected/mark_cache_collected
   Suggested ADR: "/architecture-decision Material System Contract"
   Domain: Persistence
   Engine Risk: LOW

❌ TR-material-006: Signal: material_collected(type, amount, new_total)
   Suggested ADR: "/architecture-decision Material System Contract"
   Domain: Integration
   Engine Risk: LOW
```

#### Boss System — Missing: ADR-0019
```
❌ TR-boss-001: BaseBoss extends BaseEnemy as common boss base class
   Suggested ADR: "/architecture-decision Boss System Contract"
   Domain: Architecture
   Engine Risk: LOW

❌ TR-boss-002: BossConfig resource (.tres) drives per-boss configuration
   Suggested ADR: "/architecture-decision Boss System Contract"
   Domain: Data
   Engine Risk: LOW

❌ TR-boss-003: CombatBarrier seals the boss room on dialogue end and deactivates on player_died
   Suggested ADR: "/architecture-decision Boss System Contract"
   Domain: Gameplay / Integration
   Engine Risk: LOW

❌ TR-boss-004: BossTrigger one-shot Area2D activates BossIdleState
   Suggested ADR: "/architecture-decision Boss System Contract"
   Domain: Gameplay
   Engine Risk: LOW

❌ TR-boss-005: Phase transitions via LimboHSM ANYSTATE dispatch on HP threshold
   Suggested ADR: "/architecture-decision Boss System Contract"
   Domain: AI / LimboAI
   Engine Risk: HIGH (LimboAI 4.6 compatibility unverified)

❌ TR-boss-006: Attack selection: weighted random + no-repeat-last + distance bias
   Suggested ADR: "/architecture-decision Boss System Contract"
   Domain: AI
   Engine Risk: LOW

❌ TR-boss-007: die() flow: emit boss_defeated → barrier fade → spawn material drop → wait 1.5s → queue_free
   Suggested ADR: "/architecture-decision Boss System Contract"
   Domain: Lifecycle / Integration
   Engine Risk: LOW
```

#### Upgrade System — Missing: ADR-0020
```
❌ TR-upgrade-001: Three tiers per spell with material costs [5, 8, 12]
   Suggested ADR: "/architecture-decision Spell Upgrade System Contract"
   Domain: Economy / Data
   Engine Risk: LOW

❌ TR-upgrade-002: Element-locked materials: each spell uses only its element's material
   Suggested ADR: "/architecture-decision Spell Upgrade System Contract"
   Domain: Economy
   Engine Risk: LOW

❌ TR-upgrade-004: UpgradeShrine in-world interactable opens upgrade UI
   Suggested ADR: "/architecture-decision Spell Upgrade System Contract"
   Domain: Interaction / UI
   Engine Risk: LOW

❌ TR-upgrade-005: Signal: upgrade_applied(spell_id, new_tier)
   Suggested ADR: "/architecture-decision Spell Upgrade System Contract"
   Domain: Integration
   Engine Risk: LOW

❌ TR-upgrade-006: Tier effects may invoke player methods (e.g. heal); requires HealthSystem.heal API
   Suggested ADR: "/architecture-decision Spell Upgrade System Contract"
   Domain: Integration
   Engine Risk: LOW
```

### Presentation Layer Gaps

#### HUD System — Missing: ADR-0021
```
❌ TR-hud-001: HUD root is a CanvasLayer at layer 10
❌ TR-hud-002: Pure subscriber pattern — HUD never polls, all updates signal-driven
❌ TR-hud-003: Health pip row dynamically rebuilds when max_health changes
❌ TR-hud-004: Mana bar with low-mana color shift at MANA_LOW_THRESHOLD=25
❌ TR-hud-005: Spell slot row 1–5 dynamic frames with cooldown radial overlay
❌ TR-hud-006: Boss bar deferred until dialogue_ended; reveals with 0.5s fade-in [W-06]
❌ TR-hud-007: Material toast 2.0s and upgrade toast 2.5s lifetimes; stack vertically
❌ TR-hud-008: HUD elements suppressed while GameManager.dialogue_active is true [W-06]
   Suggested ADR: "/architecture-decision HUD System Contract"
   Domain: UI / Presentation
   Engine Risk: MEDIUM (dual-focus UI change in Godot 4.6)
```

#### Spell VFX System — Missing: ADR-0023
```
❌ TR-vfx-002: StatusVFXComponent attached as child of each enemy scene
❌ TR-vfx-003: Per-spell projectile scenes own their own VFX
❌ TR-vfx-004: Interaction burst scenes preloaded into BURST_SCENES dictionary
❌ TR-vfx-005: Interaction bursts spawned to scene root (survive enemy queue_free)
❌ TR-vfx-006: Hit flash on every projectile contact (white modulate, 0.05s + 0.10s)
❌ TR-vfx-007: Design budget: ≤12 simultaneous CPUParticles2D emitters per room
   Suggested ADR: "/architecture-decision Spell VFX System Contract"
   Domain: Rendering / Performance
   Engine Risk: MEDIUM (glow rework in 4.6)
```

#### Audio Feedback System — Missing: ADR-0022
```
❌ TR-audiofb-002: SFX routing table maps event → (resource_path, priority, base_pitch, pitch_variance)
❌ TR-audiofb-003: Interaction SFX priorities: steam_burst HIGH, cryoblast HIGH, others NORMAL
❌ TR-audiofb-004: Status SFX priorities: frozen NORMAL, burning/marked LOW
❌ TR-audiofb-005: Combat feedback: player_hurt GUARANTEED, player_death GUARANTEED (variance 0)
❌ TR-audiofb-006: Pitch formula: clamp(base_pitch + randf_range(-variance, variance), 0.5, 2.0)
❌ TR-audiofb-007: Dynamic enemy subscription via get_tree().node_added [W-07 GDD revision needed]
   Suggested ADR: "/architecture-decision Audio Feedback System Contract"
   Domain: Audio / Integration
   Engine Risk: LOW
```

#### Boss Dialogue UI — Missing: ADR-0024
```
❌ TR-bossui-001: WizrlessBossBalloon custom Dialogue Manager balloon at CanvasLayer layer=5
❌ TR-bossui-002: DimOverlay alpha 0.55, entry tween 0.3s ease-out, exit 0.25s ease-in
❌ TR-bossui-003: can_advance input guard blocks advance during tweens
❌ TR-bossui-004: HUD boss bar deferred until dialogue_ended (paired with TR-hud-006)
❌ TR-bossui-005: BOSS_BAR_REVEAL_DURATION 0.5s fade-in after dialogue_ended
❌ TR-bossui-006: PortraitFrame hidden if not in PORTRAIT_REGISTRY or texture null
   Suggested ADR: "/architecture-decision Boss Dialogue UI Contract"
   Domain: UI / Presentation
   Engine Risk: LOW
```

### Progression System Gaps (new — no ADR yet)

#### Progression System — Missing: ADR-0025
```
❌ TR-progression-001: Four movement ability unlocks tied to story milestones
❌ TR-progression-002: Spell slot count unlock progression: 1→2→3→4 slots
❌ TR-progression-003: HealthUpgrade Area2D pickup with deduplication via SaveManager flags
❌ TR-progression-004: GateLock StaticBody2D enforces world gating per ability state
❌ TR-progression-005: ProgressionSystem subscribes to GameManager.boss_defeated signal
❌ TR-progression-006: Ability unlock state in GameManager.abilities_unlocked: Dictionary[StringName, bool]
   Suggested ADR: "/architecture-decision Progression System Contract"
   Domain: Gameplay / Integration
   Engine Risk: LOW
```

---

## Partial Coverage

```
⚠️ TR-ai-004: Weighted attack selection with no-repeat-last rule
   Covered by: ADR-0014 (defines the rule), deferred to "ADR-0020" for boss implementation
   Gap: ADR-0019/Boss System ADR does not yet exist. C-04 also notes wrong number referenced.

⚠️ TR-health-004: Signals: health_changed(current, max), player_damaged(amount), player_died
   Covered by: ADR-0008 (full health signals), ADR-0002 (only covers boss_defeated/boss_appeared)
   Gap: ADR-0002 signal surface is incomplete — see Conflict C-03.

⚠️ TR-hud-006 / TR-bossui-004: Boss bar deferred until dialogue_ended (cross-system invariant)
   Covered by: Neither HUD ADR nor Boss Dialogue UI ADR exists yet.
   Gap: Both ADR-0021 and ADR-0024 must jointly enforce this timing.

⚠️ TR-dialogue-004 / TR-health-006: dialogue_active flag suppressess damage AND HUD
   Covered by: ADR-0001 (flag exists), ADR-0002 (flag field in GameManager state), ADR-0008 (honored in damage flow)
   Gap: No ADR documents that HUD must also honor this flag (TR-hud-008 gap).
```

---

## Cross-ADR Conflicts

### Conflict C-01: ADR-0001 vs ADR-0003 — Autoload Roster Mismatch
**Type:** Data ownership / State management
**ADR-0001 claims:** 10 autoloads in exact load order, slot #10 = SpellVFXSpawner
**ADR-0003 claims:** InputContextManager is autoload #11 — added without amending ADR-0001
**Impact:** Autoload roster is split across two ADRs with no single source of truth. Programmers implementing from ADR-0001 alone will miss InputContextManager. If project.godot diverges from either ADR, no canonical document to audit against.
**Resolution options:**
1. Amend ADR-0001 to add slot #11 (InputContextManager) and note that ADR-0003 manages its contract
2. Add a standalone `autoload-manifest.md` as the canonical roster, with both ADRs referencing it

### Conflict C-02: ADR-0006 — Wrong Dependency Reference
**Type:** Integration contract conflict
**ADR-0006 claims:** Depends on ADR-0007 for player_damaged/player_died signals
**Reality:** Those signals are defined in ADR-0008 (Health System Contract). ADR-0007 is Damage API.
**Impact:** A programmer reading ADR-0006 will check ADR-0007 for signal definitions and find none there. Signal wiring for camera-shake-on-damage is undocumented in practice.
**Resolution options:**
1. Edit ADR-0006 "Depends On" field to reference ADR-0008 instead of ADR-0007

### Conflict C-03: ADR-0002 — Incomplete GameManager Signal Surface
**Type:** Integration contract conflict / Data ownership
**ADR-0002 claims:** Defines complete GameManager signal set (boss signals, player_died, dialogue_started/ended)
**Other ADRs add without amending ADR-0002:**
- ADR-0010 adds: `spell_cast(spell, direction)`, `mana_changed(current, max)`, `attack_cooldown_changed(remaining, total)`
- ADR-0012 adds: `zone_entered(zone)`, `zone_first_visit(zone)`
- ADR-0013 references: `GameManager.is_attack_active: bool` (not defined in ADR-0002)
**Impact:** GameManager contract is scattered across 4 ADRs. Incomplete in ADR-0002. Any system subscribing only to ADR-0002 will miss 5+ signals. `is_attack_active` has no canonical home.
**Resolution options:**
1. Amend ADR-0002 to include the complete signal surface and property surface (is_attack_active)
2. Create a separate ADR defining GameManager as an event hub with centralized signal registry

### Conflict C-04: ADR-0011 — Wrong Boss ADR Number
**Type:** Integration contract conflict
**ADR-0011 claims:** Boss System is ADR-0020
**All other ADRs claim:** Boss System is ADR-0019
**Impact:** When ADR-0011 is read, any attempt to cross-reference the Boss ADR finds nothing at ADR-0020. The placeholder wrong number also appears in ADR-0014's TR-ai-004 deferral.
**Resolution options:**
1. Edit ADR-0011 "Depends On" / references to say ADR-0019 (matches all other ADRs)
2. Edit ADR-0014 TR-ai-004 note to reference ADR-0019

---

## ADR Dependency Order

### Topological Sort (16 existing ADRs)

**Foundation — no dependencies:**
1. ADR-0001: Autoload Singleton Architecture
2. ADR-0003: Input System / Context Manager
3. ADR-0004: Audio System Contract

**Depends on Foundation:**
4. ADR-0002: GameManager Contract (depends on ADR-0001)
5. ADR-0005: Save/Load System Contract (depends on ADR-0001)
6. ADR-0006: Camera System Contract (depends on ADR-0001, ADR-0008)

**Core layer:**
7. ADR-0008: Health System Contract (depends on ADR-0002)
8. ADR-0009: Movement System Contract (depends on ADR-0002)
9. ADR-0010: Spell System Contract (depends on ADR-0002, ADR-0003)
10. ADR-0011: Enemy Base System Contract (depends on ADR-0007)
11. ADR-0007: Damage API / Spell Interaction Contract (depends on ADR-0001, ADR-0002)
12. ADR-0004: Audio System Contract (no deps — already listed)

**Feature layer:**
13. ADR-0012: Zone/Room System Contract (depends on ADR-0001, ADR-0002, ADR-0005)
14. ADR-0013: Spell Slot System Contract (depends on ADR-0001, ADR-0010)
15. ADR-0014: Enemy AI System Contract (depends on ADR-0011)
16. ADR-0015: Hazard System Contract (depends on ADR-0008)
17. ADR-0016: Checkpoint/Respawn System Contract (depends on ADR-0002, ADR-0005, ADR-0012)

### Unresolved Dependencies

```
⚠️ ADR-0006 Depends On ADR-0007 — but the dependency should be ADR-0008 (C-02)
   Camera shake subscribes to player_damaged/player_died — defined in ADR-0008, not ADR-0007.

⚠️ ADR-0011 references ADR-0020 for Boss System — ADR-0019 is the planned number (C-04)
   Boss subclass extension is blocked pending ADR-0019.

⚠️ ADR-0014 TR-ai-004 deferred to "ADR-0020" for Boss attack selection
   Should reference ADR-0019 once created.
```

---

## Engine Compatibility Issues

### Engine Audit Results

| Item | Value |
|------|-------|
| Engine | Godot 4.6 |
| ADRs with Engine Compatibility section | 14 / 16 |
| ADRs missing Engine Compatibility section | ADR-0015, ADR-0016 |

### HIGH RISK — Addon Compatibility Unverified

```
🔴 LimboAI (LimboHSM) — Godot 4.6 compatibility NOT verified
   Used by: ADR-0009 (Movement System), ADR-0011 (Enemy Base), ADR-0014 (Enemy AI)
            and planned for ADR-0019 (Boss — TR-boss-005)
   Risk: LimboHSM API may have changed between the version tested and Godot 4.6.
         Jolt physics (now default in 4.6) may affect CharacterBody2D interactions
         that LimboHSM states depend on.
   Required action: Verify LimboAI changelog for Godot 4.4/4.5/4.6 compatibility
                    before writing any Movement, Enemy, or Boss stories.

🔴 PhantomCamera2D — Godot 4.6 API NOT verified
   Used by: ADR-0006 (Camera System)
   Risk: pcam.visible = false as deactivation mechanism, priority system behavior,
         and NoiseEmitter2D API may have changed in 4.4–4.6.
   Required action: Verify PhantomCamera2D release notes for Godot 4.6 compatibility
                    before writing Camera System stories.
```

### MEDIUM RISK — Verified Mitigations in ADRs

```
⚠️ FileAccess.store_* return type changed in Godot 4.4 (was void, now returns bool)
   ADR-0005: Mitigated via DirAccess.rename_absolute() atomic write — does not rely
             on deprecated store_* return type assumption.

⚠️ TileMap deprecated in Godot 4.3, removed path in 4.5+
   ADR-0012: Explicitly requires TileMapLayer — correct. GDDs revised accordingly.
```

### LOW RISK — Confirmed Safe

```
✅ intersect_circle() — never existed in any Godot 4.x
   Prior GDD used this API; fixed in May 20 commit.
   ADR-0007 correctly uses intersect_shape() + PhysicsShapeQueryParameters2D + CircleShape2D.

✅ D3D12 default on Windows (Godot 4.6)
   No ADR relies on D3D11-specific rendering behavior. Safe.

✅ Glow rendered before tonemapping (Godot 4.6 change)
   No ADR specifies glow behavior assumptions. Safe (verify visually post-implementation).

✅ Dual-focus UI (Godot 4.6 — mouse/touch focus separate from keyboard/gamepad)
   Not addressed in any current ADR. LOW RISK for MVP (no gamepad+mouse simultaneous
   requirement specified). Flag for input system validation during implementation.
```

### Missing Engine Compatibility Sections

```
ADR-0015 (Hazard System) — no Engine Compatibility section
  Risk: Hazard types use Area2D overlap; confirm collision layer behavior unchanged in 4.6/Jolt.

ADR-0016 (Checkpoint System) — no Engine Compatibility section
  Risk: Checkpoint uses Area2D body_entered; confirm signal timing unchanged.
```

---

## GDD Revision Flags

| GDD | Assumption | Reality (ADR/engine-reference) | Action |
|-----|-----------|-------------------------------|--------|
| spell-interaction-engine.md | `intersect_circle()` for AoE | Does not exist in any Godot 4.x; use `intersect_shape()` + CircleShape2D | **RESOLVED in May 20 commit** |
| health-system.md | No mention of dialogue_active invulnerability | ADR-0008 step 1 checks `dialogue_active` before damage — GDD must document this | Revise GDD (W-02) |
| zone-room-system.md | Room._ready() calls set_respawn() unconditionally | Must guard: `if checkpoint_room != self.scene_file_path` (ADR-0012, ADR-0016) | Revise GDD (W-01) |
| hud-system.md | Boss bar shown when boss_appeared fires | ADR-0002/0006 sequence requires delay until dialogue_ended | Revise GDD (W-06) |
| audio-feedback-system.md | node_added subscribes only to &"enemy" group | ADR-0011 uses both &"enemy" and &"boss" — audiofb must cover both | Revise GDD (W-07) |
| hazard-system.md | Damage values assumed against old HP scale | ADR-0008 sets BASE_HEALTH=6 to max=14 — calibrate spike/zone/kill values | Recalibrate (B-01) |

---

## Architecture Document Coverage

`docs/architecture/architecture.md` does not exist. No top-level architecture document to validate.

All 23 systems have GDD documents. 16 of 25+ planned ADRs exist.

**Systems with GDD but no ADR (8 remaining):**

| # | System | Planned ADR | Priority |
|---|--------|-------------|----------|
| 1 | Boss System | ADR-0019 | 🔴 BLOCKER (most referenced missing ADR) |
| 2 | Spell Upgrade System | ADR-0020 | HIGH (referenced by ADR-0001, ADR-0002) |
| 3 | Dialogue System | ADR-0017 | HIGH (addon risk) |
| 4 | Material System | ADR-0018 | HIGH |
| 5 | HUD System | ADR-0021 | MEDIUM |
| 6 | Audio Feedback System | ADR-0022 | MEDIUM |
| 7 | Spell VFX System | ADR-0023 | MEDIUM |
| 8 | Boss Dialogue UI | ADR-0024 | MEDIUM |
| 9 | Progression System | ADR-0025 | LOW (no downstream dependencies yet) |

---

## Verdict

### 🟡 CONCERNS

**Improvement from prior review:** 🔴 FAIL (0% coverage, May 10) → 🟡 CONCERNS (66% coverage, June 22)

Foundation and Core layers are **100% covered**. All 54 Foundation + Core TRs have ADRs.
Feature and Presentation layers have **significant gaps** (43 TRs uncovered), but no Foundation or Core layer gaps remain.

### Blocking Issues (must resolve before PASS)

```
B-01: ADR-0019 (Boss System Contract) does not exist
      — Referenced by ADR-0001, ADR-0002, ADR-0011, ADR-0014 as a dependency
      — TR-boss-001 through TR-boss-007 all have ❌ gap status
      — LimboHSM boss phase transitions (TR-boss-005) also carry HIGH addon risk

B-02: ADR-0002 signal surface incomplete (Conflict C-03)
      — spell_cast, mana_changed, attack_cooldown_changed, zone_entered, zone_first_visit
        all emitted on GameManager but not defined in its contract ADR
      — is_attack_active: bool has no canonical definition location

B-03: LimboAI + PhantomCamera2D Godot 4.6 compatibility unverified
      — Cannot safely author stories for Movement, Enemy, Camera systems until verified
      — Verification is a prerequisite for pre-production story backlog authoring
```

### Non-Blocking Issues (resolve before affected stories are written)

```
W-01: Fix Conflict C-01 (ADR-0001 roster incomplete — missing InputContextManager slot #11)
W-02: Fix Conflict C-02 (ADR-0006 wrong dependency: ADR-0007 → ADR-0008)
W-03: Fix Conflict C-04 (ADR-0011 wrong boss ADR number: ADR-0020 → ADR-0019)
W-04: Write ADR-0017 (Dialogue System) before Dialogue, Boss, or HUD stories
W-05: Write ADR-0020 (Upgrade System) before Upgrade Shrine or HUD upgrade toast stories
W-06: Write ADR-0021 (HUD System) before any UI implementation stories
W-07: Write ADR-0022 (Audio Feedback), ADR-0023 (VFX), ADR-0024 (Boss Dialogue UI) before Presentation stories
W-08: Write ADR-0018 (Material System) before any material drop / collection stories
W-09: Write ADR-0025 (Progression System) before any ability gate or unlock stories
W-10: Add Engine Compatibility sections to ADR-0015 and ADR-0016
```

### Required ADRs (prioritised implementation order)

| Priority | ADR | System | Unblocks |
|----------|-----|--------|---------|
| 🔴 1 | ADR-0019 | Boss System Contract | 7 TR gaps, ADR-0014 partial fix, B-01 |
| 🔴 2 | ADR-0002 amendment | GameManager signal surface | B-02, ADR-0010/0012/0013 references |
| HIGH 3 | ADR-0017 | Dialogue System Contract | TR-dialogue-002, -003, -006 |
| HIGH 4 | ADR-0018 | Material System Contract | TR-material-001, -003–006 |
| HIGH 5 | ADR-0020 | Spell Upgrade System Contract | TR-upgrade-001, -002, -004–006 |
| MED 6 | ADR-0021 | HUD System Contract | 8 TR gaps, W-06 |
| MED 7 | ADR-0022 | Audio Feedback System Contract | 6 TR gaps |
| MED 8 | ADR-0023 | Spell VFX System Contract | 6 TR gaps |
| MED 9 | ADR-0024 | Boss Dialogue UI Contract | 6 TR gaps |
| LOW 10 | ADR-0025 | Progression System Contract | 6 TR gaps (no downstream deps yet) |

---

## Output Files

| File | Path | Status |
|------|------|--------|
| This review report | `docs/architecture/architecture-review-2026-06-22.md` | ✅ Written |
| Traceability index | `docs/architecture/traceability-index.md` | ✅ Written |
| TR registry | `docs/architecture/tr-registry.yaml` | ✅ Updated (version 4, +6 progression TRs) |

**Prior review:** `docs/architecture/architecture-review-2026-05-10.md` — archived, superseded by this report.
