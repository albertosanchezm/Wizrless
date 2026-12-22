# Architecture Traceability Index

> **Last Updated:** 2026-06-22
> **Source Review:** `docs/architecture/architecture-review-2026-06-22.md`
> **Total TRs:** 153 | ✅ 101 covered | ⚠️ 4 partial | ❌ 48 gaps

---

## How to Read

| Column | Meaning |
|--------|---------|
| TR-ID | Stable requirement ID from `tr-registry.yaml` |
| Requirement (short) | Abbreviated requirement description |
| ADR | ADR(s) that cover this requirement |
| Status | ✅ Covered / ⚠️ Partial / ❌ Gap |

---

## Foundation Layer

### Input System (5 TRs — ADR-0003)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-input-001 | 21 canonical actions in InputMap | ADR-0003 | ✅ |
| TR-input-002 | Context stack: gameplay / dialogue / ui | ADR-0003 | ✅ |
| TR-input-003 | Radial deadzone 0.20 on analog stick | ADR-0003 | ✅ |
| TR-input-004 | UI stick threshold 0.60 for repeat events | ADR-0003 | ✅ |
| TR-input-005 | Keyboard/mouse + gamepad bindings per action | ADR-0003 | ✅ |

### Audio System (7 TRs — ADR-0004)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-audio-001 | Five buses: Master, Music, SFX, UI, Voice | ADR-0004 | ✅ |
| TR-audio-002 | SFX pool: 16 AudioStreamPlayer slots | ADR-0004 | ✅ |
| TR-audio-003 | Priority eviction: GUARANTEED > HIGH > NORMAL > LOW | ADR-0004 | ✅ |
| TR-audio-004 | Music state machine, 9 states, priority-driven | ADR-0004 | ✅ |
| TR-audio-005 | BOSS_PREFIGHT→BOSS_FIGHT: track length is the clock | ADR-0004 | ✅ |
| TR-audio-006 | Voice ducking −6 dB, reference-counted | ADR-0004 | ✅ |
| TR-audio-007 | play_sfx(stream, priority, pitch_scale) sole SFX entry | ADR-0001, ADR-0004 | ✅ |

### Save/Load System (6 TRs — ADR-0005)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-save-001 | JSON + atomic write (write to .tmp, rename) | ADR-0005 | ✅ |
| TR-save-002 | Save triggers: checkpoint, boss defeat, zone transition | ADR-0005 | ✅ |
| TR-save-003 | Provider registration: register_save_provider(key, save_fn, load_fn) | ADR-0001, ADR-0005 | ✅ |
| TR-save-004 | Flag API: SaveManager.get_flag/set_flag | ADR-0005 | ✅ |
| TR-save-005 | save_version field for migration support | ADR-0005 | ✅ |
| TR-save-006 | Known save keys registered | ADR-0005 | ✅ |

### Camera System (5 TRs — ADR-0006)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-camera-001 | PhantomCamera2D addon for all camera modes | ADR-0006 | ✅ |
| TR-camera-002 | Four priority levels: EXPLORATION 0, COMBAT 10, BOSS_ROOM 20, DIALOGUE 25 | ADR-0006 | ✅ |
| TR-camera-003 | Deactivation via visibility (never set_priority(-1)) | ADR-0006 | ✅ |
| TR-camera-004 | Player death → scene reload → pcam priorities reset | ADR-0006 | ✅ |
| TR-camera-005 | DIALOGUE pcam activated by Narrative System (not Boss) | ADR-0006 | ✅ |

---

## Core Layer

### Health System (7 TRs — ADR-0008)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-health-001 | BASE_HEALTH=6, max=14 with 4 upgrades (UPGRADE_INCREMENT=2) | ADR-0008 | ✅ |
| TR-health-002 | IFRAME_DURATION=0.8s after damage | ADR-0008 | ✅ |
| TR-health-003 | 7-step damage flow | ADR-0008 | ✅ |
| TR-health-004 | Signals: health_changed, player_damaged, player_died | ADR-0002 ⚠️, ADR-0008 ✅ | ⚠️ |
| TR-health-005 | respawn() restores current = max | ADR-0008 | ✅ |
| TR-health-006 | Damage honors dialogue_active flag (invulnerable) | ADR-0008 | ✅ |
| TR-health-007 | heal(amount) clamps to max, emits health_changed | ADR-0008 | ✅ |

### Movement System (5 TRs — ADR-0009)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-movement-001 | LimboHSM 7 states: Idle, Run, Jump, Fall, Dash, Attack, Death | ADR-0009 | ✅ |
| TR-movement-002 | SPEED=90, JUMP_VELOCITY=-325, GRAVITY=900, FALL_GRAVITY=1400 | ADR-0009 | ✅ |
| TR-movement-003 | Dash: DASH_SPEED=220, DASH_DURATION=0.18s | ADR-0009 | ✅ |
| TR-movement-004 | Ability gating via GameManager.has_ability(id) | ADR-0001, ADR-0002, ADR-0009 | ✅ |
| TR-movement-005 | Player root is CharacterBody2D, move_and_slide() | ADR-0009 | ✅ |

### Spell System (7 TRs — ADR-0010)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-spell-001 | SpellResource data model | ADR-0010 | ✅ |
| TR-spell-002 | Six MVP spells with damage/mana values | ADR-0010 | ✅ |
| TR-spell-003 | MAX_MANA=100, MANA_REGEN_RATE=10/s, MANA_REGEN_DELAY=1.5s | ADR-0010 | ✅ |
| TR-spell-004 | ATTACK_COOLDOWN=1.5s shared global cooldown | ADR-0010 | ✅ |
| TR-spell-005 | Cast flow: mana → cooldown → AttackState → anim → spawn → signal | ADR-0010 | ✅ |
| TR-spell-006 | Signals: mana_changed, attack_cooldown_changed, spell_cast | ADR-0010 | ✅ |
| TR-spell-007 | Cast bound to action 'cast' (W-03 reconciliation) | ADR-0010 | ✅ |

### Enemy Base System (12 TRs — ADR-0011)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-enemy-001 | BaseEnemy extends CharacterBody2D | ADR-0011 | ✅ |
| TR-enemy-002 | take_damage(amount: int, element: StringName) API | ADR-0007, ADR-0011 | ✅ |
| TR-enemy-003 | Groups: &"enemy" regular, &"boss" bosses | ADR-0011 | ✅ |
| TR-enemy-004 | died signal on health ≤ 0 | ADR-0011 | ✅ |
| TR-enemy-005 | HP range: regular 5–30, bosses 100–300 | ADR-0011 | ✅ |
| TR-enemy-006 | No iframes on base enemies | ADR-0011 | ✅ |
| TR-enemy-007 | active_statuses: Dictionary on each enemy | ADR-0011 | ✅ |
| TR-enemy-008 | speed_modifier: float = 1.0, set to 0.0/0.5 by statuses | ADR-0011 | ✅ |
| TR-enemy-009 | health_changed(current, maximum) signal on BaseEnemy | ADR-0011 | ✅ |
| TR-enemy-010 | burn_timer: Timer required child node | ADR-0011 | ✅ |
| TR-enemy-011 | _ready() connects SIE status signals | ADR-0011 | ✅ |
| TR-enemy-012 | DamageNumber.spawn() called from take_damage() | ADR-0011 | ✅ |

---

## Feature Layer

### Zone/Room System (7 TRs — ADR-0012)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-zone-001 | Room scene loaded into RoomContainer (not nested under player) | ADR-0012 | ✅ |
| TR-zone-002 | Player persists across room transitions | ADR-0012 | ✅ |
| TR-zone-003 | ZoneResource (.tres) for logical zone grouping | ADR-0012 | ✅ |
| TR-zone-004 | RoomExit Area2D with required_ability gates traversal | ADR-0012 | ✅ |
| TR-zone-005 | Transition: fade 0.3s → free old → load new → physics frame → reposition → fade in | ADR-0012 | ✅ |
| TR-zone-006 | Room state persistence via SaveManager flag API | ADR-0005, ADR-0012 | ✅ |
| TR-zone-007 | Room._ready() guards set_respawn() if checkpoint in same room | ADR-0012, ADR-0016 | ✅ |

### Spell Slot System (7 TRs — ADR-0013)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-slot-001 | SpellSlotSystem is autoload singleton | ADR-0001, ADR-0013 | ✅ |
| TR-slot-002 | slots: Array[SpellResource], 1–5 entries | ADR-0013 | ✅ |
| TR-slot-003 | active_index tracks selected slot | ADR-0013 | ✅ |
| TR-slot-004 | Slot count tied to story milestones | ADR-0013 | ✅ |
| TR-slot-005 | Cycling skips null slots | ADR-0013 | ✅ |
| TR-slot-006 | Save payload: slot_count, known/equipped spell IDs, active_index | ADR-0013 | ✅ |
| TR-slot-007 | Signals: active_spell_changed, slot_unlocked, loadout_changed | ADR-0013 | ✅ |

### Enemy AI System (5 TRs — ADR-0014)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-ai-001 | LimboHSM 4-state AI: Patrol→Aggro→Attack→Return | ADR-0014 | ✅ |
| TR-ai-002 | All AI tuning via @export (data-driven per enemy scene) | ADR-0014 | ✅ |
| TR-ai-003 | chase_speed < SPEED (90 px/s) invariant | ADR-0014 | ✅ |
| TR-ai-004 | Weighted attack selection, no-repeat-last (boss/complex) | ADR-0014, pending ADR-0019 | ⚠️ |
| TR-ai-005 | Parabolic projectile spawn formula | ADR-0014 | ✅ |

### Hazard System (3 TRs — ADR-0015)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-hazard-001 | Three types: GroundSpike, DamageZone, KillZone | ADR-0015 | ✅ |
| TR-hazard-002 | All damage via GameManager.take_damage() | ADR-0001, ADR-0002, ADR-0015 | ✅ |
| TR-hazard-003 | Damage values calibrated to HP scale 6–14 (B-01) | ADR-0015 | ✅ |

### Checkpoint/Respawn System (4 TRs — ADR-0016)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-checkpoint-001 | Checkpoint Area2D with one-shot _activated flag | ADR-0016 | ✅ |
| TR-checkpoint-002 | On activate: GameManager.set_checkpoint() → save_game() | ADR-0001, ADR-0002, ADR-0016 | ✅ |
| TR-checkpoint-003 | Respawn priority: same room > other room > entrance | ADR-0016 | ✅ |
| TR-checkpoint-004 | Room._ready() guards set_respawn() on checkpoint match | ADR-0016 | ✅ |

### Dialogue System (6 TRs — ADR-0017 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-dialogue-001 | Dialogue Manager v2 addon as runtime | ADR-0001 | ✅ |
| TR-dialogue-002 | show_dialogue_balloon() and show_dialogue_balloon_scene() | — | ❌ |
| TR-dialogue-003 | PORTRAIT_REGISTRY maps speaker IDs to textures | — | ❌ |
| TR-dialogue-004 | GameManager.dialogue_active flag suppresses input + grants invulnerability | ADR-0001, ADR-0002 | ✅ |
| TR-dialogue-005 | Signals: dialogue_started, dialogue_ended | ADR-0002 | ✅ |
| TR-dialogue-006 | seen_dialogues persisted to prevent re-trigger | — | ❌ |

### Material System (6 TRs — ADR-0018 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-material-001 | Six material types (one per element) | — | ❌ |
| TR-material-002 | GameManager.materials: Dictionary stores counts | ADR-0002 | ✅ |
| TR-material-003 | MaterialDrop Area2D auto-collected on proximity | — | ❌ |
| TR-material-004 | Finite world supply — drops do not respawn | — | ❌ |
| TR-material-005 | MaterialCache persistence via SaveManager | — | ❌ |
| TR-material-006 | Signal: material_collected(type, amount, new_total) | — | ❌ |

### Spell Interaction Engine (12 TRs — ADR-0007)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-interaction-001 | SpellInteractionEngine is autoload singleton | ADR-0001, ADR-0007 | ✅ |
| TR-interaction-002 | Three status effects: frozen 3s, burning 4s, marked 5s | ADR-0007 | ✅ |
| TR-interaction-003 | Five interactions (Steam Burst, Cryoblast, Extinguish, Amplify, Inferno) | ADR-0007 | ✅ |
| TR-interaction-004 | process_hit(enemy, base_damage, element) sole entry point | ADR-0007 | ✅ |
| TR-interaction-005 | Status tick covers &"enemy" AND &"boss" groups | ADR-0007 | ✅ |
| TR-interaction-006 | take_damage element type unified as StringName | ADR-0007, ADR-0011 | ✅ |
| TR-interaction-007 | Signal: interaction_triggered(enemy, interaction_name, final_damage) | ADR-0007 | ✅ |
| TR-interaction-008 | Signal: status_applied(enemy, status, duration) | ADR-0007 | ✅ |
| TR-interaction-009 | Signal: status_expired(enemy, status) | ADR-0007 | ✅ |
| TR-interaction-010 | Derived statuses: stunned 1.5s, slowed 2.0s | ADR-0007 | ✅ |
| TR-interaction-011 | _processing_interaction guard prevents Steam Burst recursion | ADR-0007 | ✅ |
| TR-interaction-012 | SIE in autoload order BEFORE GameManager | ADR-0001, ADR-0007 | ✅ |

### Spell Upgrade System (6 TRs — ADR-0020 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-upgrade-001 | Three tiers per spell, material costs [5, 8, 12] | — | ❌ |
| TR-upgrade-002 | Element-locked materials per spell | — | ❌ |
| TR-upgrade-003 | Projectile reads tier via GameManager.get_upgrade_tier(spell_id) | ADR-0001, ADR-0002 | ✅ |
| TR-upgrade-004 | UpgradeShrine in-world interactable | — | ❌ |
| TR-upgrade-005 | Signal: upgrade_applied(spell_id, new_tier) | — | ❌ |
| TR-upgrade-006 | Tier effects may invoke heal(); depends on B-06 fix | — | ❌ |

### Boss System (9 TRs — ADR-0019 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-boss-001 | BaseBoss extends BaseEnemy | — | ❌ |
| TR-boss-002 | BossConfig resource (.tres) drives per-boss config | — | ❌ |
| TR-boss-003 | CombatBarrier seals room on dialogue end | — | ❌ |
| TR-boss-004 | BossTrigger one-shot Area2D activates BossIdleState | — | ❌ |
| TR-boss-005 | Phase transitions via LimboHSM ANYSTATE on HP threshold | — | ❌ |
| TR-boss-006 | Attack selection: weighted random + no-repeat-last + distance bias | — | ❌ |
| TR-boss-007 | die() flow: boss_defeated → barrier fade → material drop → queue_free | — | ❌ |
| TR-boss-008 | Signals: boss_appeared(id, name, max_hp), boss_health_changed, boss_defeated(id) | ADR-0001, ADR-0002 | ✅ |
| TR-boss-009 | Boss defeat triggers immediate save_game() | ADR-0002 | ✅ |

---

## Presentation Layer

### HUD System (8 TRs — ADR-0021 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-hud-001 | HUD root CanvasLayer at layer 10 | — | ❌ |
| TR-hud-002 | Pure subscriber — signal-driven, never poll | — | ❌ |
| TR-hud-003 | Health pip row rebuilds when max_health changes | — | ❌ |
| TR-hud-004 | Mana bar with low-mana color at MANA_LOW_THRESHOLD=25 | — | ❌ |
| TR-hud-005 | Spell slot row 1–5 with cooldown radial overlay | — | ❌ |
| TR-hud-006 | Boss bar deferred until dialogue_ended; 0.5s fade-in | — | ⚠️ |
| TR-hud-007 | Material toast 2.0s, upgrade toast 2.5s, stack vertically | — | ❌ |
| TR-hud-008 | HUD suppressed while dialogue_active = true | — | ⚠️ |

### Spell VFX System (7 TRs — ADR-0023 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-vfx-001 | SpellVFXSpawner is autoload singleton | ADR-0001 | ✅ |
| TR-vfx-002 | StatusVFXComponent child on each enemy scene | — | ❌ |
| TR-vfx-003 | Per-spell projectile owns its VFX | — | ❌ |
| TR-vfx-004 | Interaction burst scenes in BURST_SCENES dictionary | — | ❌ |
| TR-vfx-005 | Bursts spawned to scene root (survive enemy free) | — | ❌ |
| TR-vfx-006 | Hit flash: white modulate 0.05s hold + 0.10s fade | — | ❌ |
| TR-vfx-007 | Budget: ≤12 CPUParticles2D emitters per room | — | ❌ |

### Audio Feedback System (7 TRs — ADR-0022 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-audiofb-001 | AudioFeedbackSystem autoload routes to AudioSystem.play_sfx | ADR-0001 | ✅ |
| TR-audiofb-002 | SFX routing table: event → (path, priority, pitch, variance) | — | ❌ |
| TR-audiofb-003 | Interaction SFX priorities (steam_burst/cryoblast HIGH) | — | ❌ |
| TR-audiofb-004 | Status SFX priorities (frozen NORMAL, burning/marked LOW) | — | ❌ |
| TR-audiofb-005 | Combat feedback: player_hurt/death GUARANTEED | — | ❌ |
| TR-audiofb-006 | Pitch formula: clamp(base + randf_range(-v, v), 0.5, 2.0) | — | ❌ |
| TR-audiofb-007 | Dynamic enemy subscription via node_added (both groups) [W-07] | — | ❌ |

### Boss Dialogue UI (6 TRs — ADR-0024 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-bossui-001 | WizrlessBossBalloon custom balloon at CanvasLayer layer=5 | — | ❌ |
| TR-bossui-002 | DimOverlay alpha 0.55, entry 0.3s ease-out, exit 0.25s ease-in | — | ❌ |
| TR-bossui-003 | can_advance guard blocks advance during tweens | — | ❌ |
| TR-bossui-004 | HUD boss bar deferred until dialogue_ended (paired with TR-hud-006) | — | ⚠️ |
| TR-bossui-005 | BOSS_BAR_REVEAL_DURATION 0.5s fade-in | — | ❌ |
| TR-bossui-006 | PortraitFrame hidden if not in PORTRAIT_REGISTRY | — | ❌ |

---

## Progression System (new — ADR-0025 MISSING)

| TR-ID | Requirement (short) | ADR | Status |
|-------|---------------------|-----|--------|
| TR-progression-001 | Four ability unlocks via boss defeats/exploration | — | ❌ |
| TR-progression-002 | Slot progression: 1→2→3→4 slots by milestones | — | ❌ |
| TR-progression-003 | HealthUpgrade pickup + SaveManager deduplication flag | — | ❌ |
| TR-progression-004 | GateLock StaticBody2D enforces world gating | — | ❌ |
| TR-progression-005 | ProgressionSystem subscribes to boss_defeated signal | — | ❌ |
| TR-progression-006 | Ability state in GameManager.abilities_unlocked: Dict[StringName, bool] | — | ❌ |

---

## Coverage Summary by System

| System | TRs | ✅ | ⚠️ | ❌ | ADR |
|--------|-----|----|----|-----|-----|
| Input | 5 | 5 | 0 | 0 | ADR-0003 |
| Audio | 7 | 7 | 0 | 0 | ADR-0004 |
| Save | 6 | 6 | 0 | 0 | ADR-0005 |
| Camera | 5 | 5 | 0 | 0 | ADR-0006 |
| Health | 7 | 6 | 1 | 0 | ADR-0008 |
| Movement | 5 | 5 | 0 | 0 | ADR-0009 |
| Spell | 7 | 7 | 0 | 0 | ADR-0010 |
| Enemy Base | 12 | 12 | 0 | 0 | ADR-0011 |
| Zone/Room | 7 | 7 | 0 | 0 | ADR-0012 |
| Spell Slot | 7 | 7 | 0 | 0 | ADR-0013 |
| Enemy AI | 5 | 4 | 1 | 0 | ADR-0014 |
| Hazard | 3 | 3 | 0 | 0 | ADR-0015 |
| Checkpoint | 4 | 4 | 0 | 0 | ADR-0016 |
| Dialogue | 6 | 3 | 0 | 3 | ADR-0017 ❌ MISSING |
| Material | 6 | 1 | 0 | 5 | ADR-0018 ❌ MISSING |
| Spell Interaction | 12 | 12 | 0 | 0 | ADR-0007 |
| Upgrade | 6 | 1 | 0 | 5 | ADR-0020 ❌ MISSING |
| Boss | 9 | 2 | 0 | 7 | ADR-0019 ❌ MISSING |
| HUD | 8 | 0 | 2 | 6 | ADR-0021 ❌ MISSING |
| Spell VFX | 7 | 1 | 0 | 6 | ADR-0023 ❌ MISSING |
| Audio Feedback | 7 | 1 | 0 | 6 | ADR-0022 ❌ MISSING |
| Boss Dialogue UI | 6 | 0 | 1 | 5 | ADR-0024 ❌ MISSING |
| Progression | 6 | 0 | 0 | 6 | ADR-0025 ❌ MISSING |
| **TOTAL** | **153** | **101** | **4** | **48** | |
