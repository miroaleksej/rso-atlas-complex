# MATHEMATICAL CONTRACT — Φ-Compiler CURRENT 0.15.29.0

## 1. Current authority

Единственный current owner общенаучной оркестрации:

```text
ADAPTIVE-RESEARCH-KERNEL/15.4.0
```

`SCIENTIFIC-RESEARCH-CYCLE/15.2.8` является compatibility facade к существующим специализированным surfaces и не имеет права самостоятельно выпускать `ATLAS_NATIVE` claims.

## 2. State

На цикле `k` состояние исследований:

```math
S_k=(D_k,\mathcal A_k,\mathcal L_k,\mathcal H_k,\mathcal E_k,\Pi_k),
```

где:

- `D_k` — наблюдения и provenance;
- `A_k` — current canonical + research-local axes;
- `L_k` — текущий математический язык/representation;
- `H_k` — hypothesis population;
- `E_k` — evidence/residual/experiment ledger;
- `Π_k` — claim/provenance state.

## 3. Axis-space contract

```math
|\mathcal A_k|<\infty
```

для конкретного вычислительного шага, но глобального значения

```math
\sup_k|\mathcal A_k|
```

система не задаёт.

Рождение осей имеет адаптивную кардинальность. Для конечного множества новых
осей (B_k), выбранного структурой задачи на цикле (k), разрешён переход

```math
\mathcal A_{k+1}=\mathcal A_k\cup B_k,\qquad 0\le |B_k|<\infty.
```

Ни `|B_k|=1`, ни другое фиксированное число осей на цикл не является
архитектурным требованием. Нормативная политика:

```text
AXIS_BIRTH_CARDINALITY = ADAPTIVE
MULTI_AXIS_BIRTH = ALLOWED
HIGHER_ORDER_INTERACTION_AXES = ALLOWED
FIXED_AXIS_COUNT_PER_CYCLE = NONE
SEARCH = SPARSE + ADAPTIVE + OPEN_ENDED
```

Следовательно, Atlas MAY номинировать за один исследовательский цикл несколько
взаимозависимых осей и higher-order interaction axes, если одноосевое
последовательное расширение разрушает или скрывает структуру задачи. Система
MUST NOT требовать жадного перехода «ровно одна новая координата за цикл».
Одновременно конкретный вычислительный цикл MUST материализовать только конечное
множество, а каждая новая ось MUST отдельно пройти типизацию, admission,
provenance и Dynamic Axis Lifecycle. Пакетное рождение MUST NOT обходить эти
барьеры и не означает пакетного научного продвижения.

Также разрешены переходы жизненного цикла:

```math
a\to(a_1,a_2)
```

```math
(a_1,a_2)\to a
```

```math
a\to\varnothing
```

при наличии квалифицированного Axis Lifecycle receipt.

Текущая 655 canonical axis — address-space snapshot, не универсальная размерность.

### 3.1 Active / dormant distinction

Наблюдаемая ось может присутствовать в research representation и одновременно отсутствовать в текущей формуле:

```math
\mathcal A_k=\mathcal A_k^{active}\cup\mathcal A_k^{dormant}.
```

`dormant`-ось не передаётся hypothesis synthesizer. Её активация допускается только после residual-driven AxisDiscovery evidence и должна улучшать независимую predictive проверку. Простое предложение пользователя/ИИ «добавить temperature» не является разрешением вставить `T` в формулу.

## 4. Hypothesis language

Для target `y` и observables `x_i` Atlas может строить typed constructions. В текущем executable shell реализована fair-dovetail family мономов:

```math
m_{\mathbf p}(x)=\prod_i x_i^{p_i},\qquad p_i\in\mathbb N_0,
```

по одному суммарному complexity degree на цикл.

Модель:

```math
\hat y=c_0+\sum_j c_jm_j(x).
```

Размерностное замыкание:

```math
D(c_j)=D(y)-D(m_j),
```

```math
D(m_j)=\sum_i p_{ji}D(x_i).
```

Это означает, что bare-addition несовместимых величин запрещено типовой алгеброй, но Atlas может породить коэффициент/масштаб, если такой кандидат фальсифицируем.

Глобального fixed complexity ceiling нет. Каждый шаг исследует одну конечную оболочку; следующий шаг может открыть следующую.

## 5. Residual

```math
r_i=y_i-\hat y_i.
```

Residual не является автоматическим `FAIL`. Он является evidence для одного из переходов:

```text
KEEP REPRESENTATION
BIRTH AXIS
SPLIT/MERGE/RETIRE AXIS
OPEN NEXT HYPOTHESIS SHELL
INVENT REPRESENTATION PRIMITIVE
DESIGN DISCRIMINATING EXPERIMENT
```

Ручные element/case-specific exceptions не являются общим механизмом Research Kernel.

## 6. Candidate lifecycle

Обязательная семантика:

```text
IDEA
CANDIDATE
TESTABLE
SURVIVOR
LAW-CANDIDATE
PROMOTED OWNER
```

`SURVIVOR` означает только выживание на текущем evidence/holdout.

## 7. Competition

`competitor_diversity_target = 5` является поисковой эвристикой, а не логическим условием истины.

Если доступно `m<5` независимых кандидатов:

- система не объявляет их ложными;
- фиксирует coverage/underidentification;
- может продолжить candidate birth или назначить различающий эксперимент.

Scientific Promotion принимает решение по evidence, а не по магическому числу кандидатов.

## 8. Experiment selection

Если есть явные predictive likelihoods, допускается exact EIG владельцем DomainNeutralInformationGainOwner.

Если likelihoods отсутствуют, Atlas не имеет права их придумывать. Adaptive kernel может ранжировать доступные experiment points только по deterministic candidate-disagreement proxy:

```math
V(x)=\operatorname{Var}_h[\hat y_h(x)],
```

что явно маркируется как `NOT_PROBABILISTIC_EIG`.

## 9. Mathematical invention

Если текущий язык не закрывает residual, используется существующий:

```text
PHI-MATHEMATICAL-INVENTION-KERNEL/1.1.0
```

с цепочкой:

```text
Φ scan
→ representation obligations
→ generated primitive
→ morphism
→ controlled limit
```

Known representation name не является обязательным входом.

### 9.1 Formal Mathematical Verification

`FORMAL-MATHEMATICAL-VERIFICATION/1.0.0` SHALL remain a component of the existing Mathematical Invention authority and SHALL NOT become a domain-specific solver. For every frozen proof artifact it SHALL:

1. construct a dependency DAG over declared assumptions, lemmas and conclusion; missing dependencies, duplicate ids and cycles SHALL block verification;
2. preserve assumptions as assumptions rather than silently relabeling them as internally proved facts;
3. require an executed verifier for every lemma in the conclusion dependency closure, otherwise emit an explicit proof obligation;
4. accept a counterexample witness only when it satisfies the declared assumptions and violates the scoped claim;
5. never convert failure to find a witness in a finite non-exhaustive search into proof of an unbounded claim;
6. bind any external formal-kernel execution to the exact frozen handoff and exact source digest;
7. fail closed when the requested formal kernel is unavailable;
8. preserve reusable proof mechanisms in the common knowledge memory without transferring theorem truth across domains;
9. treat a third-party proof-kernel replay as external evidence only, never as local kernel execution;
10. accept external formal evidence only when immutable source identity, pinned toolchain, theorem outcomes, actual/permitted axiom surfaces and digest-bound replay evidence are explicit;
11. keep formal-kernel acceptance distinct from independent statement-alignment evidence.

The canonical common memory owner is `UNIVERSAL-PROOF-MECHANISM-MEMORY/1.0.0`. Its records SHALL have `domain_specific=false` and `theorem_truth_carried=false`.

## 10. Executable representation synthesis

При representation gap Atlas может перейти от symbolic obligations к исполнимому candidate только через typed operator-response evidence.

```math
\{\psi^{(q)}\mapsto y^{(q)}\}_{\rm discovery}
\to
\widehat O
\to
\text{freeze}
\to
\{\psi^{(*)}\mapsto y^{(*)}\}_{\rm sealed}
\to
\text{compile}
\to
\text{execute}.
```

Current compilation/experiment contract:

```text
OPERATOR-PROBE-DESIGN/2.1.0
PHI-THEORY-COMPILER/2.0.0
EXECUTABLE-REPRESENTATION-SYNTHESIS/2.0.0
EXECUTABLE-THEORY-RUNTIME/2.0.0
```

Обязательные инварианты:

```text
known_law_name_required = false
generated_source_code = forbidden
sealed_operator_probe_used_for_term_selection = false
missing_probe_values_filled_by_AI = false
compiled_candidate_is_world_law = false
```

Разрешённые executable classes:

```text
EXACT_FINITE_TRANSITION_ALGEBRA
TYPED_CONTINUOUS_OPERATOR_PROGRAM
STANDARD_EIGENPROBLEM
GENERALIZED_EIGENPROBLEM
SELF_CONSISTENT_EIGENPROBLEM
```

Если response probes отсутствуют, Atlas обязан сначала freeze-ить собственный response-free probe-input protocol. Он не имеет права подставить response values. Если current design shell не достигает необходимой идентифицируемости, открывается следующий design shell; глобального probe-count ceiling нет.


### 10.1 Direct representation-gap entry

Representation gap является самостоятельным допустимым входом исследовательского ядра и не требует фиктивной регрессии по выдуманным observations. Для gap-entry требуется attestation:

```math
G=(k, d_G, o_G),\qquad d_G=H(E_G),
```

где `k` — тип gap, `E_G` — capability/residual evidence, `o_G` — provenance. Без `d_G` вызов rejected. Gap evidence не считается operator measurement. При `blind_no_named_law_catalog=true` owner-law catalog не читается.

```math
G + \varnothing_{response}
\longrightarrow
\mathcal P_{freeze}
\longrightarrow
\texttt{REPRESENTATION\_GAP\_OPERATOR\_PROBE\_PROTOCOL\_FROZEN\_AWAITING\_ATTESTED\_RESPONSES}.
```

`\mathcal P_{freeze}` содержит только grid/state/role/probe-id. Только attested пары `state -> operator response`, связанные с frozen `probe_id`, могут открыть последующую ветвь synthesis/compile/execute.

## 11. Claim provenance

Единственный owner для `ATLAS_NATIVE`:

```text
CLAIM-PROVENANCE-FIREWALL/15.2.8
```

Обязательный receipt:

```text
owner = ADAPTIVE-RESEARCH-KERNEL/15.4.0
schema
input_digest
axis_registry_digest
hypothesis_space_digest
code_digest
result_digest
digest
```

Проверяется self-digest execution receipt. При несоответствии:

```text
REJECTED_ATLAS_NATIVE_PROVENANCE
```

## 12. AI boundary

AI-facing `propose_candidate` не может установить:

```text
ATLAS_NATIVE
ESTABLISHED_LAW
CONFIRMED_CONSTANT
EXPERIMENT_PASS
```

Assistant proposal получает origin `ASSISTANT_HYPOTHESIS` и может стать Atlas result только после независимого исполнения ядром.

## 13. Scientific truth

```math
ATLAS\_NATIVE\not\Rightarrow LAW.
```

Scientific truth/promotion требует отдельного Scientific Promotion / Scientific Verification receipt.

## 14. Domain solvers

Adaptive Research Kernel не подменяет domain truth готовым вручную выбранным solver. Он может синтезировать generic executable representation candidate из attested operator probes, но такой candidate остаётся TESTABLE и не становится domain authority до независимой falsification/promotion. Numerical authority остаётся у domain owners. Kernel может:

- выбрать owner-connected region;
- сформировать research question;
- синтезировать hypothesis representation;
- назначить discriminating experiment;
- передать задачу domain solver;
- принять numerical receipt как evidence.

## 15. Atomic benchmark

Atomic frontier — regression benchmark общей архитектуры. Его numerical receipts не определяют universal Research Kernel и не устанавливают общий `Zmax`.

## 15.1 Atomic reference-world interaction

Current typed world owner:

```text
ATOMIC-REFERENCE-WORLD-INTERACTION/1.0.0
```

принимает только frozen response-free Atlas probe protocol. До исполнения обязательно:

```math
\operatorname{digest}(\mathcal P)=d_{\rm freeze},
\qquad
\forall q:\; y^{(q)}=\varnothing.
```

Owner может вернуть `TYPED_CARRIER_REDESIGN_REQUIRED`; после такого feedback новый protocol обязан быть заново порождён Atlas и снова freeze-нут до response acquisition.

При явном `allow_reference_simulation=true` owner возвращает digest-bound operator responses. Evidence обязан содержать:

```text
reference_simulation = true
world_measurement = false
answer_bearing_regression_used = false
atomic_frontier_module_used = false
oracle_visible_before_probe_freeze = false
```

Reference-world coefficients или solver identity не передаются в hypothesis/synthesis input. Они могут быть раскрыты только в post-freeze audit. Полученный executable candidate имеет статус `TESTABLE/NOT_LAW`; successful reference control не может установить физический `Zmax`, завершить periodic-table genesis или считаться empirical verification.

## 16. Regression isolation and API completeness

Public `LawSpaceAPI` состоит из трёх непересекающихся registries: `READ_TOOLS`, `MUTATION_TOOLS`, `REGRESSION_TOOLS`. Любой public method должен быть классифицирован ровно один раз.

Для blind/default исследования действует

```math
\mathcal T_{blind}\cap\mathcal T_{regression}=\varnothing.
```

Answer-bearing atomic/high-Z/post-freeze owners не удаляются, но доступны только при явном `regression_mode=True`. Отсутствие opt-in обязано завершаться fail-closed до чтения regression receipt.

## 17. Release integrity

Controlled code/data/configuration files имеют hash ledger. Все immutable report/evidence files также входят в manifest ledger `(path,size,sha256)`. Current replay outputs могут изменяться только если путь входит в фиксированный mutable-report whitelist; их смысловые результаты отдельно bindятся qualification digest-ами в manifest.

Следовательно, изменение historical evidence без reseal или добавление нового mutable report path без rebuild является нарушением release contract.

## 18. External knowledge

External references должны иметь `EXTERNAL_REFERENCE`. Они не могут быть перекрашены в `ATLAS_NATIVE`.

Для blind/freeze эксперимента внешние данные допускаются только в явно определённой стадии protocol; current 15.2.8 energy-space + temperature-axis control вообще не использует интернет.


## 15.2 Variable-particle / self-consistent world interaction

Current additional owners:

```text
VARIABLE-PARTICLE-PROBE-DESIGN/1.0.0
ATOMIC-VARIABLE-PARTICLE-REFERENCE-WORLD/1.0.0
SELF-CONSISTENT-REPRESENTATION-SYNTHESIS/1.0.0
```

The occupancy design is an experimental coordinate design, not an object-existence claim. Atlas freezes a set of integer occupancy coordinates before response acquisition and must not interpret the largest probed count as a physical upper index.

For frozen state `psi`, normalized density `rho`, particle coordinate `N` and a typed field response `F`, the generic self-consistent synthesis gate searches an extension

```math
\mathcal O_{\mathrm{sc}}[F]\psi
=
\mathcal O_0\psi
+
\sum_{a,b} g_{ab}F\,\psi_b,
```

and an affine-occupancy elliptic field update

```math
(-\partial_x^2+\lambda I)F
=
(aN+b)\rho.
```

The coefficients `g_ab`, `lambda`, `a`, and `b` are inferred from discovery rows only and must pass a sealed holdout that was frozen before the reference-world responses. The executable lowering is `SELF_CONSISTENT_EIGENPROBLEM`; runtime occupancy may be varied through the typed runtime request without recompiling the operator grammar.

A passing reference-simulation cycle establishes only that Atlas can synthesize and execute a variable-particle fixed-point representation from hidden black-box responses. It does **not** establish physical atom existence, nuclear binding, decay stability, chemistry, a periodic-table continuation, or a physical upper `Z`.

- The active periodic frontier MUST NOT contain a numeric terminal `Z` or iteration/visit ceiling. The physical scan stops only at a typed evidence/representation/falsification gate. Electronic outputs beyond the closed prefix MUST be set-valued under unresolved identifiability; relativistic `Zalpha` is active, channels may be born adaptively, mixtures are allowed, and symbolic candidate spaces must not be mistaken for physical element existence.

## Open-ended nuclear object-existence contract

Authoritative owner: `NUCLEAR-BINDING-DECAY-WORLD-INTERACTION/1.0.0`.

- `fixed_upper_Z = null`; `fixed_upper_N = null`; numeric visit ceiling = null.
- Physical table advance requires independently attested Z identity and a non-estimated nuclide lifetime `>= 1e-14 s`.
- Absence of an attested nuclide is `UNKNOWN`, never a non-existence proof.
- `OPEN_ENDED_GROSS_SEMF_BA_OPTIMIZATION/2.0`, VSS and UDL outputs are reference simulation evidence only.
- Gross SEMF may not establish shell closure, an island of stability, or physical `Zmax`.
- Alpha partial half-life may not be relabelled total half-life.
- Until spontaneous-fission barrier/action and competing beta/EC rates are identified, `total_half_life = UNKNOWN` and `physical_Zmax = UNKNOWN`.
- Reference simulation is not an empirical world owner and cannot promote an element.


## Electronic state-space contract — release 15.4.0

Authoritative domain owner: `ELECTRONIC-STATE-SPACE-SEARCH/1.1.0`.

Required invariants:

```text
configuration_table_used_as_answer = false
element_exception_dictionary_used = false
madelung_aufbau_used_as_answer = false
published_configuration_order_used = false
fixed_upper_Z = null
fixed_upper_n = null
fixed_upper_l = null
fixed_candidate_count_as_truth_gate = false
unstable_representation_ranking_returns_unknown = true
```

`atomic_dirac_evaluator` owns only radial eigenproblem evaluation. `atomic_scf_evaluator` owns only evaluation of caller-supplied occupations and explicit nuclear hypotheses. Configuration birth/competition belongs only to the electronic state-space owner. A numerical grid/iteration limit is an execution-resolution parameter, not a scientific search-space boundary.

A finite nuclear radius must carry provenance. A reference nuclear model may be used as a hypothesis source but may not be relabelled empirical evidence. A candidate minimum is never promoted directly to scientific truth.


## Evidence-born many-body operator-coordinate contract — release 15.4.0

Authoritative orchestration owner: `ADAPTIVE-RESEARCH-KERNEL/15.4.0`. Theory kernel: `PHI-THEORY-COMPILER/2.1.0`.

Required owners:

```text
MANY-BODY-OPERATOR-PROBE-DESIGN/1.0.0
ATOMIC-MANY-BODY-REFERENCE-WORLD/1.0.0
MANY-BODY-OPERATOR-COORDINATE-SYNTHESIS/1.0.0
```

Required invariants:

```text
known_many_body_method_required = false
named_solver_selection = false
fixed_global_interaction_rank_ceiling = null
probe_inputs_frozen_before_world_response = true
sealed_holdout_used_for_coordinate_selection_only_after discovery fit = true
reference_simulation_is_empirical_world = false
coulomb_kernel_exposed_to_synthesis = false
known_ground_state_configuration_used = false
blind_rank_precommitted_before_blind_response = true
blind_rank_may_adapt_after_holdout = false
precommitted_rank_validation_relabels_rank_as_minimum = false
finite_carrier_is_physical_basis_completeness_claim = false
```

For fixed `N,M`, interaction shells are generated from number-conserving normal-ordered fermion monomials. A shell may be expanded only after a sealed operator-action residual. A discovered `operator_interaction_rank` is research-local and may be promoted to canonical status only through the normal axis-lifecycle procedure.

The current `Z=1 -> Z=2 -> blind Z=3,4` experiment is a release qualification on an independent deterministic reference simulation. It MUST NOT be relabelled a physical proof that atomic interactions have universal rank 2, a complete correlation representation, a physical ground-state solver, or a named CI/MCDHF implementation.

## Transactional current-replay contract — release 15.6.1

- Current test inventory is dynamically collected and frozen before replay execution.
- Partitioning into fresh-process batches is runtime isolation only; it may not delete, skip, rewrite, or weaken any collected node.
- Aggregate PASS requires the post-execution collected inventory to equal the frozen inventory exactly, every batch receipt to bind the same plan digest, and every node to PASS.
- `max_nodes_per_surface` and execution timeout are not scientific search ceilings and may not be interpreted as limits on axes, hypotheses, interaction rank, atomic Z/N, or physical truth.

## Persistent Law Atlas contract — release 15.6.1

Authoritative owner: `ATLAS-LAW-SPACE-SEARCH/1.0.1`.

Compatibility only: `SCIENTIFIC-AXIS-SPACE/1.0.0`.

Required invariants:

- the primary scientific object is the persistent typed axis/parameter Atlas, not an expression tree;
- canonical axes are append-only/reusable at the registry level; a dormant axis is not deleted or forgotten;
- benchmark/domain adapters may bind observable labels to typed descriptors but may not own target laws;
- `ATLAS-LAW-SPACE-SEARCH` contains no benchmark-variable dictionary and receives no hidden target expression;
- known-law catalogue is not required;
- fixed global scientific-axis ceiling is `null`;
- reusable state/geometry/thermal/phase/relativistic/coherence/response coordinate archetypes live in canonical domain registries rather than a Feynman-local solver;
- novel coordinate proposals route through `DYNAMIC-AXIS-ADMISSION/6.24.0` and `DYNAMIC-AXIS-PROMOTION/8.0.0`;
- relation hypotheses route through `SCIENTIFIC-PROMOTION-CORE/9.0.0` and are not auto-promoted to laws;
- owner-connected higher joint-axis shells may open after residual evidence; an execution shell is not a universal complexity ceiling;
- dimensional/type consistency precedes response activation;
- additive selection is rank-aware and validates the actual residual;
- benchmark target formulas remain evaluation/world data and may not be imported into `source/` as answer-bearing knowledge;


## Post-clean current-state contract — 15.7.0

The release MUST preserve the 15.6.1 cleaned scientific baseline and MUST NOT restore historical generated candidates, evidence, frontiers, ScienceAtlas calculations, particle results, replay batches or generated quantum routes. Exactly one current research result MAY be persisted: `reports/FIRST_POST_CLEAN_ATLAS_EXPERIMENT_CURRENT.json`. Its digest MUST equal a fresh deterministic replay by `evaluation.first_atlas_native_experiment`.

The experiment MUST start with `drive` as the only active predictor and `medium_state` as a dormant observable coordinate. `medium_state` MUST NOT occur in the initial hypothesis formula space. It MAY be activated only after residual-axis evidence. The sealed holdout MUST NOT participate in axis activation. The final controlled-world claim MUST remain `scientific_truth_established=false` even when the execution provenance is `ATLAS_NATIVE`. AI-Feynman-100 remains absent.


## Blind real-scientific experiment contract — 15.8.0

1. Discovery MUST NOT consume the independent flexible-mode descriptor before freeze.
2. OOD regime MUST be `U=40m/s`.
3. A born coordinate MUST improve OOD RMSE and survive local multiscale perturbations.
4. Post-freeze reconciliation MUST NOT retroactively alter the frozen discovery digest.
5. Coincidence with an existing physical coordinate MUST be reported as rediscovery, not novelty.
6. This receipt MUST NOT mutate the canonical axis registry or establish a world law.



## Historical Atlas-wide frontier candidate contract — sealed 15.9.0

Authoritative search mathematics remains owned by the existing domain/frontier owners. `evaluation.lawspace_qualification.run_frontier_scan_current` is orchestration and ledger materialization only; it MUST NOT introduce a second search algorithm or hidden answer-bearing rule.

Historical 15.9.0 invariants (retained for provenance; superseded for current cardinalities/search termination by 15.10.1):

1. Baseline mutable registries remain `candidates=0`, `evidence=0`, `generated quantum routes=0`.
2. Active research candidates are stored separately in `data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl`.
3. Every materialized candidate returned by child owners MUST be persisted in the ledger exactly once by candidate ID.
4. Ranking/top-N views MUST NOT delete, demote to false, or remove a candidate from the complete ledger.
5. `known overlap`, `partially explained`, `prior-art review required`, `current-corpus unmaterialized`, and `novelty unresolved` are epistemic annotations; none is a deletion rule.
6. Current-corpus absence MUST NOT be promoted to world-science novelty.
7. A scanned cross-domain pair that is not materialized in the attention view remains `ADDRESSABLE_OPEN_REGION_NOT_FALSIFIED_NOT_REJECTED`.
8. The sealed 15.9.0 `256` pair materialization count and total `429` ledger count are historical release-execution facts, not scientific ceilings and not current 15.10.1 cardinalities.
9. An execution budget stop in algebraic elimination MUST be reported as an open execution frontier and MUST NOT be interpreted as source-order exhaustion or a universal complexity ceiling.
10. Domain labels MUST NOT be used as pre-search gates. A candidate may remain cross-domain until evidence supports a narrower interpretation.
11. The provisional `gust_probe_to_wing_transfer_magnitude` coordinate MUST NOT mutate the canonical axis registry without the normal axis-lifecycle promotion procedure.
12. The five DLR real-data mechanism hypotheses MUST remain present while `unique_mechanism_identified=false`, irrespective of posterior ranking.
13. A full frontier owner that does not complete MAY remain explicitly open; a reduced/truncated substitute MUST NOT be relabelled a complete scan.
14. The existing probe-to-wing discriminator owner MUST be executed before declaring the proposed discriminator complete. Synthetic/mechanism qualification MAY certify the method, but a real causal/mechanism update MUST remain blocked unless synchronized upstream and near-wing gust channels, complex load phase, at least two speeds, and independent same-test modal records satisfy the owner contract.
15. Partial public magnitude evidence MUST NOT be converted into `G_probe_to_wing` by a model-derived near-wing channel, cross-campaign modal splice, phase fabrication or posterior update. Missing required measurements produce `CANDIDATE_REAL_DATA_PENDING`, not falsification.
16. `new_scientific_law_established_by_scan=false` for this release.

For the sealed 15.9.0 execution the ledger cardinality is

```math
256+156+11+5+1=429.
```

This equality is a deterministic release qualification target only. It does not constrain future candidate birth.




## Atlas-wide frontier candidate contract — CURRENT 15.10.1

The authoritative active frontier is regenerated from the existing owners and stored in `data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl`. Current invariants are:

1. Baseline mutable candidate/evidence/generated-route registries remain clean; historical `2771` controls are provenance only.
2. Every materialized current candidate is persisted exactly once by content-addressed ID and remains active until a declared falsification/promotion transition.
3. Current materialized cardinality is

```math
256+6+116+11+5+1=395,
```

corresponding respectively to pair, owner-connected higher-order, algebraic-basis, operator, real-data mechanism and provisional-axis records. This is a release execution fact, not a universal bound.
4. Pair scan covers all `183,996` pairs in the current 655-axis snapshot; the 256 materialized pair records are an attention/materialization view. Non-materialized pairs remain addressable and not falsified.
5. Higher-order exploration MUST use owner-connected directed research. No fixed tuple-order witness list, fixed axis-order ceiling or fixed owner-visit scientific ceiling may determine reachability. Current execution materializes 6 connected regions and reaches active axis order 324.
6. Algebraic polynomial search MUST terminate by mathematical saturation/fixpoint of each connected current-source ideal, not by a fixed resultant/evaluation/frontier-state budget. Current source set: 18 relations, 3 components, 116 canonical Gröbner-basis consequences, maximum connected source order 16. `ALGEBRAIC_IDEAL_BASIS_SATURATED` closes only those current polynomial ideals.
7. Operator search terminates only at `FRONTIER_EXHAUSTED` for the current typed operator frontier and carries `fixed_execution_visit_ceiling=null`.
8. Known overlap, partial explanation, current-corpus absence and novelty-unresolved are epistemic annotations, never deletion rules.
9. `UNKNOWN/GAP` is mandatory whenever evidence, representation or discriminating measurement is absent.
10. Qualification/orchestration code may materialize receipts and ledgers but MUST NOT become a second scientific solver.

## Low-frequency gust anomaly contract — 15.10.1

Authoritative owner: existing `ConstraintAtlasOwner`; no parallel solver is introduced.

The public-evidence analysis SHALL compute Figure-16 residuals exactly from the preserved vector-digitized dataset and SHALL mark the derived

\[
|G_{\rm eff}|=10^{-(M_{sim}-M_{exp})/20}
\]

as conditional rather than measured. The 4–8 Hz mean residual MUST reproduce `1.7612432509816798 dB` within numerical precision and the mean conditional amplitude ratio MUST reproduce `0.8165672757732683`.

The multi-speed scalar-gain test SHALL normalize each open-loop spectrum to its own 9 Hz sample before comparing spectral shape. Any lack of a published digitization uncertainty model SHALL prevent formal falsification from this test alone.

The flap→WRBM path SHALL remain a negative control only; it SHALL NOT be treated as proof that H005 is false.

The next discriminator SHALL preserve the three independent physical states `NO_WING`, `RIGID_WING`, `FLEXIBLE_WING` and require synchronized complex upstream/encounter gust signals, WRBM and modal measurements. Missing real channels SHALL produce `DATA_PENDING`, never synthetic substitution.

Generic candidate lifecycle, novelty and falsification rules SHALL continue to delegate to `COMMON-SCIENTIFIC-RULES/1.0.0`.


## Integration/replay/seal contract — 15.10.1

1. Historical control snapshots SHALL NOT be counted as active candidate records.
2. Joint qualification SHALL invoke current authoritative owners directly and SHALL NOT depend on deleted historical report receipts.
3. Canonical replay digests SHALL exclude volatile timing/stdout text while preserving it as diagnostic evidence.
4. Seal acceptance requires exact closed-world file-set equality.
5. UNKNOWN / novelty-unresolved candidates SHALL remain active until evidence resolves them; archival cleanup SHALL NOT imply falsification.


## Resident cognitive / AI contract — inherited 15.10.2 foundation

1. The AI capability ledger MUST be derived from current executable owners/APIs/registries/qualifications and MUST NOT require a deleted historical capability snapshot.
2. Cognitive and resident mutable state MUST resolve outside the sealed release root by default.
3. Resident learning MAY modify memory, concepts, goals, plans, skills, composed operators and world-action models; it MUST NOT directly assign scientific truth or mutate canonical scientific axes without the authoritative scientific owner/gate.
4. World-action models MUST be learned from admitted post-freeze experiences. Prefreeze truth leakage, caller-supplied benchmark likelihood tables and unsupported OOD extrapolation are forbidden.
5. Concept promotion, operator qualification and reflexive/developmental transitions MUST remain proof/evidence carrying and fail closed when their gates are absent.
6. Autonomous research MUST report an explicit GAP/next required external input when independent evidence is unavailable. Missing evidence MUST NOT be synthesized.
7. `consciousness_claimed=false` and `agi_claimed=false` are release invariants. A resident heartbeat or self-model is not evidence of either.
8. The external wake state is a mutable runtime artifact, not part of the sealed scientific distribution and not a prerequisite for reproducing scientific qualification.
9. Current unresolved architecture obligation `COLLECTIVE_COORDINATION` MUST remain visible until an owner-qualified implementation closes it.

## 15.10.2 AI acceptance orchestration contract

1. Every cognitive owner keeps exactly one authoritative qualification surface.
2. Full owner acceptance is executed independently; `joint_qualification` MUST NOT recompute the same heavy owner workload as an integration side effect.
3. Joint MUST execute a live Cognitive Core → Resident path plus an actual QPDTR-neutrino binding and MUST verify the remaining accepted qualification surfaces are callable.
4. Mutable resident state MUST resolve outside the sealed release tree.
5. Resident learning MUST NOT mutate canonical scientific axes, release-controlled source evidence, or promote a scientific candidate by itself.
6. A fail-closed evidence request (`*_INDEPENDENT_EVIDENCE_REQUIRED`, `BLOCKED_NO_ADMISSIBLE_PROSPECTIVE_MEASUREMENT`, or equivalent) is a valid epistemic outcome and MUST NOT be converted into a fabricated PASS-world result.


## Adaptive multidimensional subspace contract — CURRENT 15.11.0

The existing `CandidateGenerationPipeline` is the single authoritative frontier owner for adaptive local scientific-subspace navigation. No parallel explorer/solver is introduced.

For the canonical axis set `A`, admissible local hypothesis regions have arbitrary finite order `k>=2`; `fixed_subspace_order_ceiling = null`. All registered axes are addressable, but `all_axes_used_simultaneously_by_default = false`.

Higher-order nomination MUST NOT require prior success of every lower-order projection. The current structural nomination sources are exact pair frontier, owner co-binding, typed bridge motifs, bridge-connected owner merges and semantic/role higher-order motifs. Unmaterialized regions remain open/unrejected.

Every materialized adaptive candidate MUST contain: exact axis membership/order; nomination provenance; owner/domain/role structure; problem/research-question contract; applicability/GAP contract; competing mechanism families; a discriminating-experiment blueprint; and explicit claim boundaries. Candidate ranking/importance is routing metadata and MUST NOT be treated as evidence.

Before scientific promotion, the ordinary evidence gates apply. Where relevant the candidate experiment MUST include whole-pipeline permutation/null calibration, convention/unit controls, lower-order controls, non-overlapping regime/OOD holdout and independent world attestation.

`NOT_FOUND_IN_LITERATURE` is neutral and MUST NOT map to falsification or deletion. `KNOWN_OVERLAP` also MUST NOT imply deletion; overlap is an epistemic/prior-art label.

Current execution materialized 1,005 adaptive candidates from 378 structural seeds, orders 3...37, within a 1,394-record active ledger. These counts and observed orders are execution state, not scientific limits.


## Post-freeze prior-art contract — CURRENT 15.11.0

Let `L_f` be the frozen active candidate ledger with digest `d_f`. Any literature/prior-art receipt `P` is admissible only if `P.bound_active_candidate_ledger_sha256 = d_f` and every reviewed candidate ID already exists in `L_f`. Literature is forbidden as a pre-freeze nomination signal for this receipt. Allowed classifications include `KNOWN_OVERLAP`, `PARTIAL_OVERLAP`, and `NOVELTY_UNRESOLVED_*`.

The following implications are forbidden:

`NOT_FOUND_IN_SEARCH(c) => FALSE(c)`

`NOT_FOUND_IN_SEARCH(c) => NOVEL_LAW(c)`

`KNOWN_OVERLAP(c) => DELETE(c)`

Prior-art review is metadata for research routing. Scientific promotion still requires discriminating evidence and authoritative owner gates. The current receipt is bound to ledger SHA-256 `5bc30ce9a7291f49cebf78021b538c1e558e1ce97f629f6d63310f6eaa20541f`.


## Core Convergence contract — CURRENT 15.12.0

- Canonical dimensional basis: `L,M,T,I,Theta,N,J`.
- Law-space dimension arithmetic: exact rational rank/RREF/nullspace via the existing `phi_compiler_owner` authority.
- A five-component descriptor is compatibility input only; it is normalized before internal search and is reported as legacy padding.
- Adaptive higher-order nomination remains independent of successful lower-order projections.
- Exact fit or dimensional admissibility never auto-promotes a law.
- Convention audit, source-law derivability, OOD/regime evidence, cross-system transfer and whole-pipeline permutation null remain promotion gates when applicable.
- Whole-pipeline permutation null is required before scientific promotion, not before every raw coordinate nomination.
- No parallel symbolic-regression core is introduced.


## Qualification Runtime Convergence contract — CURRENT 15.13.0

The authoritative promotion implementation SHALL remain `SCIENTIFIC-PROMOTION-CORE/9.0.0`; no second active law-promotion owner is permitted.

Every candidate persisted by the current Atlas frontier materialization SHALL carry exactly one valid `phi-frontier-promotion-path/v1` receipt with the ordered gates:

```text
U0_RECORD_INTEGRITY
U1_TYPED_HYPOTHESIS_BINDING
U2_EXACT_DIMENSIONAL_QUALIFICATION
U3_CONVENTION_ARTIFACT_AUDIT
U4_KNOWN_DERIVABILITY_AUDIT
U5_COLLAPSE_OR_INVARIANCE
U6_DISTINCT_REGIME_OOD
U7_CROSS_SYSTEM_REPLICATION
U8_WHOLE_PIPELINE_PERMUTATION_NULL
U9_DISCRIMINATING_EXPERIMENT
U10_NUMERIC_PROMOTION_CORE
```

A missing evidence packet SHALL yield a pending gate and SHALL NOT set the candidate false. A source-derived consequence SHALL remain a retained research object but SHALL NOT be promoted as an independent new law. A provisional research axis SHALL delegate to the existing Dynamic Axis Promotion route.

`U8_WHOLE_PIPELINE_PERMUTATION_NULL` SHALL require a null distribution generated by the declared complete adaptive proposer/selector pipeline, with an explicit trusted evidence owner, method, evidence digest and pipeline digest. The current default SHALL require at least 200 null runs and empirical one-sided p-value `<= 0.01`. A post-selected single-model null SHALL NOT satisfy this contract.

A numeric scientific-promotion call SHALL NEVER issue `LAW_CANDIDATE`
from goodness-of-fit, optimization, correlation, statistical replication or
out-of-distribution performance. The central `ScientificPromotionCore.evaluate`
keeps `PROMOTION_ALLOWED=false` for numerical evidence, even when all numeric
and independently replicated data checks succeed. Only a separately verified
exact symbolic identity certificate with explicit premises and domain can
support a mathematical-law claim; the numerical promotion path has no such
certificate gate and therefore stays closed.

The API method `qualify_frontier_promotion_path(record, controls=None)` SHALL delegate to the same Scientific Promotion Core authority. Future materialized subspaces SHALL use this same runtime rather than defining domain-specific promotion shortcuts.

A promotion-path receipt is a process/evidence-routing certificate, not empirical evidence and not a scientific truth assignment.

## Fair Open-Ended Dovetail contract — CURRENT 15.14.0

1. `CandidateGenerationPipeline/6.25.0` remains the single authoritative adaptive frontier owner; no second explorer SHALL be active.
2. The 15.13 active candidate ledger and all 1,005 adaptive frontier records SHALL be preserved as the initial materialized state. Dovetail continuation SHALL NOT rewrite those records merely to attach scheduling metadata.
3. Axis birth order SHALL be append-only. Existing birth ranks SHALL NOT be renumbered when new axes appear.
4. Pair coverage SHALL use diagonal enumeration by maximum append-only birth rank. There SHALL be no fixed pair-seed ceiling.
5. Node coverage SHALL use finite round snapshots. Nodes born during a round SHALL enter a later round rather than extending the current round indefinitely. There SHALL be no fixed node-visit ceiling.
6. Every materialized node SHALL carry persistent address progress and a local scientific-search shell. Repeated node visits SHALL advance local search depth; `fixed_maximum_shell = null`.
7. Shell 0 SHALL preserve the 15.13 local search envelope. Positive shells MAY increase support/exponent/feature/sparse-term budgets, but these budgets SHALL be interpreted only as finite execution budgets for that shell.
8. Structural importance/ranking SHALL NOT gate the fair coverage lane. A low-ranked missing-axis edge remains addressable.
9. The sealed release SHALL contain a digest-valid dovetail snapshot. Mutable traversal advancement SHALL resolve outside the sealed tree and SHALL NOT modify the sealed snapshot.
10. Environment rebasing MAY append newly born axes and requalify nodes, but SHALL preserve old nodes/progress. `old_nodes_deleted=true` is forbidden.
11. A finite execution tranche SHALL NOT be interpreted as exhaustion of the scientific space. An unvisited address SHALL remain `UNKNOWN`, never `FALSE`.
12. The fair-traversal guarantee is conditional on unbounded repeated advancement. For each finite subset whose members have finite append-only birth ranks, the scheduler SHALL provide a finite address path.
13. Scientific promotion remains exclusively under the 15.13 unified `U0...U10` runtime; traversal/materialization alone SHALL NOT establish a law.



## Knowledge-Binding / Hypothesis-Materialization contract — CURRENT 15.15.0

1. `LawCatalog` remains the single canonical passport/owner catalog; owner-axis bindings are a qualified overlay loaded from the existing Knowledge Evolution state.
2. A production owner-axis binding MUST reference an existing owner, an existing same-domain canonical axis, the exact owner digest, and at least one internal semantic witness from scientific coordinate, formula, assumption or observable.
3. A binding MUST NOT be interpreted as a new law, world measurement, novelty result or cross-domain bridge.
4. Missing or unqualified bindings MUST remain `PENDING`; name similarity alone cannot create a binding.
5. The sealed 15.15 dovetail snapshot MUST preserve the 1,005 legacy adaptive baseline IDs and the 2,175 continuation nodes; environment requalification may add nodes but MUST NOT delete legacy ones.
6. The active 15.15 ledger MUST preserve every candidate ID present in sealed 15.14. Enriched payloads from qualified re-evaluation are permitted and provenance-visible.
7. `ScientificPromotionCore/9.1.0` remains the one promotion authority. A typed relational materialization freezes axes, owners, null/alternative families and measurement contract; it MUST NOT invent a scalar equation, coefficient, measurement or novelty claim.
8. A valid relational materialization may satisfy U2/U3 only by explicit non-applicability to a non-scalar relation; it MUST NOT skip U4 derivability or empirical U5–U10.
9. Every persisted materialization MUST be content-addressed and bound to both `candidate_id` and `candidate_core_digest`.
10. Missing evidence at U4–U10 keeps the candidate active and pending; it MUST NOT mark the candidate false.
11. Candidate-count growth is not an acceptance criterion; executable depth through unified gates is.


## P2 Closure / Scientific Audit Depth contract — CURRENT 15.16.0

1. Conservation-invariant discovery SHALL return an equivalence class under admissible monotone reparameterization and trajectory-constant scaling; it SHALL NOT choose a canonical physical representative from constancy alone.
2. Canonicalization SHALL require an explicit independent composition/extensivity law. In its absence the gate SHALL fail closed.
3. The integrated version identity SHALL be the vector `(SYSTEM_RELEASE, COMPONENT_SCHEMA_VERSION, STATE_SCHEMA_VERSION, AI_ACCEPTANCE_VERSION)`; these coordinates SHALL NOT be collapsed into one scalar release identifier.
4. Resident snapshot restore SHALL verify both raw-byte SHA-256 and internal state digest before migration. Supported schema migration SHALL be pure with respect to scientific evidence and SHALL report `scientific_truth_changed=false`.
5. Resident restore SHALL commit atomically only to an external validated state path; overwrite requires explicit authorization.
6. `audit-read-only` SHALL snapshot the complete sealed tree before and after current-state, joint and seal qualification with bytecode disabled and runtime state externalized. Any file/directory/symlink mutation SHALL fail the audit.
7. `ScientificPromotionCore/9.2.0` remains the one promotion authority. A materialized relational hypothesis may pass U4 only through a digest-bound formal alternative-derivability audit against accepted source owners.
8. U4 `PASS_NOT_DERIVED_FROM_ACCEPTED_LAWS` means only that source-owner acceptance does not logically force the selected joint interaction. It SHALL NOT be interpreted as empirical support, literature novelty or a new law.
9. U5 requires admissible measured collapse/invariance evidence. Missing world evidence SHALL keep U5–U10 pending.
10. The frozen 254-hypothesis population SHALL remain fixed for this depth audit; no post-hoc replacement by easier candidates is allowed.
11. Automatic scientific promotion from P2 closure, version migration, read-only audit, or U4 formal audit is forbidden.


# 15.17.0 — SCIENTIFIC EXPLOITATION / AI RESEARCH LOOP INTEGRATION

## Цель релиза

15.17.0 переводит 254 материализованные гипотезы, прошедшие U4, из состояния «известен следующий gate» в состояние полного исполняемого evidence-acquisition portfolio U5–U10. Релиз не подменяет отсутствующие world measurements синтетикой и не объявляет новые законы.

## Исполняемая цепь

Для каждого кандидата строится digest-bound dossier

```math
D_c=(U5,U6,U7,U8,U9,U10),
```

где U5 требует измеренного collapse/invariance evidence; U6 — отдельного OOD regime; U7 — независимой replication system/source; U8 — whole-pipeline permutation null; U9 — prospective discriminating experiment; U10 остаётся исключительным authority ScientificPromotionCore.

Текущий census: 254/254 dossier построены, из них 186 single-domain и 68 cross-domain. World evidence внутри sealed release отсутствует, поэтому U5=U6=...=U10=0 и это является корректным PENDING_EVIDENCE, а не отрицанием кандидата.

## Типизированный исследовательский контур Math-Only

Prospective closed research loop, operator genesis, последовательная калибровка и
долговременное хранение рассматриваются как отдельные математические и
доказательные обязанности. Исполнение научных контрактов закреплено за
`source/organs`, `LawSpaceAPI`, `ScientificResearchCycleOwner` и
`PersistentResearchPortfolioOwner`. Ни один неустановленный исполнитель не
считается доступным методом. Новый оператор оформляется типизированным
кандидатом с независимой квитанцией проверки, а не доверенным исполняемым кодом.
Научное продвижение принадлежит `ScientificPromotionCore`; независимые
наблюдения и типизированные междисциплинарные мосты обязательны.

## Claim boundary

Fixture/synthetic measurement никогда не является world evidence и не может продвинуть U5–U10. Наличие полностью подготовленного dossier не означает наличие подтверждения. Отсутствие world-data не означает FALSE. Open-ended dovetail остаётся активным и не удаляет старый frontier.


## Genesis / lifetime-alpha contract — 15.18.0

1. There SHALL be no fixed terminal genesis shell and no fixed alpha-balance ceiling. Every executed shell SHALL remain finite and deterministically replayable.
2. Evidence alpha SHALL be credited at most once per persistent evidence fingerprint across calls, sample aliases and state restoration. A scoped scientific grant without a stable evidence fingerprint SHALL fail closed; `sample_id` alone SHALL NOT mint scientific alpha.
3. Every credit SHALL carry domain and measured-axis support. A search SHALL spend only compatible credits covering its target and all input axes.
4. Spending SHALL reduce the underlying evidence credits globally; cross-context double spending of one observation is forbidden.
5. Search novelty SHALL be decided before debit. Duplicate searches SHALL be journalled and SHALL consume zero alpha.
6. A strict shell extension on the same split SHALL pay only the previously unpaid family increment; a genuinely new split SHALL pay full search price.
7. Search debit SHALL occur before candidate enumeration and regardless of scientific outcome once affordability and novelty admit execution.
8. A certificate without a bound alpha-spend receipt SHALL NOT be promotable by `GenesisState`.
9. Atomic-term materialisation SHALL be bounded before complete grammar materialisation and SHALL preserve the canonical prefix.
10. Split-local family exclusion SHALL retain an explicit reason and SHALL NOT be silently interpreted as global scientific falsification.
11. The authoritative version vector for this release is `(15.18.0, 6.0.0, 5, 15.10.3)`; these coordinates remain distinct.


## Autonomous epoch Genesis contract — 15.19.0

1. The authoritative acquisition identity remains the sealed 15.18 `ResearchLoopOwner._acquire` boundary; epoch orchestration may not mint a second evidence identity.
2. A scoped ledger may exist transiently as `SCOPED_UNBOUND`, but any grant before binding a fingerprint source fails closed.
3. Scientific acceptance must never silently fall back to an unscoped ledger.
4. A shell decision precedes confirmation acquisition; assessment rows used in the decision are never admitted to that search's FIT/SEAL data.
5. Every confirmation epoch is used by exactly one search and has a unique split digest and disjoint sample set.
6. `PipelineNullCalibrationOwner` uses exact finite-permutation p-values; unresolved finite resolution yields `INSUFFICIENT_NULL_RESOLUTION`.
7. The temporary sequential controller uses exact rational levels and a summable per-target schedule; compute ceilings are not part of the statistical proof.
8. `DEFERRED_RESOURCE` is a scheduler state, not an epistemic rejection and not a scientific search ceiling.
9. Statistical null level, search charge and promotion charge are distinct quantities.
10. Revoked synthesized owners remain historical bus objects but are excluded from incumbent evaluation.
11. The sequential permutation owner is not anytime-valid and does not claim global online FDR control.
12. The authoritative version vector is `(15.19.0, 6.0.0, 5, 15.10.4)`; these coordinates remain distinct.

## Identity/evidence repair contract — 15.19.1

1. System release is `15.19.1`; `AI_ACCEPTANCE_VERSION` remains `15.10.4`.
2. `scienceatlas-ai` distribution/component identity is `0.9.0` consistently across directory, `pyproject.toml`, wheel METADATA, runtime package identity and integration manifest.
3. 0.7.0 serialized AI states remain admissible for migration; new state emission uses 0.9.0 identity.
4. A 15.19.1 acceptance receipt MUST NOT interpret the autonomous `DEFERRED_RESOURCE` fixture as exact blind-law recovery.
5. Machine-readable release evidence MUST include the U0–U10 census and 254-dossier census.
6. Prior exact blind recovery under the superseded N=8 permutation null is not current claim evidence; the reason MUST be recorded explicitly.
7. Replay node inventory remains unchanged from 15.19.0; changed package/evidence bytes MUST produce new replay plan/surface/aggregate identities.


## 15.20.0 permutation e-process contract

1. A permutation orbit MUST be evaluated against one frozen `GenesisJournal` snapshot.
2. Orbit scoring MUST set `journal_write=False`; mutation of either live or frozen journal invalidates the epoch.
3. The permutation group and score rule MUST be fixed before the fresh epoch.
4. Confirmation sample IDs MUST be fresh for the target; reuse fails closed.
5. Exact complete-group normalization MUST satisfy orbit-average e = 1.
6. `E>=1/alpha` is a per-target evidence crossing only. It MUST NOT be interpreted as Atlas-wide FWER/FDR control.
7. No e-process crossing may directly promote a scientific law before a qualified global online controller exists.
8. S6 fixtures selected after orbit inspection are resolution demonstrations only and MUST be labelled as such.
9. Empirical Type-I calibration is executable regression evidence, not a substitute for the conditional e-validity proof.

## 15.21.0 coverage/void contract

1. `CandidateGenerationPipeline` SHALL remain the single authoritative generic frontier generator; no parallel coverage scanner may own scientific candidate truth.
2. Every currently registered canonical axis SHALL be materialized in at least one adaptive candidate after the finite-release coverage pass, but this SHALL NOT be interpreted as pair/triple/higher-order exhaustion.
3. `fixed_axis_order_ceiling`, `fixed_global_step_ceiling`, `fixed_pair_seed_ceiling` and `fixed_node_visit_ceiling` SHALL remain `null`.
4. Every adaptive multidimensional candidate SHALL persist an explicit competing-hypothesis set and a discriminating-experiment contract.
5. Structural coverage witnesses SHALL NOT be counted as earned historical visitation when computing the replay-stable least-visited routing statistic.
6. Research-local axis proposals SHALL be persisted centrally, with provenance and lifecycle status, but SHALL NOT enter the canonical registry unless `DYNAMIC-AXIS-PROMOTION/8.0.0` gates pass.
7. Missing world evidence, unvisited subspaces, and absence of exact prior-art matches SHALL remain `UNKNOWN/PENDING`, never automatic falsification.
8. Every U4-surviving current materialization SHALL have a U5–U10 evidence-acquisition dossier; no dossier is itself world evidence or promotion.
9. Current 15.21 census SHALL be bound to the active ledger: 4106 records, 3706 adaptive spaces, 25942 explicit competing hypotheses, 447 U4 survivors, zero U5+ passes and zero automatic law promotions.



## 15.21.0 exact data-binding contract

10. `SCIENTIFIC-DATA-INGESTION` SHALL expose field-level observables through exact canonical `quantity_id` values and digest-bound selectors; artifact-level provenance alone SHALL NOT count as candidate measurement binding.
11. `CANDIDATE-WORLD-BINDING` SHALL require exact candidate/hypothesis/ExperimentDataIR digests, exact candidate-axis coverage by dataset-compatible owners, exact provenance source-family overlap, exact `quantity_id` overlap and a frozen measurement protocol. Fuzzy label matching SHALL remain forbidden.
12. Dataset compatibility SHALL NOT create `world_measurement_established`, U5 PASS, novelty, or a new-law claim.
13. A dataset-compatible candidate SHALL remain non-executable until a nonempty response-observable projection is frozen against the ExperimentDataIR. Post-hoc response selection SHALL NOT be admissible as confirmatory evidence.
14. The release SHALL preserve the two diagnostic controls: Daya Bay MUST block `SUBSPACE-00BE16B5890A3309672D` by source-family mismatch; `SUBSPACE-0F7BCAA86B7AFED82840` MUST qualify dataset binding but remain response-projection-pending.
15. `world_attestations=0` SHALL remain valid and required while no WORLD-tier attestation passes. A release MUST NOT insert a blocked or qualification-only measurement merely to make this count nonzero.
16. The stored count `25942 = 7 × 3706` SHALL be interpreted only as fixed mechanism-family enumeration. It SHALL NOT be reported as 25,942 independent discoveries or independent scientific evidence items.


## 15.22.0 response-projection / measurement-execution contract

1. `ExperimentDataIR` MAY declare derived responses only by exact canonical `quantity_id`, exact source owner, exact execution owner and exact operation.
2. A response descriptor MUST NOT contain the observed/derived response value.
3. Candidate→dataset binding MUST pass candidate/hypothesis/IR digest checks, source-family overlap, exact quantity overlap and complete candidate-axis instantiation before a response projection may be frozen.
4. The selected response projection MUST be frozen before execution and MUST bind candidate digest, hypothesis digest, binding receipt digest, IR digest, descriptor digest, input observable IDs/value digests, protocol and controls.
5. Measurement execution MUST refuse a stale IR, stale contract, unsupported executor/operation, invalid projection digest or response already present at precommit.
6. Domain likelihood/formula code remains in its existing domain owner. `CANDIDATE-WORLD-BINDING` orchestrates binding/freeze/receipt persistence only.
7. `measurement_executed=true` and a finite response value MUST NOT imply candidate-specific prediction, scientific discrimination, WORLD attestation, U5 or law promotion.
8. U5 remains fail-closed until a typed candidate mechanism is lowered to a predeclared forward prediction on the frozen response space and the existing Scientific Promotion gates receive qualified evidence.
9. Retrospective execution on a published public dataset is data consumption/reanalysis, not independent prospective world attestation.
10. Release 15.22.0 MUST preserve the active candidate ledger: no candidate/axis generation is permitted as a side effect of this repair.

Current qualified instance:

```text
candidate = SUBSPACE-0F7BCAA86B7AFED82840
projection = DAYABAY-CNP-PROFILE-CHI2
chi2 = 595.1908738041352
ndf = 518
reduced chi2 = 1.149017130896014
candidate_specific_prediction_used = false
scientific_discrimination_executed = false
world_attestation = false
U5 = false
```


## 15.23.0 manual prediction-lowering contract

1. A manual lowering is candidate-specific and MUST declare `scope=ONE_CANDIDATE_ONE_MANUAL_LOWERING_NOT_GENERALIZED`.
2. Candidate, typed-hypothesis, dataset-binding, response-projection and lowering-contract digests MUST match before prediction freeze.
3. Discovery and held-out partitions MUST be disjoint and frozen before reveal.
4. Held-out target counts MUST NOT be used while producing `\widehat y`; held-out parameter/source refit is forbidden.
5. The prediction quantity, forward owner, axis→forward-role mapping, nuisance freeze, uncertainty statistic and collapse threshold MUST be declared in the precommit.
6. `8AD` and `7AD` expected-count vectors MUST be digest-frozen before their target counts are read.
7. The preregistered U5-style diagnostic is `r=chi2/ndf` with per-partition band `|r-1|<=1.96*sqrt(2/ndf)` plus the predeclared cross-partition consistency rule.
8. Current observed result is `r_8AD=2.687745401485687`, `r_7AD=2.6944734551552125`; therefore `collapse_pass=false`.
9. A failed manual lowering does not by itself set `candidate_is_false=true`; it establishes only that this frozen lowering failed its declared OOD collapse diagnostic.
10. Post-reveal retuning or replacement of the lowering cannot be counted as continuation of the same confirmatory receipt.
11. A second or later distinct lowering for the same candidate MUST carry a pre-reveal multiplicity/alpha ledger with a family id, monotonically increasing attempt index, explicit positive debit for every prior distinct attempt, positive debit for the new attempt, a declared allocation rule and cumulative debit not exceeding the declared family-alpha budget. Retry-until-lucky without such spending SHALL fail closed. Replaying the identical lowering digest is not a new attempt.
12. A data-independent structural lowerability audit SHALL cover all 447 U4 candidates. `SINGLE_FORWARD_OWNER_COMPLETE` requires one existing source-law passport to cover every candidate axis through `scientific_coordinate` and to declare a parsed relation plus observable. `COMPOSABLE_MULTI_OWNER_COMPLETE` is weaker and SHALL NOT be interpreted as a frozen numeric lowering. Current census is 14 strict single-owner, 286 composable multi-owner, 9 axis-complete/no-forward, 134 partial-mapping/forward-present, 4 no-forward/no-complete-mapping.
13. The structural audit and lowerability metadata are diagnostic proposals for future U1–U2 admission; global enforcement remains false in 15.23.0.
14. `candidate_prediction_lowerings=1`, `candidate_prediction_discriminations=1`, `manual_prediction_collapse_pass_count=0`, `WORLD=0`, `U5=0` are required current-state invariants.
15. Joint qualification MUST execute the integrated Resident AI path in one isolated fresh process. Resident MUST execute its Cognitive Core dependency exactly once and expose that dependency status/digest in the Resident receipt; joint MUST bind both Cognitive and Resident receipts from that same live path. Duplicate Cognitive execution for bookkeeping is forbidden. Process-global AI resources MUST NOT be shared with QPDTR/multidomain owners inside the parent interpreter.

## 15.23.0 — observability / prediction-space contract

13. Atlas SHALL distinguish an open `Discovery Frontier` from an `Empirical Frontier`. Lack of a current measurement route SHALL NOT delete or falsify a discovery-valid candidate, but SHALL prevent it from consuming the same U3–U5 empirical budget as a structurally addressable candidate.

14. Prediction-space diversity SHALL be indexed by the experiment/data contract: `N_P(D)`, never an unqualified `N_P`. Two candidates with the same physically fixed lowering signature and experimentally indistinguishable predictions under preregistered uncertainty belong to the same measurement-equivalence class for `D`.

15. `N_P(D)` SHALL NOT be optimized by introducing arbitrary lowering degrees of freedom. A new prediction class requires a physically justified precommitted prediction operator and a preregistered distinguishability threshold relative to the measurement uncertainty/resolution of `D`.

16. Missing observables that block an otherwise meaningful forward route SHALL be persisted as explicit measurement requests. Current DLR requests are stored in `data/measurement_requests/ATLAS_MEASUREMENT_REQUESTS_CURRENT.json`; their existence is not WORLD evidence and does not establish U5.

## Query-driven research contract — 15.24.0

1. Query mode MUST accept an explicit observation schema and MAY accept a natural-language question only as context; ambiguous bare symbols MUST NOT be silently resolved.
2. The default returned shortlist is 25 and MUST be configurable only within 10..100 unless an explicit larger request is made through a future contract revision.
3. The shortlist size MUST NOT be used as the multiplicity count. The receipt MUST preserve the complete number of subsets/groups/candidates examined.
4. Buckingham birth MUST operate on quantity-bearing owner symbols with canonical 7D dimensions, never directly on categorical scientific-coordinate axis IDs.
5. For exact nullity one, the primitive dimensionless group is a frozen candidate formula. Dimensional analysis alone does NOT establish that its constant is universal.
6. With a target, the coordinate \(\Pi\) MUST be frozen before any search over \(f(\Pi)\).
7. Whole-surface null calibration MUST replay every candidate considered by the query pipeline, including candidates not displayed to the user.
8. `SO WHAT` scoring is permitted only for a frozen mathematical candidate and cannot promote a law without OOD/world evidence.


## Multi-Π function-form query contract — 15.25.0

1. The authoritative dimensional object for every multi-Π query MUST be the exact rational seven-dimensional kernel `ker D` computed before target-dependent fitting.
2. The multi-Π function-form lane MUST execute only when `p = dim ker D > 1`; `p<=1` MUST remain on its existing scalar/one-coordinate path or fail closed for this lane.
3. The deterministic displayed π basis MAY be used for reproducibility, but MUST NOT be claimed as the unique physical parameterization of the kernel subspace.
4. Every π coordinate MUST be frozen before any target-dependent representation search, model selection, cross-validation, or null calibration.
5. The current polynomial function family MUST be described as a finite query grammar and MUST NOT be represented as Atlas's primary scientific search space or as an exhaustive space of mathematical functions.
6. A normal query tranche MUST request between 10 and 100 structural hypotheses. This bound is an execution/query budget only and MUST NOT be interpreted as a global ceiling on scientific axis order, interactions, future grammars, or Discovery Frontier exploration.
7. Standardization, coefficient estimation, rank checks, and predictions MUST be recomputed inside each training fold. Validation rows MUST NOT contribute to training-fold scaling or coefficients.
8. With at least three explicit validation groups, validation MUST use leave-one-group-out and the permutation null MUST preserve the group structure. The current `WITHIN_VALIDATION_GROUP` scheme is valid only under an explicitly recorded within-group exchangeability assumption.
9. Without explicit groups, deterministic K-fold validation and global row permutation MAY be used when row exchangeability is scientifically defensible.
10. The multiplicity surface MUST be the complete set of structurally fitted hypotheses, not the displayed shortlist. `return_limit` MUST NOT reduce the null replay surface.
11. For every target permutation, Atlas MUST refit every structurally fitted function hypothesis. Reusing observed-target coefficients, winner identity, standardization, or fitted predictions under the null is forbidden.
12. The familywise statistic MUST compare the observed best cross-validated score with the best score obtainable anywhere on the same replayed structural surface.
13. The finite-null resolution `1/(B+1)` MUST be reported. If it exceeds the requested significance level, the null result MUST be `INSUFFICIENT_NULL_RESOLUTION`, not PASS.
14. The selected cross-validation score MUST NOT be claimed as an unbiased post-selection estimate of future generalization. Independent holdout, regime transfer, or world replication remains required.
15. A dimensional target MUST carry `DIMENSIONAL_TARGET_REQUIRES_RESPONSE_SCALE_FOR_UNIVERSAL_COLLAPSE` unless an explicit dimensionless/scaled response has been preregistered. Dimensionless predictors alone do not make a dimensional response universal.
16. Partial measurements from unrelated publications MUST NOT be stitched into synthetic joint rows and described as world evidence for `F(Pi_1,...,Pi_p)`.
17. A multi-Π candidate without a complete candidate-bound joint observation table MUST remain `UNKNOWN` at U5; lack of such a table MUST NOT be converted into falsification.
18. `search_observations_for_function_forms` MUST remain exposed through the existing `LawSpaceAPI.READ_TOOLS`; parallel algorithm-bearing CLI/script implementations are forbidden.
19. The 15.25.0 synthetic four-Π control is qualification evidence for the implementation only and MUST NOT be counted as a new physical law, world attestation, or U5 pass.
20. Exact reproduction of the five 2026-09-08 cross-domain kernels establishes dimensional reproducibility only; novelty, applicability, the function form, causality, and world validity remain separate evidence questions.


## 15.25.0 exoplanet missing-axis example contract

1. `examples/exoplanets_dimensional_birth_of_G.ipynb` SHALL be an executable worked example, not a new scientific authority or promotion owner.
2. The notebook SHALL use the sealed local CSV and SHALL NOT require network access at execution time.
3. The release SHALL state that the historical 172-row/132-star raw table is absent; the sealed 50-row NASA subset SHALL NOT be labelled as that historical table.
4. `CONST-G`, its value and its registered dimension SHALL NOT be read before the exponent winner and generated dimension are frozen.
5. The structural shell SHALL be explicit and finite: all-three-nonzero primitive integer vectors with `e_a in [-4,4]`, `e_P in [-4,4]`, `e_M in [-3,3]`, modulo global sign. Its current cardinality SHALL be 172.
6. The current frozen winner SHALL be `(3,-2,-1)` on the sealed CSV, yielding generated dimension `(3,-1,-2,0,0,0,0)`.
7. The generated axis SHALL be checked with the existing exact rational dimensional kernel. No notebook-local floating null-space authority may replace it.
8. The augmented axis set `[a,P,M_star,C_generated]` SHALL have exact nullity `p=1` with group equivalent to `(3,-2,-1,-1)`.
9. Registry comparison to `CONST-G` and the optional `4*pi^2` numerical interpretation SHALL occur only post-freeze and SHALL be labelled post-hoc.
10. Passing the notebook SHALL NOT create WORLD attestation, U5, novelty, causality, fundamental-constant discovery, or an independent replication claim.

## EDA chip-design research contract — 15.26.0

1. `EDA-CHIP-DESIGN-RESEARCH/1.0.0` MUST remain the single Atlas owner for the first chip PPA pilot; synthesis/place/route/DRC/LVS algorithms MUST NOT be copied into Atlas.
2. The first live world backend MUST be an actual ORFS execution, with `sky130hd/gcd` the frozen pilot pair unless a new experiment is separately frozen.
3. The candidate pool, knob ranges, common warm start, strategy list, budget and random seed MUST be frozen before world metrics are consumed.
4. A missing OpenROAD/Yosys/KLayout/ORFS backend MUST return `CHIP_PILOT_BACKEND_UNAVAILABLE`; a synthetic or analytical substitute MUST NOT be reported as a chip result.
5. Timing MUST fail when final setup slack is missing/negative or the explicit setup-violation-count metric is missing/nonzero.
6. DRC MUST fail unless the explicit final sign-off `6_drc_count.rpt` receipt is present and zero; detailed-route DRC MUST NOT substitute for sign-off DRC.
7. LVS MUST fail unless an explicit positive netlist-match receipt is available. Missing/ambiguous LVS is never PASS.
8. A configuration failing timing, sign-off DRC, LVS, or final-GDS presence MUST NOT be eligible as the final PPA winner even if its numerical area/power/delay is small.
9. Search normalization MUST be computed from the common preregistered warm-start observations only and then frozen for all strategies.
10. Atlas acquisition MUST reuse the authoritative Query function-form implementation; a second independent polynomial-response owner is forbidden.
11. Random, Grid and Bayesian baselines MUST receive the same warm-start observations and the same evaluation budget as Atlas.
12. Exact duplicate configurations MAY be cached globally; cache reuse MUST NOT be counted as an extra physical evaluation for one strategy.
13. The Bayesian baseline MUST not read unevaluated world values or a hidden optimum.
14. A negative Atlas-vs-baseline outcome MUST be retained as a valid result and MUST NOT trigger same-trial hyperparameter retuning.
15. `qualification_oracle` is implementation qualification only. It MUST NOT contribute to U5, world attestation, semiconductor-law evidence, PPA superiority evidence or tapeout claims.
16. A live pilot may assign any Boolean value to `atlas_beats_all_baselines` only after all four equal-budget strategies have each reached at least one fully feasible design; otherwise the comparison MUST be `INCONCLUSIVE` with value `null`.
17. Release 15.26.0 MUST report real chip superiority as `UNKNOWN` until such a live receipt exists.
18. No result of this pilot alone establishes generalization to other RTL, PDKs, process corners, analog designs, reliability/yield constraints or fabrication readiness.

19. The shipped 15.26.0 GitHub world run MUST checkout ORFS commit `be0dca0b1fd41df54792b3012350cd52bccd99bb` before metrics are read; using a different ORFS revision requires a separately frozen experiment.


## CURRENT 15.27.0 — Function-language birth contract

### Authority and non-duplication

The sole Query function-form authority is `QUERY-DRIVEN-RESEARCH/1.2.0`. `FUNCTION-LANGUAGE-BIRTH/1.0.0-COMPONENT` belongs to `PHI-MATHEMATICAL-INVENTION-KERNEL/1.1.0`; it is a component, not a second owner or optimizer.

### Ordering invariant

```text
exact rational D → frozen ker(D) / Π coordinates
→ baseline polynomial CV
→ OOF residual diagnosis
→ optional function-language birth
→ born-language CV
→ dynamic whole-procedure permutation null
```

Target values cannot modify the exact π basis. Function-language birth changes `F`, never `ker D`.

### Birth invariant

A language may be generated only when both

\[
R_{poly}\ge r_{birth}
\]

and

\[
\max(operation\_signal)>\max(g_0,\sqrt{2\log(M)/n}).
\]

High error alone is insufficient; no minimum language count may be forced.

### Executable grammar invariant

The finite current Query tranche may instantiate `RATIONAL`, `EXPONENTIAL`, `LOGARITHMIC`, `PERIODIC`, `PIECEWISE`, `KERNEL`, and `LATENT`. This is an executable grammar for the current query, not the scientific space and not an assertion that other mathematics does not exist. Fold-dependent transformations are trained inside their folds. Rational near-zero denominators fail closed.

### Multiplicity invariant

If `\mathcal H(y)` is the residual-dependent hypothesis set, every permutation must reconstruct `\mathcal H(y^{(b)})` from the permuted target. Freezing the observed born language and permuting only its coefficients is forbidden. Familywise calibration uses the minimum CV risk over each regenerated complete surface.

### Claim invariant

The operation screen is not formal significance. Selected CV is not unbiased post-selection generalization evidence. Synthetic function-language controls cannot create mathematical novelty, WORLD evidence, U5 or scientific promotion.


## CURRENT 0.15.28.0 — Adaptive evidence-triage contract

Let `n` be the observation count and `u_rel` the declared or robustly estimated relative measurement uncertainty. The sandbox diagnostic information density is

\[
I_{\rm data}=\min\!\left(1,\frac{\log(1+n)}{\log(1001)}\right)\frac{1}{1+10u_{\rm rel}}.
\]

`I_data` is not a p-value, likelihood, Bayes factor or promotion statistic. It is used only to order the reliability of inputs for routing.

The quality partition is

\[
Q(n,u)=\begin{cases}
\mathrm{STRICT}, & n>1000\land u<0.01,\\
\mathrm{EXPLORATORY}, & n<30\lor u>0.10,\\
\mathrm{EMPIRICAL}, & \text{otherwise}.
\end{cases}
\]

The tier thresholds are

\[
(\rho_*,\sigma_*)_{\rm strict}=(0.05,0.05),\qquad
(\rho_*,\sigma_*)_{\rm empirical}=(0.15,0.10),
\]

and `EXPLORATORY` uses `rho*<=0.30` with no sigma requirement **only inside the sandbox**. These numbers never overwrite `PromotionConfig`.

For a sandbox hypothesis define bounded diagnostics

\[
A=1-\rho_{adj},\quad S\in[0,1],\quad C\in[0,1],\quad
P_{FWER}=\mathrm{clip}(p_{FWER}/\alpha_{FWER},0,1).
\]

Given non-negative user weights normalized to unit sum, Atlas computes

\[
DPI=\mathrm{clip}_{[0,1]}\left(
\frac{w_AA+w_SS+w_CC-w_PP_{FWER}}{w_A+w_S+w_C}
\right).
\]

This is a research-priority score only. No value of DPI implies a U-gate pass.

For axis `j`, a what-if coverage gap is normalized by the observed span. Candidate measurements are ordered by

\[
R_j=g_j(1+s_j)(1+u_j),
\]

where `g_j` is normalized uncovered range, `s_j>=0` declared sensitivity and `u_j>=0` relative uncertainty. This is an experiment-design heuristic and not observed evidence.

Human-review state is external and append-only at the action level. `SPONSOR_REVIEW` maps to evidence reacquisition, not U6. `REQUEST_SANDBOX_DIMENSION_EXCEPTION` affects sandbox traversal only; strict U2 remains required. Learned DPI weights are advisory sandbox parameters and are disjoint from the scientific-promotion configuration.


## COLLECTIVE-COORDINATION/1.0.0 — контракт 0.15.29.0

1. Belief/world-model states независимых cognitive cores не сливаются.
2. Совместный план выбирается только среди типизированных proposals.
3. При `HARD_FEASIBILITY` выполняется `Σ cost_i ≤ budget`.
4. При `hard_conflict_exclusion` конфликтующие разные actions не могут входить в один plan.
5. Search worlds и holdout worlds имеют разные content digests; holdout не участвует в selection.
6. Текущая транша 576 кандидатов не является потолком будущего пространства.
7. Qualification не присваивает AGI, consciousness, external superiority или scientific truth.
8. Закрытое архитектурное обязательство сохраняется как resolved anchor и не должно искусственно открываться снова.

## Representation activation / causal establishment — контракт 0.15.29.0

1. `REPRESENTATION_ACTIVATED` SHALL mean only admission into the effective research-local model representation after residual evidence and predictive-improvement checks.
2. `REPRESENTATION_ACTIVATED` SHALL NOT imply `CAUSALLY_ESTABLISHED`.
3. Causal readiness and causal establishment SHALL be emitted separately from representation activation.
4. Empty `causal_ready_axes` and `automatic_causal_axis_selection_allowed=false` SHALL remain compatible with research-local representation activation.
5. `causally_established_axes` SHALL remain empty unless a separate authoritative causal evidence path explicitly establishes the axis.

## Adaptive axis-selection / effective-support — контракт

1. Offered dormant axes SHALL NOT become active merely because they are observable or dimensionally admissible.
2. Large dormant spaces SHALL NOT be treated as exhaustively scanned by a single greedy forward path. The sparse route SHALL perform multi-start joint-zone reconnaissance, allowing pair/multi-axis birth even when no singleton parent is stable, and SHALL selectively deepen only nominated zones under a finite execution budget.
3. Joint-zone activation SHALL require full effective support: every axis admitted by a selected joint zone SHALL occur with non-zero exponent in the selected frozen hypothesis. Unused available axes remain diagnostic only.
4. A first discovery-only group-held-out split MAY be used as a reconnaissance screen. Selection between competing deep zones SHALL use repeated deterministic group partitions with different salts, refitting baseline and trial representations on every repeat; validation and sealed observations SHALL NOT participate.
5. The per-partition screen SHALL require at least 75% positive valid folds and `median(relative_gain) - 1.4826*MAD(relative_gain) > 0`. The repeated selection ensemble SHALL additionally require a majority of partitions to pass, positive median robust margin, and positive pooled robust margin across all held-out discovery folds.
6. Sparse marginal growth after joint-zone selection SHALL score each new axis relative to the current selected representation, not repeatedly relative to the original baseline. Runtime trial budget SHALL remain an execution tranche and SHALL NOT be interpreted as a scientific cardinality ceiling or proof that the remaining space is empty.
7. Parsimony SHALL prefer the smallest stable support that reaches the frozen fit gate; when no support reaches it, growth SHALL stop when no further stable marginal improvement exists. The final activated representation SHALL receive repeated exact-set stability attestation after backward minimization; failure SHALL cancel activation.
8. `REPRESENTATION_ACTIVATED` SHALL NOT mean `EFFECTIVE_FORMULA_SUPPORT`. Effective support SHALL be derived only from non-zero use in the selected frozen hypothesis and SHALL be emitted separately as `effective_support_axis_variables`.
9. Composite terms actually used by the selected hypothesis (interactions, powers or inverse monomials) SHALL be materialized into the next research state as `RESEARCH_LOCAL_DERIVED_AXIS_CANDIDATE`. Such birth SHALL NOT mutate the canonical registry, establish causality or imply scientific promotion.
10. `activated_but_not_effective_support_axis_variables` SHALL remain explicit research state; availability SHALL NOT be rewritten as formula dependence.
11. An exact-subset stability attestation from another existing owner MAY substitute only when it is digest-bound, independently validated, positively transferring and explicitly sealed-free.
12. Validation and sealed evidence MAY test a frozen representation after selection, but SHALL NOT retroactively select its axes, tune the stability ensemble or rescue a candidate that fails discovery stability.
13. Passing this selection contract SHALL establish only a stable research-local representation candidate, not causality, a natural law or scientific novelty.

## Primitive-field operator-coordinate birth — контракт 0.15.29.0

1. Caller input SHALL contain primitive sampled fields, coordinate charts and seven-component quantity dimensions; caller-supplied derivative columns and named PDE templates are forbidden in the primitive-field route.
2. Numerical derivatives and typed local operator coordinates SHALL be generated inside `PRIMITIVE-FIELD-OPERATOR-COORDINATE-BIRTH/1.1.0`.
3. Candidate operator dimensions SHALL equal the target evolution dimension before admission to the research-local grammar.
4. Axis subset selection SHALL use discovery evidence only and SHALL permit adaptive multi-axis representation birth with no fixed axis count per cycle.
5. Sealed holdout SHALL NOT select, refit or alter the born operator support.
6. Primitive-field PASS SHALL NOT establish a physical law, world novelty, Navier–Stokes existence/smoothness or causality of activated axes.

## Operator-language invention Level 3 — контракт 0.15.29.0

1. `OPERATOR-LANGUAGE-BIRTH/1.0.0-COMPONENT` SHALL remain under `PHI-MATHEMATICAL-INVENTION-KERNEL/1.1.0`; it is not a parallel promotion authority.
2. The pre-freeze Level-3 route SHALL receive weak translation/algebra meta-primitives and SHALL NOT receive a named PDE or catalog of differential operators/orders.
3. Generated signatures SHALL pass exact dimension typing and discovery-data identifiability screening before support search.
4. Finite operator-rank and support-trial budgets SHALL be execution guards, not scientific ceilings.
5. Large candidate spaces MAY use sparse forward growth and backward minimization without a fixed target cardinality.
6. Sealed OOD observations SHALL NOT generate the language, select support or refit coefficients.
7. A passing controlled benchmark SHALL NOT establish mathematical novelty, a world law or causal establishment.

## Persistent-residual hidden-term Level 4 — контракт

1. Language expansion SHALL trigger only after the frozen current representation fails its discovery fit gate.
2. Algebraic carrier depth MAY increase without a fixed scientific ceiling; finite shell budgets are runtime guards.
3. Sealed holdout SHALL NOT trigger expansion, select a hidden term or refit it.
4. Hidden-term semantics and coefficients SHALL remain unavailable to the search path until post-freeze verification.
5. A surviving hidden-term representation SHALL remain `CAUSALLY_NOT_ESTABLISHED` and not a promoted law.
6. The top-level receipt SHALL bind `owner`, `schema`, `input_digest`, `axis_registry_digest`, `hypothesis_space_digest`, `code_digest`, `result_digest` and its own `digest`.
7. Level-4 PASS SHALL fail closed unless `CLAIM-PROVENANCE-FIREWALL` verifies the receipt, code and result bindings.
8. `ATLAS_NATIVE_PROVENANCE_ACCEPTED_NOT_SCIENTIFIC_PROMOTION` SHALL mean execution provenance only; it SHALL NOT establish causal or scientific truth.

## Direct-target JHTDB DNS residual research — контракт 0.15.29.0

1. `DIRECT_FIELD_VALUE` SHALL use the target field as response only and SHALL exclude it from every predictor response and carrier signature.
2. JHTDB acquisition SHALL download raw velocity only; derivative and closure predictors SHALL NOT be supplied to Atlas.
3. Discovery and sealed datasets SHALL have disjoint `regime_id`, dataset and Reynolds-regime identities before transfer evaluation.
4. Each generated NPZ SHALL be SHA-256-bound to its acquisition receipt; user-supplied private tokens SHALL be redacted.
5. Sealed and null observations SHALL NOT generate axes, select support or refit coefficients.
6. Finite operator-rank, carrier-depth, subset-trial and HTTP request budgets SHALL be execution guards, not scientific ceilings.
7. `PASS_PROTOCOL_INTEGRITY` SHALL assert protocol execution only. A surviving transfer candidate SHALL remain `NOT_LAW` and `CAUSALLY_NOT_ESTABLISHED`.

## Selective function-language continuation contract (2026-09-20)

A born function language is research state, not a world law. A later residual cycle distinguishes:

- `CURRENT_RESIDUAL_SUPPORTED_LANGUAGE`: the family crosses the current residual birth gate;
- `PERSISTED_EXPLORATORY_LANGUAGE`: born in a previous shell and retained for branch exploration, but not
  currently above the birth gate.

Persisted languages may be searched so that research state is not forgotten, but failure to cross the current
birth gate must remain visible in the receipt. Validation/sealed observations may not be used to select a
language family, coordinate zone, scale or latent rank. Nonlinear/latent features born by a discovery-stable
language are stored as `RESEARCH_LOCAL_DERIVED_AXIS_CANDIDATE`; canonical registration and causal claims
remain forbidden without the ordinary promotion gates and fresh external evidence.

The finite selective language tranche is a compute allocation, not a claim of exhaustive mathematical search.

## Recursive research-local representation continuation — contract extension

1. A research-local axis born in shell \(k\) MAY enter shell \(k+1\) as a frozen coordinate whose source binding, weights,
   standardization and expression are immutable during that continuation cycle.
2. When evaluating incremental shell \(k+1\) candidates by discovery folds, coefficients of the already-frozen representation
   MAY be refit inside each training fold, but the born coordinate definition SHALL NOT be relearned from the held-out fold.
3. Function-language birth SHALL be re-diagnosed on the residual after the complete prior research-local stack, rather than on
   the original residual. Persisted historical languages remain available research state but SHALL be distinguished from
   families that cross the current residual birth gate.
4. Selective reconnaissance MAY use a cheaper finite screen, but final effective selection SHALL require repeated deterministic
   discovery-only group stability. Validation and sealed evidence SHALL NOT select family, zone, latent rank, kernel scale,
   kernel centers or representation depth.
5. LATENT components and KERNEL basis coordinates that arise from a discovery-stable representation SHALL be recorded only as
   `RESEARCH_LOCAL_DERIVED_AXIS_CANDIDATE`; their birth SHALL NOT imply scientific transfer, causality or canonical registration.
6. Failure of outer validation SHALL block promotion but SHALL NOT be interpreted as proof that the remaining representation
   space is empty. A further shell requires residual evidence and remains exploratory until fresh external confirmation exists.
7. A finite recursive shell budget SHALL remain an execution tranche, not a scientific-space cardinality ceiling.


## Contract: multibranch residual closure and regime stress

Для adaptive residual research обязательны следующие различия состояний:

\[
\texttt{BORN\_AXIS}\neq\texttt{STABLE\_REPRESENTATION}\neq\texttt{CANONICAL\_AXIS}\neq\texttt{CAUSAL\_LAW}.
\]

### Multibranch contract

1. Не допускается продолжать только один greedy branch, если current state содержит несколько research-local alternatives.
2. Wide reconnaissance может использовать дешёвый representative variant, но expensive deep budget распределяется только по discovery evidence.
3. Каждая language family получает ненулевой exploration floor, если она рождена current residual и не исключена математически.
4. Validation и sealed не участвуют в branch budget allocation или выборе branch.
5. Finite budget не является scientific-space ceiling.

### Joint stability contract

Для продвижения нелинейного residual branch требуется

\[
G_{joint}=G_{group}\land G_{tail}.
\]

`G_group` — repeated discovery-only grouped stability с существующим robust gate.

`G_tail` — discovery-only support/regime stress: для каждой координаты candidate-zone отдельно holdout-ятся нижний и верхний 15% empirical support; branch и frozen prior stack refit-ятся без этого tail и проверяются на нём. Tail gains проходят тот же robust gate:

\[
\text{positive fraction}\ge0.75,
\quad
m>0,
\quad
m-1.4826MAD>0.
\]

Если `G_group=true`, но `G_tail=false`, representation получает статус `TAIL_FRAGILE_RESEARCH_CANDIDATE` и не может быть parent branch следующей scientific-promotion цепочки. Validation не может «спасти» такой branch.

Если ни одна frontier branch не имеет `G_joint=true`, current tranche закрывается как

`REPRESENTATION_GAP_FRONTIER_OPEN_NO_STRESS_ROBUST_BRANCH`.

Этот статус означает локальное завершение объявленного adaptive tranche, а не доказательство отсутствия неизвестной структуры во всём открытом пространстве.

## Availability-adaptive observational contract

1. Every input observation row SHALL produce exactly one observational passport; missing coordinates SHALL NOT delete the row from the catalogue state.
2. For object \(i\), Atlas SHALL retain the observed mask \(m_i\) and maximal compatible subspace \(\mathcal X_i\).
3. `NOT_OBSERVED`, `NO_EFFECT`, `EXCLUDED`, `MODEL_INFERRED`, and `CENSORED_LIMIT` SHALL remain distinct states. `LIMIT != CENTRAL_VALUE`: any non-zero Archive `*lim` field MUST prevent that numerical value from being used as an exact point observation in derived physics or feature availability.
4. Upper/lower limits MAY remain as censored evidence and MAY participate only in methods whose likelihood/constraint semantics explicitly support censoring. They MUST NOT silently enter density, two-body correction, ordinary least-squares residual search, or exact closure as central values.
5. A frozen relation MAY infer one missing coordinate only when all remaining required coordinates are observed central values or already derived from an established identity. Inferred coordinates SHALL be provenance-labelled and SHALL NOT be treated as observations.
6. Rows containing model-inferred orbital coordinates SHALL NOT be used to estimate the residual/error of the same frozen orbital relation.
7. Derived physical zones MAY include orbital closure, planet structure, stellar structure, irradiation consistency, eccentric geometry, uncertainty space and catalogue context; each zone SHALL declare its required observed coordinates.
8. Residual-axis stability MAY use different row subsets per axis/zone, but every selection SHALL remain discovery-only and host-group aware. A complete-case population SHALL NOT be treated as representative without an explicit selection-bias comparison.
9. Availability-adaptive analysis SHALL report coverage counts, unresolved objects, inference provenance and consistency outliers. Outlier status is a research/data-quality flag, not a causal or world-law claim.
10. Finite availability zones do not imply exhaustion of the observational space. Missingness patterns and provenance MAY themselves become research-local coordinates, but only under the ordinary claim/stability gates.
11. Scientific promotion of any residual law still requires group stability, regime/tail stability and fresh external/self-consistent evidence; availability expansion does not weaken these gates.



## Candidate ATTACK + DEFENSE contract (2026-09-20)

1. Every promoted research candidate SHALL have both an explicit falsification/attack contract and an explicit defense contract. Absence of either SHALL block scientific promotion.
2. `ATTACK` SHALL attempt transfer failure, tail/regime failure, provenance inconsistency, competing-representation superiority and fresh-evidence falsification.
3. `DEFENSE` SHALL maximize candidate consistency only inside predeclared observational uncertainty, censoring constraints, nuisance coordinates and validity domains. Held-out or sealed observations SHALL NOT be used to invent, tune or select the defense.
4. `LIMIT != CENTRAL_VALUE`, but `LIMIT != NO_DATA`. Upper/lower limits SHALL remain inequality evidence. `M sini` SHALL be treated as a lower bound on true mass unless inclination is independently resolved.
5. For a candidate region \(R_H\) and propagated feasible interval/set \(I_q\), Atlas SHALL distinguish: `REQUIRED` if \(I_q\subseteq R_H\); `ALLOWED` if \(I_q\cap R_H\neq\emptyset\); `EXCLUDED` if \(I_q\cap R_H=\emptyset\). Wide uncertainty SHALL NOT be silently converted into rejection.
6. Failure of a population-wide candidate SHALL NOT imply failure in every predeclared regime. Regime-local defense is allowed only when the regime definition is independent of held-out outcome and frozen before outer validation.
7. A coherent shared discrepancy across multiple objects in one host/source MAY generate a research-local latent coordinate (e.g. \(S_{catalog}=\lambda_h S_{model}\)). Such a coordinate SHALL remain non-canonical and non-causal until provenance-resolved/fresh evidence distinguishes competing interpretations.
8. A candidate may receive `REGIME_LOCAL` or `TAIL_LIMITED` status when its declared validity domain is narrower than the full population. These states SHALL NOT be rewritten as universal laws, but SHALL NOT be discarded as null effects either.
9. Prediction/falsification owners SHALL emit `candidate_defense_contract` alongside `falsification_criterion`, including supporting measurements, validity domain, nuisance coordinates and censoring semantics.
10. Scientific promotion requires both attack survival and defense evidence plus the ordinary fresh-evidence/claim-provenance firewall. Defense evidence alone never establishes causality.
11. When a regime-local candidate survives population transfer but loses its effect after a predeclared within-group/host fixed-effect scope audit, Atlas SHALL lower the mechanism scope to `HOST_OR_SURVEY_MEDIATED_CANDIDATE` (or the corresponding group-level state) rather than erase the association or claim a planet/object-local mechanism.


## Hierarchical observational theory contract v1.0 (2026-09-20)

1. A compiled observational theory SHALL explicitly separate `UNIVERSAL_STRUCTURE`, `GROUP_OR_HOST_LATENT_STATE`, `REGIME_LOCAL_STRUCTURE` and `FEASIBLE_OBSERVATIONAL_DOMAINS`.
2. A group/host latent coordinate SHALL NOT be promoted from same-group correlation alone. It SHALL make a target-held-out prediction using only sibling/group observations that exclude the target.
3. For host theory \(y_{hp}=\alpha_h+f_R(x_{hp})+\epsilon_{hp}\), the target planet SHALL NOT be used to estimate \(\alpha_h\) for its own predictive test.
4. Global baselines and model-selection choices SHALL be frozen from discovery data. Validation/sealed observations SHALL NOT choose the latent estimator, feature family, regularization, regime definition or defense protocol.
5. Censored and uncertain observations SHALL define feasible sets \(\Omega_i\). A common group latent state is `ALLOWED` only when the intersection of member feasible sets is non-empty; non-empty intersection SHALL NOT imply causality.
6. Known-coordinate explanations for a born host/group latent state SHALL receive an ATTACK that includes discovery stability, regime/tail stress and outer transfer. Multivariate known-axis explanations MAY be tried only with discovery-only model selection.
7. Failure of tested known coordinates to explain a latent state SHALL yield `MECHANISM_UNRESOLVED`, not `NEW_PHYSICS_PROVEN`.
8. Regime-local object terms SHALL be scope-audited with within-group/host centering when repeated objects per group exist. A term that fails within-group outer transfer SHALL be lowered to `HOST_OR_SURVEY_MEDIATED_CANDIDATE` rather than erased or claimed object-local.
9. Compiled hierarchical theories SHALL include at least two competing explanations and at least one prospective prediction with explicit falsification and defense criteria.
10. `HIERARCHICAL_THEORY_CANDIDATE_COMPILED` establishes only formal completeness/testability. Scientific promotion requires fresh external/self-consistent evidence and the ordinary claim-provenance firewall.
11. For the current exoplanet theory the observational equation is

\[
\log\frac{S^{catalog}_{hp}}{S^{phys}_{hp}}
=\alpha_h+f_{\mathcal R}(x_{hp})+\varepsilon_{hp},
\]

with \(S^{phys}\) bound to the established stellar irradiation baseline. `alpha_h` remains research-local and non-causal until competing provenance/calibration/physical interpretations are discriminated.

## Hierarchical observational theory contract v1.1 — representation mechanism vs causal origin

1. A predictive group/host latent coordinate SHALL be algebraically reduced to known derived representations whenever possible before being treated as an unidentified physical coordinate.
2. `REPRESENTATION_MECHANISM_IDENTIFIED` SHALL NOT imply `CAUSAL_ORIGIN_RESOLVED`.
3. For an irradiation host layer Atlas SHALL recognize the identity
   \[
   L^{eff}_{h,p}/L_\odot=(S^{catalog}_{h,p}/S_\oplus)(a_{h,p}/\mathrm{AU})^2,
   \]
   \[
   L^{(R,T)}_{h,p}/L_\odot=(R_\star/R_\odot)^2(T_{eff}/5772\,\mathrm K)^4,
   \]
   and hence \(\lambda_{h,p}=L^{eff}_{h,p}/L^{(R,T)}_{h,p}\).
4. The representation identity SHALL be checked numerically against the previously defined latent coordinate; mismatch beyond floating-point tolerance blocks mechanism identification.
5. A host luminosity representation SHALL make a target-held-out sibling prediction: estimate \(L^{eff}_h\) from sibling planets only, then predict the target with \(\widehat S=\widehat L^{eff}_h/a^2\). The held-out target SHALL NOT contribute to \(\widehat L^{eff}_h\).
6. Causal-origin candidates SHALL remain separate: source/provenance/calibration, alternative stellar state/model, or missing stellar physics. No origin may be promoted merely because the luminosity representation is predictive.
7. Fresh self-consistent `PS/default_flag=1` evidence with provenance-linked stellar and planetary parameters is required to distinguish those causal origins.
8. Scientific promotion SHALL be blocked while `causal_origin_resolved=false`, even when the representation identity and sibling prediction are supported.

## P3: Scientific closed-loop contract

`HIERARCHICAL_OBSERVATIONAL_THEORY/1.0.0` MAY carry frozen `experimental_models`. Automatic experiment selection is permitted only when at least two competing explanation IDs and a complete explanation-specific prediction map are frozen before measurement.

Required invariants:

1. `measurement_visible_during_selection = false`.
2. Experiment selection MUST use only frozen theory digest, experimental models, declared feasibility and cost budget.
3. For every selectable experiment, `set(predictions.keys())` MUST equal the full frozen `set(competing_explanation_ids)`. Missing or unknown explanation IDs MUST block selection; missing scientific predictions MUST NOT be invented merely to make the portfolio complete.
4. `fully_distinguishes_all_explanations` is meaningful only after all `n(n-1)/2` pairs of the complete frozen explanation set are represented by valid predictions.
5. The theory digest, frozen portfolio digest and selected experiment binding MUST be verified before post-freeze revision.
6. A post-freeze measurement MUST match both `experiment_id` and `freeze_digest`; otherwise revision fails closed.
7. Post-freeze evidence MUST NOT be reused to redesign the already selected experiment.
8. If no frozen explanation is compatible with the new observation, the required state is `REPRESENTATION_EXPANSION_REQUIRED`; nearest-theory guessing is forbidden.
9. Closed-loop qualification on synthetic hidden worlds is not world confirmation or novelty evidence.

Experiment scoring for P3 is

\[
U(e)=\frac{D_{\min}(e)+0.25\,\bar D(e)}{\max(C(e),\epsilon)}.
\]

`D` is computed from frozen categorical, interval, or Gaussian prediction semantics. Cost/feasibility filtering occurs before argmax.

### P3 domain-independent reasoning invariant

The P3 experiment-selection and post-freeze revision algorithms MUST be domain-independent. A scientific domain MAY provide typed observables, units/dimensions, constraints, competing explanations, experimental models, outcome semantics, measurement adapters and evidence provenance. A domain MUST NOT select a different experiment-scoring or theory-revision algorithm merely because its `domain_id` differs.

Normative invariants:

1. Changing only `domain_id` or domain labels MUST NOT change experiment utility, pairwise divergence, prediction-completeness rules or revision status. Domain metadata remains bound by the theory and freeze digests; domain independence does not permit removing provenance from integrity checks.
2. The same owners MUST process qualified astronomy, materials, fluid-dynamics, mathematics and other scientific portfolio contracts: `HIERARCHICAL-OBSERVATIONAL-THEORY/1.0.0` → `HIERARCHICAL-OBSERVATIONAL-EXPERIMENT/1.0.0` → `HIERARCHICAL-OBSERVATIONAL-THEORY-REVISION/1.0.0`.
3. Domain adapters MAY transform real measurements into the frozen observable/outcome contract, but MUST NOT bypass completeness, blindness, digest binding, cost/feasibility filtering or unsupported-outcome handling.
4. A new science SHOULD be integrated by typed contracts/adapters and existing owners first. A new reasoning algorithm requires an explicit proof that the existing general contract cannot represent the needed semantics; a domain name alone is never sufficient justification.
5. Qualification MUST include a domain-label invariance control in which the abstract portfolio is held fixed while only domain metadata changes; selected experiment and utility MUST remain unchanged.
6. Qualification MUST exercise more than one predictive semantics. The current universal portfolio qualification covers categorical, interval and Gaussian models and proof/counterexample evidence represented through the same frozen categorical contract.
7. Cross-domain synthetic qualification demonstrates algorithmic portability only. It MUST NOT be relabelled as real-world scientific confirmation, proof that all sciences are solved, or evidence that domain-specific measurement semantics are unnecessary.

The release qualification embeds `phi-universal-scientific-portfolio-qualification/v1` inside the existing long-horizon qualification instead of introducing a second scientific-cycle owner.

### Real scientific portfolio ingress invariant

Existing scientific portfolios from any domain MUST enter P3 through one domain-independent readiness contract. Domain-specific code MAY map source schemas, units, observables and measurement adapters into the common representation, but MUST NOT decide experiment utility, prediction completeness, freeze validity, theory revision or promotion.

Required fail-closed readiness states include:

```text
PORTFOLIO_P3_THEORY_CONTRACT_REQUIRED
PORTFOLIO_COMPETING_EXPLANATIONS_REQUIRED
PORTFOLIO_EXPERIMENTAL_MODELS_REQUIRED
PORTFOLIO_PREDICTION_CONTRACT_REQUIRED
PORTFOLIO_FROZEN_FRESH_MEASUREMENT_REQUIRED
```

An existing real, retrospective, blind-holdout or literature-grounded artifact MUST NOT be re-labelled as the post-freeze measurement of a newly frozen P3 experiment unless its acquisition was bound to that exact freeze before observation. Missing hypotheses or predictive distributions MUST NOT be inferred from evidence observed after the prospective boundary merely to unblock selection.

A requirement for `NuclearExperimentSelector`, `ChemistryRevisionAlgorithm`, `AstronomyPredictionCompleteness`, or any equivalent domain-specific reasoning owner is an architectural gap in the common representation contract and MUST NOT be treated as normal extension. A domain adapter is allowed to expose typed content; the common P3 owners retain selection and revision authority.

The repository-level qualification MUST route at least two distinct real-science domains through this common ingress contract without reusing prior evidence as post-freeze measurement.

## Hypothesis-family lineage and source capability

Failure of a concrete representation MUST NOT automatically falsify its family. A declared family-invariant falsification closes the family; no positive child status overrides that closure. Within a supplied lineage, family ID, statement and preserved invariants are immutable, previous records require valid complete digests, and a retired form cannot be revived by a different coefficient fit. Child continuation requires an explicit structural identity; unsupported or missing structural identity fails closed. These rules govern research state, not scientific promotion or independent authenticity of submitted evidence.

Observational archives MUST NOT be treated as arbitrary-state forward simulators. Their natural samples and transformations are frozen before response acquisition, and source identities and protocol digests are bound. Merely declaring an outcome to be unseen does not independently attest chronology. Existing/raw observations are not a completed discriminating-experiment result. Domain metadata does not select a separate lineage algorithm; domain adapters remain responsible for measurement semantics.


## P3: Frozen representational-novelty benchmark contract

Benchmark task definitions, discovery/sealed split semantics, baseline classes and metrics are bound by a content digest before execution. Sealed rows MUST NOT participate in representation selection. Required checks are:

- pure joint interaction birth;
- multiple joint interaction birth;
- unseen transfer without sealed refit;
- zero false births on an intercept-closed task;
- raw-linear baseline failure on interaction tasks;
- fixed-quadratic oracle success only as a supplied-grammar upper bound;
- successful theory→experiment→evidence→revision on a hidden synthetic outcome.

Passing this benchmark establishes only that the implemented Atlas mechanism works on the frozen synthetic controls. It does not establish external scientific novelty, superiority over named external systems, or scientific priority.

## Open-ended autonomous mathematical candidate-birth contract

The following rules are normative for any problem that reaches UNKNOWN without
a sufficiently grounded specialized candidate-birth owner.

1. `MATHEMATICAL_INVENTION` MUST be eligible as the domain-neutral first-candidate
   bootstrap.  Lack of domain overlap MUST NOT by itself produce
   `CANDIDATE_BIRTH_CAPABILITY_GAP`.
2. A specialized owner MAY be preferred when the frozen semantic/evidence
   contract genuinely grounds it.  The generic mathematical bootstrap MUST NOT
   be replaced by a hand-authored per-theorem route.
3. Registered canonical axes and registered representation catalogs MUST be
   treated as context, not as the upper bound of the scientific search space.
4. Research-local axes MAY be born in adaptive cardinality, including
   higher-order interactions.  Such birth MUST NOT silently mutate the canonical
   registry.
5. Unresolved obligations MUST remain first-class residuals in the continuation.
   They MAY create new `PROOF_GAP::*` research-local axes, generated operations
   and representation signatures on later epochs.  Their provenance MUST bind
   the source obligation; opaque random branch creation is not a substitute for
   gap-driven birth.  The system MUST NOT restrict future proof programs to a
   fixed list of named mathematical methods.
6. A finite execution slice MAY impose resource budgets.  Those budgets MUST NOT
   become scientific ceilings and MUST NOT change UNKNOWN into TRUE/FALSE.
7. The authoritative continuation MUST preserve the complete research-local axis
   and generated-operation frontier.  A display limit or active scheduling budget
   MUST NOT silently discard older coordinates from future search.
8. Every continuation MUST bind the frozen problem digest and validate its own
   content digest before reuse.
9. Successive synchronous or persistent campaign slices MUST consume the exact
   continuation of the preceding slice.  Restarting epoch zero while reporting a
   continuing campaign is forbidden.
10. Generated proof programs MUST remain unresolved until their obligations have
    executed verification evidence.  Candidate generation is never theorem
    promotion.
11. A campaign slice-budget exhaustion MUST return a continuation status such as
    `AUTONOMOUS_RESEARCH_CAMPAIGN_CONTINUATION_FROZEN`; it MUST NOT report a
    completed scientific solution.
12. Open-ended search MUST NOT be documented as a guarantee that every arbitrary
    problem will eventually be solved.
13. Formal proof, verified counterexample/obstruction, or another explicitly
    rigorous terminal certificate MUST remain separate from compute scheduling.
14. External ChatGPT/OpenAI solutions MUST NOT enter the blind Atlas discovery
    state.  The internal candidate/frontier freeze precedes external reveal.
15. General mechanisms learned after verification MAY enter common mechanism
    memory; theorem truth, domain assumptions and external answers MUST NOT be
    transferred as universal truth.

The authoritative mathematical research state can be written

\[
S_e=(Q,A_e,O_e,R_e,H_e,G_e,L_e)
\]

and a valid continuation must satisfy

\[
A_{e+1}\supseteq A_e,\qquad O_{e+1}\supseteq O_e
\]

for the retained authoritative frontier, except where a separately verified
falsification/lifecycle transition marks an object inactive without deleting its
provenance.  Compute scheduling may choose a strict subset for the current
execution lane, but that scheduling subset is not the epistemic state.


## Proof-obligation discharge and theorem-closure loop (current)

The Mathematical Invention Kernel is now `PHI-MATHEMATICAL-INVENTION-KERNEL/1.5.0`. Open-ended candidate birth is no longer followed immediately by another expansion shell. The same kernel first compiles born proof obligations into a prioritized executable portfolio and attempts to discharge them.

The authoritative loop is now

`UNKNOWN → candidate/representation birth → proof obligations → executable task compilation → discharge/refutation → unresolved residuals → new axes/representations → next shell`.

`PROOF-OBLIGATION-DISCHARGE/1.1.0-COMPONENT` is a component of the existing Mathematical Invention Kernel, not a parallel solver. It supports structural consistency checks, exact symbolic identities, finite exhaustive checks, finite counterexample-region searches, formal proof artifacts and digest-bound witnessed evidence. A missing executable specification remains `UNRESOLVED`; it is never counted as a proof. A counterexample rejects only the scoped branch unless a global implication has itself been established.

Tasks are ordered by expected theorem-closure gain per execution cost. This ordering is scheduling only: it is not a probability of truth and cannot change epistemic status. Unresolved obligations are written back into the existing continuation receipt and causally drive the next research-local axis/operation birth.

Qualification after integration: Mathematical Invention 60/60 PASS; Autonomous Research 56/56 PASS; Knowledge Evolution 38/38 PASS; Adaptive Axis Research 25/25 PASS; Long-Horizon 30/30 PASS; Reflexive 41/41 PASS; Developmental Open-Endedness 30/30 PASS; Research Proof 10/10 PASS; ScienceAtlas Core 10/10 PASS; Python source compile 212/212 PASS. The full repository pytest run produced 52 progress points but exceeded the 260 s runtime budget, so no full-suite PASS is claimed.

A fresh blind Navier–Stokes control with no external solution revealed ran two new slices. Each slice executed 12 proof-obligation tasks and discharged 12 structurally executable obligations, while substantive PDE obligations remained unresolved. The campaign therefore continued rather than claiming the Millennium problem solved. This is the intended fail-closed boundary: the discharge machinery works, but actual theorem closure still requires born proof programs to compile substantive mathematical lemmas into executable symbolic/formal/attested checks.


## Current semantic obligation contract

`PHI-MATHEMATICAL-INVENTION-KERNEL/1.5.0` SHALL route every born substantive proof obligation through `SEMANTIC-PROOF-OBLIGATION-COMPILER/1.0.0-COMPONENT` before discharge. The compiler SHALL preserve the frozen source claim, emit a typed schema, emit an executable verifier only when semantics are sufficient, otherwise enumerate missing bindings, and freeze a dependency artifact. Typed-but-unbound obligations SHALL remain unresolved. Missing bindings MAY create research-local axes/operations but SHALL NOT become canonical axes without the ordinary lifecycle gates. A frozen dependency graph or formal handoff SHALL NOT be treated as theorem proof.


### Final semantic-obligation compiler qualification

After the semantic compiler, typed-binding gap birth and formal-artifact wiring were frozen, the current tree was requalified end-to-end. Current results: Mathematical Invention **70/70 PASS**; Knowledge Evolution **38/38 PASS**; Autonomous Research **56/56 PASS**; Adaptive Axis Research **25/25 PASS**; Research Proof **10/10 PASS**; ScienceAtlas Core **10/10 PASS**; Long-Horizon Blind Cycle **30/30 PASS**; Collective Coordination **19/19 PASS**; Developmental Open-Endedness **30/30 PASS**; Reflexive Architecture **41/41 PASS**; Universal Experiment **PASS**; Python source compilation **212/212 PASS**. The complete repository suite also finished: **221/221 pytest PASS in 195.91 s**.

The blind Navier–Stokes semantic run remains deliberately non-terminal: 32 generated proof-program candidates, 116 research-local axes, 64 typed unresolved substantive obligations and 23 later-shell axes born directly from semantic binding gaps. This qualification proves the compilation/search mechanism, not the Millennium theorem.


## 15.10.3 — Semantic binding invention and validation frontier

The current Mathematical Invention Kernel is `PHI-MATHEMATICAL-INVENTION-KERNEL/1.5.0`. `SEMANTIC-BINDING-INVENTION/1.0.0-COMPONENT` is embedded in the existing kernel after semantic-obligation compilation and before proof-discharge continuation. It does not select a named domain method catalogue. For every typed missing binding it constructs a research-local mathematical object from the frozen schema. Qualified object families include generated regularity/seminorm spaces, energy or norm functionals, invariant candidates, witness/obstruction families, comparison functionals, asymptotic weights, convergence structures, operator-signature families and breakdown/blow-up criteria.

A generated binding object is not accepted as correct merely because it was born. Each generated object carries explicit validation obligations: provenance alignment with the frozen statement, well-typedness, and discrimination/closure evidence. Only bindings exactly recoverable from the frozen typed statement may be marked statement-grounded, and statement grounding is still not theorem proof. Unvalidated binding objects are carried into the digest-bound continuation and birth their own `BINDING_OBJECT::*` research-local axes on later shells.

The resulting loop is

`typed binding gap -> generated binding object -> binding validation obligations -> executable/formal discharge or residual -> new research-local axes/representations -> next shell`.

Blind Navier–Stokes binding-invention control, using only the frozen problem statement and no external solution, executed four search slices (eight complexity epochs), generated 64 proof-program candidates and 391 research-local axes. 60 axes were born directly from invented binding objects. Across slices 2–4, 48 provenance-binding checks and 48 binding well-typedness checks were executed and discharged structurally; discrimination/closure validity remained unresolved. The run remained non-terminal and did not claim an independent Navier–Stokes proof. This demonstrates binding-content invention and continuation, not correctness of any particular generated function space, norm, invariant or blow-up criterion.

The universal proof-mechanism memory now seeds 26 domain-neutral mechanisms. It preserves the binding mechanisms `PM-BINDING-INVENTION`, `PM-BINDING-VALIDATION`, and `PM-STATEMENT-GROUNDED-BINDING` and adds `PM-REPRESENTATION-CLASS-FAILURE`, `PM-REPRESENTATION-LANGUAGE-BIRTH`, and `PM-NON-RENAMING-GOAL-CLOSURE`. Reuse transfers the verification/invention mechanism only; it never transfers theorem truth.

## FINAL-008 autonomous representation-language contract

1. The system SHALL attempt the minimum sufficient ontology change before representation-class birth. Successful ordinary axis-level revision SHALL suppress deeper representation-language birth for that revision.
2. `REPRESENTATION-CLASS-FAILURE-DETECTOR/1.0.0-COMPONENT` SHALL require multiple recorded revision attempts, persistent residual evidence, and stalled goal closure. Its output is a hypothesis, not proof that an old representation is impossible.
3. `AUTONOMOUS-REPRESENTATION-LANGUAGE-BIRTH/1.0.0-COMPONENT` SHALL construct research-local representation definitions from carrier, relations, operations, equivalence, observation map, candidate invariants, and composition rules. It SHALL NOT select a named representation class from a domain catalogue as the birth result.
4. Every born representation class SHALL be content-addressed, research-local, and non-canonical. It SHALL NOT mutate the canonical axis registry or scientific-law registry.
5. Acceptance SHALL require a non-renaming ablation/holdout gate and strictly positive measured goal-closure gain over the prior representation on the frozen control. A rename or lossless restatement without new discrimination SHALL NOT pass.
6. WORLD/provider output SHALL remain governed by FINAL-007: registered capability matching, bounded execution, independent WORLD attestation, and ScientificVerification remain mandatory. Provider output alone SHALL NOT count as WORLD evidence.
7. Common memory MAY retain the general birth/validation mechanism, but SHALL NOT carry theorem truth, domain conclusions, or a claim that a born representation is universally novel.

## FINAL-009 normative contract — autonomous meta-language / ontology birth

1. `PHI-MATHEMATICAL-INVENTION-KERNEL/1.6.0` SHALL preserve FINAL-008 and MAY escalate to `AUTONOMOUS-META-LANGUAGE-ONTOLOGY-BIRTH/1.0.0-COMPONENT` only after representation-class inadequacy is warranted and the prior language has not passed its validation gate.
2. FINAL-009 SHALL NOT receive a target constructor arity, named representation family, or revealed control solution as a pre-freeze input.
3. FINAL-009 MAY synthesize constructor programs only from its declared low-level program primitives. Constructor arity, carrier form, composition law, equivalence semantics, and observation semantics SHALL be recorded as outputs of the born program.
4. Constructor selection SHALL be performed without the untouched acceptance groups. A born ontology SHALL be accepted only when untouched-group performance shows strictly positive goal-closure gain over the prior language and the non-renaming gate passes.
5. A no-signal control or a constructor that merely renames/re-encodes the prior language SHALL remain rejected.
6. Every accepted ontology object SHALL remain content-addressed, research-local, and non-canonical. It SHALL NOT mutate the canonical axis, representation, or scientific-law registry automatically.
7. Common memory MAY retain the domain-neutral mechanisms of meta-constructor birth and validation, but SHALL NOT transfer task labels, theorem truth, control answers, or a claim of world novelty.
8. Qualification of FINAL-009 SHALL NOT be described as proof of AGI or unrestricted free ontology birth because the low-level constructor-program primitives remain architecturally supplied.


## Noise-robust primitive-field operator realization contract

1. `FINITE_DIFFERENCE_7PT` SHALL remain the default compatibility realization unless an explicit `primitive_field_request.operator_estimation` mode is supplied.
2. `LOCAL_POLYNOMIAL_ROBUST` SHALL derive local derivatives only from caller-supplied primitive samples and coordinate charts. It SHALL NOT receive or inspect a named PDE, target formula, target coefficients, candidate support, or sealed-holdout score.
3. Estimator configuration SHALL be recorded in `primitive_field_operator_birth.operator_estimation` and included in the receipt digest.
4. Changing the numerical derivative estimator SHALL NOT alter quantity dimensions, generated operator signatures, scientific lifecycle semantics, causal status, or law-promotion authority.
5. Endpoint values not supported by the complete local-polynomial window SHALL be masked as unavailable and SHALL NOT enter discovery or sealed fitting.
6. A robust estimator is a measurement/operator-realization mechanism, not a physical-law candidate. Improved derivative accuracy SHALL NOT itself count as evidence for a law.
7. Measurement noise SHALL NOT relax fit, transfer, null-control, repeated-stability, or independent-evidence requirements. If the recovered structure ceases to satisfy the existing gates, the result SHALL remain a representation/residual gap.
8. Real simulation data with artificially injected measurement noise SHALL be labelled as such and SHALL NOT be described as real laboratory-noise evidence.
9. Persistent failure of pointwise operator realization MAY justify a new weak/integral representation obligation under Mathematical Invention, but SHALL NOT silently substitute such a representation without a separate born-object receipt and holdout validation.
10. Integral/weak operator representation birth SHALL be reachable only after a digest-bound repeated pointwise failure receipt establishes an inadequacy hypothesis; ordinary successful pointwise recovery SHALL suppress this birth.
11. The public caller SHALL NOT provide a named weak form, named PDE, test function, `integral_representation`, `weak_representation`, or `operator_representation` as the answer. Such keys SHALL fail closed on the autonomous route.
12. Mathematical Invention MAY compose a research-local integral constructor only from low-level primitives such as compact support, smooth probe generation, pointwise product, window integration, derivative transfer, and boundary annihilation. These human-defined primitives SHALL be disclosed in the receipt.
13. Candidate integral constructors SHALL be selected and ranked using DISCOVERY data only. The original `SEALED_HOLDOUT` SHALL NOT select support size, probe power, stride, binding semantics, operator support, or coefficients.
14. The selected integral constructor SHALL be frozen before original sealed replay. Sealed failure SHALL reject the born representation and preserve the representation gap; it SHALL NOT trigger refit or rescue.
15. Carrier/derivative binding SHALL be executable and typed. A carrier varying along the differentiated coordinate SHALL NOT be silently pulled through integration by parts unless an independently executable identity supplies the missing derivative terms.
16. `INTEGRAL_OPERATOR_REPRESENTATION_RETAINED_RESEARCH_LOCAL_NOT_LAW` SHALL mean only that the born representation closes the current frozen goal on untouched evidence. It SHALL NOT establish causality, a canonical operator ontology, a new physical law, or world novelty.
17. `INTEGRAL_OPERATOR_REPRESENTATION_REJECTED_POINTWISE_GAP_PRESERVED` SHALL preserve UNKNOWN and the prior gap rather than deleting the born class from research memory or converting failure to falsity.


## 2026-10-07 Open Epistemic Frontier contract

1. The scientific search space SHALL have no fixed global axis-order, candidate-count, theory-count or theory-junction ceiling. A runtime call MAY have a finite step budget; that budget SHALL NOT be interpreted as a scientific-space bound.
2. Provider realization SHALL NOT count as a frozen prediction. A candidate-specific prediction counts only when its receipt is digest-bound to the exact selected frozen response projection and is frozen before target reveal.
3. A pre-existing valid prediction freeze SHALL satisfy `prediction_refreeze_required` when it binds the same selected response route; duplicate refreezing SHALL NOT be required merely because the provider contract marks the route as requiring pre-world prediction.
4. Every provider-realized candidate without a valid selected-route freeze SHALL retain a digest-bound prediction-freeze obligation. Missing prediction content SHALL NOT be fabricated.
5. Theory-pair interfaces SHALL be addressable as neutral research-local junction objects `ζ_j`. A junction symbol SHALL NOT imply a mediator, latent variable, causal link or unification.
6. Theory-junction traversal SHALL use an append-only birth order and a fair repeated dovetail with `fixed_global_step_ceiling=None`. New theories SHALL extend the junction space without deleting previously materialized junctions.
7. Candidate epistemic passports SHALL be append-only digest chains. A new passport revision SHALL reference the previous passport digest; prior revisions and negative evidence SHALL NOT be deleted.
8. Candidate passports, junction residuals and prediction-freeze obligations SHALL remain research-local and SHALL NOT mutate canonical axes or promote scientific laws.
9. WORLD evidence, identifiability, OOD/generalization, independent replication and Scientific Promotion remain unchanged downstream requirements.

## 2026-10-07 Prediction-Bridge Invention contract

1. Provider response realization SHALL NOT be interpreted as a candidate-specific forward model.
2. A matching `quantity_id` SHALL NOT establish matching source role, source owner, experiment semantics or physical observable identity.
3. A missing candidate→provider-response forward relation SHALL be represented by a stable research-local `ζ_p` bridge object; `ζ_p` SHALL NOT imply a latent variable, causal mediator or canonical axis.
4. Mathematical Invention SHALL NOT fabricate a numerical prediction solely from a provider response projection, a quantity-class match, a candidate label or a theory-junction label.
5. Any candidate-native bridge invention SHALL be selected from discovery-side evidence only and SHALL be frozen before held-out/world target reveal.
6. An invention-routed bridge SHALL require typed source-role binding plus candidate-native discovery evidence, OOF residual/operator-probe evidence or another existing admissible Mathematical Invention evidence contract.
7. The same scientific quantity observed in different experiments SHALL remain semantically distinct until an explicit typed equivalence/transfer contract is proven.
8. Absence of a capable candidate-native provider SHALL be retained as evidence debt, not candidate falsification.
9. A bridge receipt SHALL remain research-local until it produces a candidate-specific frozen numerical prediction on the exact selected response space.
10. No bridge attempt, synthetic control, internal digest or provider match SHALL count as WORLD evidence or Scientific Promotion.
\n\n## 2026-10-08 candidate-native evidence acquisition contract\n\n1. A declared official remote dataset route SHALL NOT be counted as a capable provider until its required artifacts are locally materialized and pass the existing digest and schema validation.\n2. An official URL, DOI, published checksum or web-visible JSON SHALL NOT by itself count as Atlas evidence, a frozen prediction, WORLD attestation or scientific promotion.\n3. Candidate-native route matching SHALL require exact declared source-owner and/or native-observable semantics; quantity class or lexical similarity alone is insufficient.\n4. Candidate-native artifact acquisition SHALL use the existing `ScientificDataIngestionOwner`; no second downloader/evidence authority is introduced.\n5. A transport or schema failure SHALL be persisted as negative operational knowledge and SHALL NOT falsify the candidate.\n6. Acquisition receipts SHALL be digest-bound and durable in `KnowledgeEvolutionKernel`.\n7. Successful artifact materialization SHALL only permit provider rebinding / later prediction construction. It SHALL NOT create a candidate-specific frozen prediction automatically.\n8. Candidate-native acquisition SHALL NOT create WORLD attestation, U5 PASS or LAW promotion.\n9. For `KATRIN-KNM1-5-OFFICIAL`, the candidate-native route is restricted to explicitly declared KATRIN source owners / endpoint observables and remains blocked while the required KNM1–5 data and input artifacts are absent or invalid.\n10. A neural or numerical emulator output, if introduced in a future release, SHALL be treated as proposal/computation evidence according to its provenance and SHALL NOT bypass prediction freeze, independent WORLD evidence, identifiability, OOD, replication or promotion gates.\n
## 2026-10-09 strict candidate-native evidence contract

1. Candidate-native evidence MUST be bound through the current active `axis -> source owner/scientific coordinate` mapping, not through broad source-owner membership.
2. Owner-name or observable-name overlap alone MUST NOT create a candidate-native route.
3. A remote dataset is prediction-rebinding-ready only if its declared native owners cover the complete candidate context required by the frozen discriminating contract.
4. A nonempty but incomplete active-axis intersection is a partial observable route and MUST NOT be counted as a capable candidate-native provider.
5. Historical transport/acquisition receipts remain append-only when a route interpretation is superseded.
6. Superseding route semantics MUST NOT erase the transport fact, candidate, negative knowledge, or prior passport revisions.
7. Partial native data MUST NOT create a numeric prediction, WORLD attestation, U5 result or scientific promotion.
8. Current KATRIN control: one candidate has an active KATRIN mapping for exactly one of eight axes; the route is partial and therefore not rebinding-ready.

## 2026-10-09 neural-emulator contract

1. Neural-emulator search SHALL use only Atlas-internal state for architecture birth/selection unless an external evidence source is explicitly declared.
2. The frozen winner is the candidate-junction recurrent field `x[t+1]=tanh(0.2*x[t]+D^(-1/2)AD^(-1/2)x[t]+0.45*u)`.
3. Finite thought ticks are execution budget, not an ontological ceiling; the release-selected search point is 3 ticks and the minimum effective path observed in ablation is 2 ticks.
4. Learned junctions and connection births SHALL remain research-local and SHALL be persisted outside the sealed tree in digest-bound state.
5. A neural activation, recalled association or newly born link SHALL NOT count as WORLD evidence, theorem proof, canonical axis, scientific law or promotion receipt.
6. ScientificVerification/Promotion and the existing epistemic lifecycle remain authoritative.
7. Neural state serialization MUST reproduce the same field dynamics for identical base-ledger identity and learned-junction state; current control achieved `max_abs_diff=0.0`.
8. The 2026-10-09 holdout experiment is evidence for internal relational-memory utility only; it is not a claim of biological-brain fidelity, consciousness, AGI or external AI superiority.


## 2026-10-09 neural research-thought generation contract

1. Neural research-thought generation SHALL be subordinate to the existing multidimensional relational neural emulator and `PhiCognitiveCore`; it SHALL NOT create a second scientific authority.
2. A neural thought SHALL be a research-local proposal only. Neural activation, affinity, ranking or recurrence SHALL NOT establish truth, causality, ontology, WORLD evidence, theorem proof, canonical axis or LAW.
3. `NEURAL_ZETA_RELATION_PROPOSAL` SHALL use a neutral `ζ_n` address. It SHALL NOT be promoted to a latent variable merely because activation is high.
4. `NEURAL_THEORY_JUNCTION_PRIORITY` SHALL prioritize an existing open junction question; it SHALL NOT establish that a physical interface exists.
5. `NEURAL_REPRESENTATION_BIRTH_REQUEST` SHALL remain a request until non-renaming ablation, untouched-holdout/goal-closure gain and residual evidence satisfy the existing representation-birth discipline.
6. A finite thought budget SHALL limit only one execution step. `fixed_future_thought_ceiling` remains `None`.
7. Mathematical Invention may structurally lower a neural thought into research-local axes/candidates, but this lowering SHALL NOT count as validation.
8. A scientific transition still requires the existing chain: typed semantics → discriminating observable/prediction → experiment → independent WORLD evidence → revision/identifiability/OOD/replication → promotion.
9. The generative benchmark SHALL hide the bridge candidate during inference and require the proposed mediator to be absent from both visible source theories.
10. Holdout success SHALL demonstrate research-local proposal utility only; it SHALL NOT be reported as autonomous scientific discovery or AGI.

## Neural attention contract (2026-10-09)
1. No manual candidate selection is required for finite attention steps.
2. Window stride 1 retains competing contexts; offset continuation is caller-owned.
3. The entire attention score is an internal proxy, not measured information gain.
4. Provisional junctions are low-weight, external to the sealed release, append-only and noncanonical.
5. `commit=False` must leave external learned state unchanged.
6. Paired plastic/frozen runs use identical windows and base memory and report a separate next-choice-divergence verdict.
7. A new thought or Mathematical Invention structural lowering never satisfies an external evidence obligation.

## Genesis Contextual Transfer: самопроверка области применимости памяти (2026-10-09)

Существующий Neural Emulator расширен до контекстной памяти: объект `ζ`/выражение получает наблюдательную сигнатуру условий, prequential исход после freeze и статус `CONTEXT_SPECIFIC_TRANSFER_SUPPORT`, `OBSERVED_NEGATIVE_TRANSFER`, `CONTEXT_DEPENDENT_POSITIVE_AND_NEGATIVE`, либо `UNRESOLVED_LOCAL_EXPERIENCE`. Отдельный broad-transfer кандидат остаётся гипотезой: ни один конечный набор данных не доказал универсальный закон.

В каждом мире сохраняется независимый поиск по открытому dovetail и конечный равный budget. Обратная связь принимается только как фактический массив наблюдений, связанный с прежним frozen prediction, повтор и противоречие проверяются. Память внешняя к sealed tree; старые 4106 кандидатов не меняются.

В новом синтетическом seed `20270119`: 24 stationary мира pooled RMSE 0.041383 с памятью против 0.129894 без; 16 shifted миров — 0.108709 против 0.187255. Проверка prequential, а не independent WORLD. Положительный эффект не был устойчив в каждом мире, и он не доказывает AGI. Старые отрицательные результаты Genesis не удалены.

API: `get_phi_neural_genesis_knowledge_landscape`, `run_phi_neural_genesis_observation_cycle`, `record_phi_neural_genesis_experiment_outcome`. Контроль: `evaluation.genesis_contextual_transfer_qualification`. Подробный отдельный отчёт: `ATLAS_GENESIS_CONTEXTUAL_TRANSFER_REPORT_2026-10-09.md` (доказательные материалы в отдельном ZIP).


## 2026-10-10 — Scientific experiment: observational birth of executable multi-axis operator

This successor expands the existing Atlas Genesis Neural Emulator (same owner,
no extra classification model or parallel scientific owner). The old Genesis
primitive search, context memory, numerical freeze and Molecular/Physics
research owners are preserved. It adds a supplementary *observational*
mathematical invention route accepting only seen `(observed_X, observed_y)`
and target-free `future_X`, with cryptographic freeze of the executable
operator and research-local append-only memory.

**New operation semantics:** for continuous observed dimensionless coordinates
`a,b`, learned domain-normalized values `u,v`, tensor Chebyshev basis
`T_i(u)*T_j(v)` for positive `i,j` and `i+j <= d`, plus independently fitted
affine carrier. Axis pair, degree `d` and coefficients are chosen using observed
inner validation only, with finite per-call search budget. A user can increase
per-call computation: the example's order 6 is not a global ontology or axis
ceiling. A binary constructor is currently implemented; generalized arity is
still an open obligation.

**Conservative birth criterion:** compare against the *complete old Genesis
proposal list* on the same observed inner validation partition. When the old
representation suffices, do not replace it. A marginal validation win alone
cannot make the operation a verified scientific law. The later unseen samples
are used only for evaluation after the frozen prediction vector exists.

**Current preregistered-style synthetic evaluation:** 3 independently generated
world families, 8 seeds per family (24 independent sample sets). On nonseparable
bivariate interactions, old Genesis pooled test RMSE =
`0.158064168`, born operator = `0.009597923` (8/8 wins). Bootstrap 95% interval
for mean paired MSE advantage across the eight worlds:
`[0.023981288, 0.025873098]`. In the rational-interaction and additive-null
negative controls the extension deferred to Genesis 8/8 + 8/8, yielding
identical original test predictions. The bootstrap interval is conditional on
these synthetic families and is not a physics discovery.

**Existing-method retention:** AST comparison against exact previous sealed
source verifies 16/16 previously defined Genesis methods unchanged; only the
component capability contract was extended. API exposes one additional
mutation route, `run_phi_neural_genesis_operator_invention`; existing APIs
remain callable. New evaluator in `evaluation/` only; main `tests/`, `data/`,
frontier and `KnowledgeEvolution` remain byte-for-byte as in the source ZIP.

**Boundary:** this is a learned empirical operator absent from the Atlas named
`FunctionLanguageBirth` catalog, *not* an original theorem or fundamentally
new mathematical primitive: Chebyshev polynomials and their compositions are
established mathematics. No independent WORLD attestation, blind physical
confirmation, global representation birth or universal mathematical language
claim. Model is explicitly invalid outside its measured coordinate domain.


### F9 — Явный математический договор об арности и семантике

Код: `source/lawspace/cognitive_genesis.py`, `source/lawspace/mathematical_invention.py` (`OperatorLanguageBirthEngine`), `source/lawspace/cognitive_neural_emulator.py`, `source/lawspace/api.py`. **Новое ядро не создавалось:** действующие Genesis, Neural Emulator и Mathematical Invention совместно производят типизированную вычислимую семантику и записывают результаты в существующую внешнюю память. Нейронное поле выбирает исследовательский приоритет; многомерное пространство численно вычисляет. Стандартный F8 AST-маршрут сохранён. Опыт `GENESIS_SEMANTIC_TRANSFER_EXPERIMENT_RECEIPT.json`; воспроизведение через существующий `evaluation/genesis_neurostructural_birth_experiment.py --semantic-transfer`. Полная математическая модель, ограничения, формулы проверки и дальнейшая работа — `MATHEMATICAL_BOOK.md`, раздел F9. **Не заявлены:** формальная новизна мировой математики, физический закон, AGI, независимая WORLD-верификация.


## F11: контракт динамической программной семантики (2026-10-11)

Расширение прежнего `OperatorLanguageBirthEngine`: `compile_observational_program` (типизированная проверка конкретной *созданной из наблюдений* условной программы) и `execute_observational_program` (чистое вычисление по явным координатам). Семантика: `AFFINE(coefficients)` или `CONDITIONAL(normal, threshold, when_leq, when_gt)`, рекурсивно; скалярное действительное возвращаемое значение; произвольная конечная входная арность, бюджеты безопасности 127 узлов/32 уровня; фиксированные нормировочные центры/радиусы, валидированный гиперпрямоугольник; точные идентификаторы осей; digest и компиляция при каждом импорте. Никакого исполнения произвольного кода из памяти, никаких внешних LLM или нейронных весов при расчёте. Genesis рождает программу по остаткам ошибок и сохраняет `atlas-genesis-observed-computation-rule/v1` в старой общей памяти; F8/F9/F10 операторы сохраняют схемы и поведение. Изменённый закон нового мира даёт отрицательное свидетельство, а не автоматическое изменение истины. Это **синтез известного класса условных программ**, не заявка на новую математическую операцию человечества. Полные математические определения, алгоритм, тесты и доказательная граница — `MATHEMATICAL_BOOK.md`, раздел F11.


## F12. Типизированная динамическая семантика

Старый Mathematical Invention выполняет `r_t=b+a·z_t+Σ_j φ_j r_{t-j}+Σ_{j,i} θ_{ji}z_{t-j,i}+Σ_(j,i∈C) γ_{ji}r_{t-j}z_{t,i}` и сдвиг памяти длины `p`. `p` и `C` выбираются из наблюдений, но сами конечные задержки, матричная регрессия и умножение — известная математика. Полное определение, ввод нормировки, арифметика состояний, временная проверка, выборка в трёх хронологических блоках, ограничения применимости и отрицательные опыты — `MATHEMATICAL_BOOK.md`, § F12. Веса нейронов не являются частью формальной семантики и не требуются для её исполнения. Типы включают идентичности осей, единицы измерения и шаг времени; без явного контракта перевода единиц междоменные физические утверждения запрещены.


### F13 — Проверяемое право на новую физическую теорию

F13 продолжает F12: научная память хранит digest-bound оператор перехода из математического пространства; сформированное на 700 точках DLR предсказание замораживается до просмотра 300 удержанных ответов, после чего добавляется подписанный исход. Упоминание фотонной памяти здесь — структурная аналогия, не перенос закона между науками. Перед принятием закона нужны действительно независимые устройства, реальные входы и калибровка, альтернативные модели, статистически корректная проверка, воспроизводимая внешняя аттестация.

## F14 — контракт внешнего светового воздействия и памяти

Новый доменный владелец не создаётся: владение парсингом, SHA256/MD5 и безопасной проверкой остаётся в `ScientificDataIngestionOwner`. Исполняемая семантика прежнего `OperatorLanguageBirthEngine` имеет тип `(S_k,u_k)->(S_{k+1},J_hat_k)`; состояние описано в §F14 математической книги. Разделение во времени **280 train / 120 retrospective heldout**; сохраняются выбор модели, semantic snapshot и frozen prediction до численного сравнения с удержанными откликами. Истинные токи удержанного участка не используются для оптимизации, но исходный ZIP опубликован полностью — независимой слепой внешней аттестации нет. Минимальные негативные контроли: отсутствие архива, MD5 mismatch, отсутствие measured/input пары, source-time mismatch, замена simulated вместо measured. Принятие нового физического закона без независимого мира и подтверждённых единиц запрещено.


## F15: подлинный ErMnO₃ / измеренный фотоотклик (12.10.2026)

Проверен и включён **неизменённый** авторский `fig4.zip` (Zenodo DOI 10.5281/zenodo.21453837; MD5 `cc15c35abf48d17f7f7be2b6a8368969`; SHA-256 `f7a2b8e7cc776760ba71ddf6882dcea2250fd50b98aebd3dd0133ea2989bfa60`). 400 заданных импульсов + 23 000 физических измерений в A; simulated CSV не используется.

Уточнение F14: активный участок начинается примерно при 50 s (привязка из train), а опубликованное в статье медленное смещение `a+b√(t−t₀)` оценивается исключительно по первым 280 импульсам. После коррекции Genesis выбрал математический динамический оператор p=5 с одной нелинейной связью. Его полная семантика и замороженные 120 рекурсивных прогнозов записаны в прежний единый отчёт `reports/ATLAS_FERROELECTRIC_400_PULSE_CURRENT.json`, семантика восстановлена в холодном Genesis (0 neural nodes/junctions). На последних 120 сигналах MSE (μA²): Atlas 1.205835752e−6, affine 5.547616966e−6, AR1 2.754192658e−6, input+drift 4.990159471e−6. Результат чтения предыдущего импульса лишь 37.5% против 27.5% без резервуара; опубликованные ~93% не воспроизведены при этой хронологии.

**Обязательная граница:** первая проверка без вычитания дрейфа дала REJECTED_NO_DYNAMIC_LAW_FOUND и точность 24.17%. Более успешный F15 — ПОСТФАКТУМ доработанный метод с повторным использованием holdout, а не независимый blind. Никакого нового физического закона, причинной идентификации и независимой WORLD-аттестации не заявляется. Код модернизирован в существующем исполнителе/ScientificDataIngestionOwner/Genesis; новые ядра не созданы. Полный математический вывод, provenance и ограничения: MATHEMATICAL_BOOK.md §F15. Для точного авторского архива запуск прежний: `PYTHONPATH=. python -B evaluation/genesis_neurostructural_birth_experiment.py --ferroelectric-400`; ручных файлов привязки не требуется.

## F16 — Universal research reintegration contract

Existing owners retained and linked: authoritative ingest (MD5/SHA256), causal axis construction from *past/current input only*, recurrent neural graph prioritization with one-axis matched ablation, `AxisModelingOwner` provisional/nonpromotion semantics, persistent Cognitive episode, existing Genesis + Mathematical Invention executable finite-delay semantics, cold mathematical recall without neural weights, multi-channel physical time-node dynamics, and external mutable state. F16 requires `baseline_training_pulses=200` for its 200→280 retrospective continuation; F15 retains its original 280 default. Rejected research-axis candidates **may not** be executed as admitted axes. A rejected new dynamic proposal never erases previously committed operators. Reference §F16 of the existing full mathematical book.


## F17 — Contract of universal observational execution

Typed measured vectors (named axes, SI/declared units, monotone aligned timestamps) and provenance are inputs. The research owner may invent research-local derived axes but only owner-qualified provisional semantics enter numeric lowering. The existing mathematical engine freezes at least affine/persistence and, when admitted, a dynamic alternative BEFORE future responses. Digest-bound KnowledgeEvolution contains FROZEN and subsequent REVISED receipts. All scientific promotion and WORLD attribution remain false; no implicit time resampling; restored mathematical semantics must execute with zero neural graph state. Details and complete equations: `MATHEMATICAL_BOOK.md` §F17.


## F18. Семантический контракт отношений

- При `FROZEN` требуется только прошлая измеренная история и объявленные будущие входы. Подмена будущего измеренного ответа запрещена.
- `EVENT_INDEXED` означает **дискретное преобразование между событиями** и отдельную измеренную `atlas:event_elapsed` в объявленной единице времени, а не восстановление физического ОДУ.
- `atlas-frozen-coordinate-computation/v1` связывает digest, имена и единицы входных осей, типы породившихся координат, их параметры, коэффициенты и первоначальные диапазоны измерений. Имплементация `OperatorLanguageBirthEngine.execute_frozen_coordinate_model` не читает нейронные связи.
- Композиция `POINTWISE_PRODUCT`, `CAUSAL_LAG`, `CAUSAL_DECAY`, `TRAIN_GAUSSIAN` — математически известные операции; рождение их экземпляра не является доказательством новой математической операции в истории науки.
- Исторический оператор может выступать новым frozen прогнозом только при согласованных именах, единицах, типе выхода и пределах применимости; коэффициенты не обновляются по целевому миру.
- Результаты `REVISED` — научное свидетельство об ошибке прогноза; не автоматическая WORLD-аттестация, не причинная промоция, не AGI.


## F19 — typed relation graph / explicit semantic binding / contradiction protocol

Supported research-local graph `atlas-research-typed-relation-graph/v1` is digest-bound and append-only within existing FROZEN episodes. Measurement-provided IDs define only **provisional** candidate identity; mappings must be bijective, units identical and frozen applicability bounds respected. Source digest, operator, coefficients and causal input history are never refit. A REVISED transfer contradiction is evidence about the specific tested operator, not evidence for a global no-go law. Existing F11 conditional rule birth may be activated ONLY in a later compatible episode, using exclusively its train and `CHRONOLOGICAL` forward-only folds. Independent WORLD claims, automatic scientific promotion and mathematically globally novel operations remain false. Full derivation: `MATHEMATICAL_BOOK.md`, §F19.

### F20. Physical-transfer semantic admissibility
Frozen computational truth is distinct from physical-world evidence. Physical transfer review requires intact model/freeze digests, exact measurement quantities and units, frozen applicability envelope and authenticated real target data. A controlled synthetic source does not, by metadata declaration, establish a physical law. Lack of measured bytes returns BLOCKED not PASS, with no future response inspected, no coefficient refit and no WORLD promotion.


## F21 — continuation contract

`REVISED` с ошибкой frozen модели обязан выполнить доступный исследовательский шаг на старом `raw_training_channels`; запрещено использовать `measured_responses` для нового fitting, отображать найденную координату как установленную причину или переобучать старую frozen семантику. REVISED receipt и вложенная executable программа должны иметь проверяемые digests. Следующая FROZEN мировая проверка исполняет только совместимую сохранённую семантику без изменения коэффициентов. Неуспех модели не закрывает исследование других осей.


### F21 Continual Frontier — точная семантика

Новая фаза `CONTINUED` прежнего observational cycle: immutable `FROZEN` + immutable `REVISED` → train-only bounded continuation with sequential `continuation_round` and `previous_continuation_digest` → preserved KnowledgeEvolution. Candidate MSE gains computed against the FULL frozen incumbent, with every prior born expression included; forward fits trained only on earlier prefixes. A candidate that loses to incumbent is retained as negative research evidence, never silently promoted or substituted. Theoretical operator grammar still includes known causal delay, decay, typed pointwise product and train-parameterized Gaussian only; global novelty/independent WORLD attestation are false.


### F21 Observational Residual Operator

Contract: a typed, dimensionless `OBSERVED_RESIDUAL_INTERPOLANT` is frozen as monotonically ordered support knots and values. All parameters are inferred from source-world training prefixes independently per chronological fold and validated against the full incumbent. Cold execution uses only the frozen mathematical semantics, exact source-axis unit identity and the pre-existing applicability envelope. These operations are known mathematical interpolation, not a novel primitive of mathematics.


### F21.7 Startup diagnostics
The typed `atlas-startup-self-diagnostic/v1` is `PASS_STARTUP_HEALTH` iff essential module import, required public registrations, runtime policy integrity, and minimal release-contract presence all pass. It is diagnostic only, never a scientific promotion proof. Full qualification and seal remain separate.


## F22 — Контракт исследовательской применимости нейронных гипотез

Нейронная ассоциация не является физической истиной. Перед приоритетом новой координаты вычисляется хронологическое улучшение относительно полного действующего набора координат, не только по исходному одномерному контролю. Если будущий режим не идентифицируем, необходимо сохранить конкурирующие замороженные модели и получить различающее измерение; коэффициенты этих моделей не должны переобучаться на префиксе. Правило выбора и отрицательные результаты digest-bound. Непроверенные альтернативы сохраняются.

## F22.33 finite trajectory versus theorem proof contract

Every trajectory receipt MUST identify its finite polynomial ODE, exact symbolic balances, numeric solver and tolerances, initial state, time window and numerical residual. A nonzero integral of `B1` is evidence on the supplied trajectory only. A cubic coefficient bound derived term-by-term is mathematically exact inside its finite positive quadratic chart but does NOT imply truncation-uniform control. Historical hypotheses and unexecuted Fourier births remain persistent even if numerical investigation does not find a cancellation. Promotion to a claim about unbounded Fourier resolution or the original PDE requires a separate mathematical estimate and verified limiting argument; neither is presumed from numerical closeness between two truncations.


### F22.33: метрическая тензорная оценка, строгая граница доказательства

Для однородного кубического `B` и точно подтверждённых диагональных положительных `Q0,Q2`, `derive_minimal_metric_cubic_lift` доказывает `|B| <= C_metric sqrt(Q0) Q2` по коэффициентосохраняющему минимально-нормовому упорядоченному тензорному подъёму. Доказательство относится к текущей конечномерной модели. Флаг `global_best_constant_established=false` означает: минимальность в классе подъёмов НЕ есть минимальность всей операторной нормы на состояниях. `uniform_over_growing_model_dimension_established=false` запрещает глобальную PDE-промоцию даже при численном насыщении константы в конечной серии моделей. Неоднородный либо некубический `B`, неположительные метрики и недиссипативная энергия не получают этого сертификата. Старые линейные, нейронные, инструментальные и формальные владельцы остаются доступны через прежние интерфейсы; новый вычислительный алгоритм не размещается внутри Owner.

## Projective cubic norm and continuum scaling — F22.33 (2026-10-19)

A homogeneous finite cubic `B(x)` and two strictly positive diagonal quadratics `Q0,Q2` admit an exact projective stationarity system. Every rational nonzero witness certifies a lower bound for the optimal ratio `abs(B)/(sqrt(Q0)*Q2)`, while the pre-existing minimal metric tensor lift is a certified upper bound. A numerical stationary vector does **not** certify a global maximizer. The new generic spatial-density homogeneity calculator computes a conditional dilation exponent; it **does not** by itself attest a smooth compact PDE witness, spectral limit, or 3D Navier–Stokes regularity. Open mathematical obligations and prior candidate statuses remain intact. Simultaneous polynomial Fourier chart dimension is at most 12; 846 historical research axes have not all been physically bound or jointly evaluated. Full historical release qualification remains incomplete.


### F22.33 joint-axis/scaling and sparse cubic certificates (2026-10-19)
`derive_sparse_cubic_components` certificates are exact ONLY for homogeneous real cubics, positive diagonal quadratic forms and disjoint variable-support hypergraph components. `C_star(full)=max C_star(block)` is proved under these assumptions; numeric BFGS witnesses remain lower bounds only. `derive_homogeneous_axis_relation_space` outputs necessary scaling equalities; its nonnegative-exponent range is NOT an analytic norm inequality. Historical research-local semantic axes (846) are inspected without being relabeled physical numerical variables. No uniform Galerkin-to-PDE estimate, no global regularity, no neural proof certification.


### F22.33 Analytic Closure: границы доказательств (19.10.2026)

`derive_graded_interpolation_closure` вправе объявить только точную оценку однородного кубического остатка **в конечной положительной диагональной диссипативной модели**, после проверки тождества Q0_dot=-2Q1 и всех коэффициентов. `derive_power_dissipation_comparison` выполняет точную алгебру Young, условную по отношению к заявленной аналитической предпосылке. Доказательств универсального PDE-неравенства и продолжения на большие данные он не содержит. Численно наблюдаемый chi(t) и интеграл chi_positive^4*Q1^2 НЕ устанавливают регулярность для всех решений, и не доказывают uniform-in-N. Старые смысловые 846 осей не превращаются автоматически в физические измерения. Статусы утверждений, sealed кандидатов и границы аттестации остаются прежними.

## F22.33 addendum: normalized transport research claims (2026-10-19)

The existing `research --model-json` now supports `phase_transport_research`
(exact finite polynomial Lie chain rule) and `spacetime_scaling_research`
(general typed monomial dilation). The certificate proves a chain-rule identity on
the positive quadratic chart, NOT a global PDE estimate. The numerical
integrated `chi_+^4 Q1^2` observable is never a theorem; the critical
scaling exponent is necessary structural information only. Old proof obligations,
model interfaces, historical candidate seals and mathematical chapters persist.
If a source expression has no typed analytic semantics it must remain a semantic
research axis and must never be inserted as a numerical Fourier coordinate.


### F22.33 vortex-triad geometry claim boundary, 2026-10-19

Certified in exact finite solenoidal Fourier charts: curl/mean-zero Biot–Savart relation, direct sparse triad reconstruction of the graded cubic transfer `B1`, and positive Fourier-Plancherel quadratic norm of `omega × ∂ω` (quartic in amplitudes). Numerically observed only: time series for 12- and 11-coordinate Galerkin ODEs. No theorem that weighted directional variation controls unweighted spatial pointwise coherence, no scale-uniform positive-transfer bound, no infinite-dimensional PDE regularization. The scientific claims, real-space hypotheses, boundary conditions, normalization and all mathematical obligations remain explicitly documented in the existing `MATHEMATICAL_BOOK.md`.

### F22.33 — joint nonlinear vorticity-direction Lie transport (19 October 2026)

`FunctionalEstimateCalculus.derive_joint_vorticity_direction_transport` is a **finite Fourier-Galerkin algebraic and sampled-trajectory certificate**, not a PDE regularity theorem. Inputs: exact solenoidal real Fourier basis, exact polynomial Galerkin vector field with homogeneous linear/quadratic components, exact graded quadratic observables, and separately labeled numerical trajectories. Exact relations: `J=sum_j ||omega cross partial_j omega||²`, `Lie_F J=2 Re sum conj(W) Lie_F W`, quartic/even viscous vs quintic/odd nonlinear decomposition, sextic/even `K=||Lie_N W||²`, signed `rho=Re<W,Lie_N W>/sqrt(JK)` and `abs(Lie_N J)<=2 sqrt(JK)`. A parity-paired **exact rational** witness demonstrates the insufficiency of the even set `(Q0,Q1,Q2,J)` to *determine the sign* of cubic `B1`; it does NOT disprove bounds for `B1+`. Unresolved: control `K` from initial energy without circular use of stronger norms, sign-sensitive relation to `B1+`, uniform-in-N estimates, infinite-dimensional limit, true vorticity-direction coherence, and 3D PDE global regularity. All failed or open obligations retain provenance. All mathematical laws and numeric observations remain epistemically distinct.

**Cross-domain contract:** `ScientificResearchCycleOwner.research_universal_dynamics_cycle` must accept plain `polynomial_flow` with explicit `specification.coordinates` even when there are no Fourier `model_certificates`. Absence of a Fourier certificate may not crash, activate a Fourier-only proof, or prevent semantic archive/neural attention; read-only use may not mutate candidate memory. Verified on an existing chemical kinetics scenario after correcting a pre-existing empty-list indexing bug.

### F22.33 universal formal-goal and semantic-birth qualification (2026-10-19)

The internal proof kernel now distinguishes `LEMMA_VERIFIED` from `THEOREM_GOAL_BOUND`. An exact positive theorem receipt requires an explicit public exact symbolic identity or supported conjunction, matched **side by side** to a verifiable declared conclusion and each checked lemma statement. If the displayed theorem is a prose claim, a different true identity, an unverified conjunction, or a quantified PDE assertion without a typed formal proof term, return `GOAL_BINDING_UNRESOLVED`, `verified=false` and a visible proof obligation. Internal exact verification remains relative to assumptions, not equivalent to kernel replay.

An exact born first-integral result consists of: finite polynomial flow, bounded monomial basis, rational Lie-coefficient matrix, rational kernel vector, normalized executable observable, an independently recomputed exact zero-Lie certificate, and explicit validity bounds. Its detection is NOT a certificate of arbitrary mathematical-language creation or a global PDE theorem. Historical candidates must remain addressable; the neural controller must not be credited for invariants computed prior to its activation.


### Дополнение: предварительная навигация научных действий F22.33

Рекуррентный нейронный орган упорядочивает допустимые действия, но не утверждает истинность математической гипотезы. Каждый найденный первый интеграл требует проверенного точного тождества `L_F I = 0` в исходном рациональном полиномиальном поле. Отрицательный вывод имеет силу только внутри **фактически вычисленного** пространства `V_d`; действия, не помещённые в текущий бюджет, остаются открытыми. Результат структурной эвристики, нейронного ранжирования или затраты вычислений нельзя выдавать за доказательство автономного открытия новой грамматики или глобальной теоремы. Оба маршрута должны получать одинаковые входные данные и одинаковые доступные лимиты с отчётом о фактически затраченном бюджете. Полная историческая регрессия остаётся незавершённой.


### F22.33: удостоверение опыта математических действий

Происхождение результата определяет точный `TypedObservableEvolutionCalculus`: любой записываемый в нейронную память исход повторно вычисляется из замороженного векторного поля. Проверяется дигест исходных уравнений и соответствие полученного математического сертификата фактическому исследовательскому действию. Результаты хранятся в существующем внешнем `action_feedback_events` с типом `EXACT_POLYNOMIAL_LIE_ACTION`; они не могут использоваться как внешнее экспериментальное свидетельство `Resident`. Свидетельство степени `d` допускает математический вывод о достаточности поиска до степени `d`, но этот вывод отмечается отдельно от действительно исполнявшегося действия. Перенос ограничен доказанными семантическими областями. Ни нейронная активация, ни синтетическое обучение не удостоверяют новый закон природы, глобальную PDE-теорему или создание произвольного математического языка. Сравнение по 15 отложенным полям и полный вывод приведены в `MATHEMATICAL_BOOK.md`. Полная историческая регрессия не завершена.

Точное отсутствие инварианта формирует отрицательную исследовательскую связь (знаковую, ограниченную весом); оно не считается доказательством об иных уравнениях. Степень и область применения записываются в опытном журнале.


### F22.33 — семантическое рождение оператора из точного математического препятствия

Если в исследованном полиномиальном пространстве нет неконстантного интеграла, допускается вывести рациональное наблюдаемое из точного ядра отношений кофакторов. Сертификат рождения обязан содержать исходное поле, digest полиномиальной неудачи, кофакторные равенства, нулевую производную нового наблюдаемого и исключённые нули знаменателя. Результат удостоверен только на указанной области. Домен, новые независимые эксперименты и бесконечномерный перенос остаются открытыми обязательствами. Нейронный исход нельзя принимать без независимого пересчёта через математическое ядро. Нельзя рекламировать выполнение конечномерного доказательства как решение Навье—Стокса или как универсальное свободное изобретение математического языка.

### F22.33 — Requirement-grounded transport operator contract (2026-10-19)

An operator produced after exact polynomial obstruction must (i) bind its vector field and failed search by intact digests, (ii) retain the derived transport equation, (iii) prove the primitive derivative equals that requirement, (iv) independently prove the Lie derivative of the final expression is zero, (v) declare the real chart/domain restrictions, and (vi) keep continuum/global-PDE transfer as an UNRESOLVED obligation. A passed local transport identity cannot be promoted to a theorem about the full flow, a global physical law or regularity of Navier–Stokes. Failed integration must remain an OPEN object, never a negative proof of existence. Proven rational semantics, proven chart-restricted nonalgebraic semantics, and semantically unexecuted candidates must retain distinct kinds in the shared mathematical graph. A recurrent neural memory episode requires exact independent replay and is not itself proof of mathematical novelty.

### F22.33 exact operator birth and finite-resolution transfer (2026-10-19)

A born integrating-factor observable is certified only if: the polynomial source-flow parser succeeds; a previous finite Lie-kernel obstruction is digest-bound; the linear-fiber coefficients arise from that source field; required antiderivatives are explicit and independently differentiable; the resulting Lie derivative vanishes exactly; the real domain chart and excluded zeros are recorded. No arbitrary-grammar invention claim follows from this.

For nested models, an invariant of the smaller Galerkin projection is **not** promoted by default. The enlarged Lie derivative, its restriction to newborn-coordinate zero and its second derivative along the enlarged flow are required transfer evidence. A nonzero obstruction is an open interscale mathematics problem, not a global PDE counterexample. Even a zero finite transfer does not prove an estimate uniform in the projection dimension.

Neural prioritization is not proof. Matched-budget blinded controls must distinguish influence on action order from verified gain in mathematical results. Training and holdout experiences stay outside canonical scientific memory. The formal theorem statement must remain bound to the proven conclusion; unrelated verified lemmas do not suffice.

### F22.33 exact inter-resolution compensator proof contract (2026-10-20)

`EXACT_FINITE_RESOLUTION_COMPENSATOR_VERIFIED` requires a rational first integral `I=N/D` of the supplied source flow, a polynomial denominator correction `P` that vanishes on the old-model embedding, independently verified polynomial Lie-derivative identity for `N/(D+P)`, and a declared `D+P != 0` chart. A rank-obstruction status is valid **only** in the reported polynomial-denominator lift degree and coordinate chart. In particular `rank(A)<rank([A|b])` is not a theorem about all possible mathematics, PDE regularity, or a uniform-in-resolution estimate. The original goal-bound formal verifier remains authoritative; a derived compensator is never silently promoted to a global PDE theorem. Failed representations and all their proof obligations remain in the same historical research frontier and memory.


### Executable research continuation — F22.33 (20.10.2026)

Only exact Lie derivative or nonzero Fourier residue with source proof gap can authorize executable continuation. Each follow-up is re-run via the original mathematical executor, and the Owner verifies its exact evidence was materialized before counting execution. At epoch exhaustion all open obligations, unexecuted mathematical actions and proof statuses remain unresolved. Semantic axes lacking observable maps are context only. No global Navier–Stokes regularity, dimension-free estimate, or neural causal superiority is asserted. Existing one-epoch public contracts remain supported.


### SC13: Joint unknown IID residual function
A fourth research epoch must use four disjoint predeclared holdout groups. A bivariate residual surface is born from reference training observations only, with explicit finite RBF centers, ordinates, bandwidths, predecessor digests and physical meaning OPEN. A nonzero numerical mixed difference certifies model-level nonadditivity on the witnessed quartet, NOT world causality or universal physical symmetry. Previous candidates are retained. No retained holdout response can select or fit the new operator.

### Exact operator relation calculus contract

The v2 certificate must preserve the frozen model, sparse rational basis, seed relations, all processed ordered pairs, remaining fair frontier, and canonical free-algebra provenance. `TWO_SIDED_IDEAL_GENERATORS_COMPLETE` requires associative closure, an exhausted pair queue and exact independent basis replay; all other cases have only verified finite relations. The unit is explicit. Normal-form certificates bind original finite words and coefficients, the exact source model and presentation, and the independently replayed operator image. Catalog source and transport verification must precede composition. Scientific promotion, WORLD scope, and unresolved PDE bounds are not implied. The existing journal retains source identities, provenance, open obligations and native computation receipts; unknown or unsupported carrier types may not be rejected as false. Schema v1 remains verifiable. Malformed input must not yield a verified result.


### Recursive structural carrier and observation exclusion
`operator_catalog.scope=recursive` (also included in `all`) admits nonempty verified closed structural tables; exact matrix action and source transport must replay. Equality of ordered structure tables is a scheduling key, not an isomorphism theorem. Open algebras retain their original continuation obligations. The optional `observation_boxes` keyword in `verify_exact_symbolic_laws` replays the original proof and evaluates all exact rational relations over closed rational boxes. `EXCLUDED_BY_BOX` is conditional exclusion; `NOT_REFUTED_BY_BOX` does not certify joint feasibility or world attestation. No measurement fit or new promotion gate.

## Open axis and structural hypothesis contract
- Stable append-only axis addresses; retain open obligation and family frontiers, and store continuation cursors. No eight-axis candidate cap or 64-row frontier truncation in the revised autonomous birth route.
- `search_atlas_law_space` and its compatibility adapter accept finite `hypothesis_budget` and `hypothesis_cursor`; exact structural candidates are generated independently of observation values. `search_shell` addresses the structural batch when no explicit cursor is provided. No coefficient fit or selected observational law.
- `run_autonomous_research` with `dynamics_specification.kind=exact_observation_hypotheses` uses the existing common portfolio; with explicit governing model it can prove stored polynomial hypotheses conditionally. Unknowns persist. Independent world and priority obligations remain open. No generic idempotency key is accepted for this new cursor transaction; use expected state digest for concurrency.
- The diagnostic `DISCOVERY_OPEN_AXIS_SPACE` checks width, preservation, observation independence, conditional proof and restart, and high-dimensional/high-order operators. It is not a certificate of complete universal grammar or all legacy empirical routes.

### Open typed expression extension (2026-11-26)
`LawSpaceAPI.search_atlas_law_space` and its compatibility alias accept `expression_cursor` in addition to the existing polynomial cursor; `run_autonomous_research(kind=exact_observation_hypotheses)` owns both persistent cursors. `differential_model={evolution, initial_state?}` selects exact invariant-graph proof of the expression tranche; it is mutually exclusive with the existing `governing_model` ideal proof. Model evolution must be polynomial with rational coefficients on the complete graph carrier. Graph certificates require exact tangency and, when supplied, exact initial compatibility and admissible domain. Point checks never attest WORLD. Proven graph sources are replayed and scheduled FIFO in the same portfolio for further expression compositions and guarded derivative/integral identities. There is no fixed expression depth or address ceiling in this grammar; neither universal grammar completeness nor all implicit/transcendental model solvers are claimed. `DISCOVERY_OPEN_EXPRESSION_SPACE` is part of existing unified qualification, not a separate release gate.

### Recursive verified law → operator → axis → law
The existing autonomous API kind `exact_recursive_law_cycle` processes a persistent fair queue of replayed expression graph sources, uses the existing exact operator algebra owner and formal verifier, evaluates a normal-form operator on an unbounded addressed monomial sequence, and admits a typed conservative graph lift with replayed tangency proof. New proved graphs become eligible sources without a manually supplied candidate ID. Every scientific source retains its premise/model, domains and proof obligations. Resource tranches are finite but impose no fixed scientific ceiling in this route. Ambient operator identities descend to invariant graphs, not conversely. A lifted coordinate is a definition and a conditional theorem, not new physical evidence. Unsupported representations and non-identified physical interfaces remain OPEN; do not promote them. No universal absence of ceilings in legacy empirical routines is certified.


### Recursive causal primitive, exact graph morphism and history algebra
`exact_recursive_law_cycle` additionally enumerates each proper observed-coordinate subset and nonnegative memory order on the replayed polynomial graph carrier, with a persisted per-source address. `IntegralOperatorRepresentationBirthEngine.exact_history_primitive` emits an exact finite polynomial telescoping certificate and either an analytic Volterra realization (both observed and hidden fields affine in hidden coordinates, with polynomial observed-coordinate coefficients) or an explicit open analytic obligation. The formal prefix does not assert series convergence. For variable hidden matrix the analytic propagator is chronological, not a commuting exponential. The complete receipt is reconstructed on replay. Each dimensionally consistent nonconstant memory coefficient has an exact graph lift; the existing formal checker independently verifies its field identity and the polynomial invariant-graph embedding. The same portfolio retains these maps. A persistent fair ordered-pair and permutation cursor composes verified native maps; all identities must replay before admission. An algebraic map is not evidence of physical identity. Analytic realization coefficient matrices are replayed, transported and scheduled by the existing `exact_operator_algebra` catalog (`scope=history`, also `all`/`portfolio`), automatically advanced in the recursive cycle after the primitive/map commit. Neither the analytic realization nor the new algebra is a unique law inferred from observations. No fixed scientific dimension, projection-address, memory-order, pair-address or exact morphism degree ceiling is imposed in these implemented routes. Other representation classes, historical empirical routes, and independent world applicability remain unqualified. See the mathematical book for exact formulas, proof and boundaries.



### Global physical-axis research contract (2026-11-26)

`LawSpaceAPI.run_autonomous_open_frontier_cycle(action_budget=1, axis_space_budget=8, axis_expression_budget=16, axis_traversal_budget=1)` uses the resident generator, research owner and common portfolio. Positive budgets are finite tranches. `axis_space_budget=0` preserves the older API behavior. The original canonical axes, signed 4,106-candidate ledger and historical scientific journal are not edited. Context axes and registered quantity kinds are distinct; direct quantity subsets do not identify physical objects. Exact dimension-nullspace certificates, scoped hypotheses, guarded source-law elimination, separate exact replay and residual-axis definition are persisted. Breadth, quantity and FIFO depth cursors are retained; no fixed scientific order is imposed. Unproven candidates and missing projections remain OPEN. Only the existing declared aeronautic chart is integrated for automatic rational source composition in this stage. General cross-chart morphisms, global canonical registration of born axes, independent observations and full historical regression remain obligations. No fitted law, scientific promotion, or external confirmation is asserted.

### Initial multi-Pi coverage and external scope checks
`axis_multi_pi_coverage=True` selects unvisited registered multi-Pi sources for an initial tranche using the same dimensional/expression owner and CAS journal. Each enters the persisted FIFO depth queue. This is not closure or exhaustive formula search; source-law junctions are deferred to ordinary research turns. The native MCP frontier tool forwards the same budgets and coverage flag. Supplied physical observation boxes may be evaluated by `verify_exact_symbolic_laws` and stored as native research candidates with explicit provenance, premises and open world obligations. The existing memory probe replays such stored `physical_observation_experiment` records against the original proof and rational intervals. A caller-provided interval is not independently attested; exclusion is conditional on the enclosure and does not prove global falsity of the source model.

### Exact axis research boundary (2026-11-26)
Scientific `run_axis_modeling`, `discover_phi_matched_axis_response`, dynamic
expansion via those inputs, and the optional typed-dynamics evidence route
use exact structural hypotheses with supplied SI descriptors, not fitted
coefficients or numerical error rankings. A fitted historical diagnostic
must not be treated as a proof or a canonical-axis admission by these routes.
Scalar Pi charts have a persistent open rational-polynomial search; U2 call
budgets are positive finite integers without a fixed scientific maximum.

### Open unknown/evidence continuation contract

Unknown, not-yet-tested, scope-unresolved and locally excluded hypotheses remain stored, without promotion or global refutation. Scoped equivalence indexes native objects without changing their IDs or discarding guards or contexts. The global physical search schedules evidence revisits in a persistent fair queue, verifies source receipts and creates exact residual definitions with open missing-axis/measurement-binding obligations. Only typed residuals enter the existing structural expression grammar; observations cannot supply coefficients. No claim of exhaustive equivalence, universal no-fit coverage or independent physical novelty is made by this contract.

## Обязательный запрет внешнего математического вывода (Stage 63)

Научное обнаружение выполняется только существующими математическими органами Atlas. Внешний исследователь формулирует задачу, передаёт исходные данные, аксиомы и определения, независимо проверяет нативный результат. Внешний вывод решения, подгонка, хардкод и подача готового целевого ответа вместо обнаружения запрещены. Целостность хеша или проверка готового утверждения не доказывают нативное обнаружение. Независимый вывод требует воспроизводимого паспорта с исходным пространством, параметрами, органом, методом, адресом результата и сертификатом. Отсутствие паспорта оставляет научное обязательство открытым; прежние внешние результаты сохраняются как исторические материалы, не как нативные открытия. Идентификатор профиля MATH_ONLY_EXTERNAL_CHATGPT сохранён для совместимости; внешний слой не является математическим решателем. Операционные временные файлы и диагностические журналы не входят в выпуск, научная история и сертификаты сохраняются. Полная спецификация и границы текущей реализации — глава 63 единой математической книги.


## Обязательный глубокий нативный поиск (Stage 74)

Глубина исследования, число осей, арность, конечный порядок и число конечных композиций не ограничиваются научным потолком. Бюджет одной порции — только ресурсный предел. Используются совместно справедливый адресный обход слов и осей, углубление порядка, возврат исходных доказательных обязательств, типизированные исполнения и независимое воспроизведение. После локального успеха альтернативные содержательные ветви сохраняются и исследуются. Отсутствие сертификата не опровержение. Новые параметры политики обязательны; внешний математический вывод, подгонка, хардкод и замена обнаружения проверкой готового ответа запрещены. Синтаксические композиции не признаются исполненными без соответствующего нативного оператора и сертификата. Полный договор и математическая реализация в единой книге §74.


## Авторизованное развитие языка программных операторов (R27-G, 2026-12-06)

В исходном R92R маршрут C23/C25 `execute_phi_incremental_integer_program` реализует ограниченную точную целочисленную SSA-семантику. Прежний орган `OperatorLanguageBirthEngine` сохранён и расширен; общий синтаксический вход `parse_source_program` применяется обеими семантиками. Не создан отдельный математический организм. `ExecutableRepresentationSynthesisOwner` делегирует новый тип этому органу; `TheoryToExecutableCompilerOwner` проверяет воспроизведение и связывает IR с digest замороженного представления; `ExecutableTheoryRuntimeOwner` делегирует интерпретацию тому же органу. `LawSpaceAPI.run_autonomous_research` связывает три штатных API (`synthesize_phi_executable_representation`, `compile_phi_theory`, `execute_phi_compiled_theory`), а при явном `commit_resident_state=true` передаёт неизменяемую квитанцию существующему владельцу научной памяти. Запрет внешних ответов применяется до синтеза. Исторический точный полиномиальный и диагностический маршруты не заменены.

### Математический контракт нового представления

Вход: `program_graph_research={source, entry, arithmetic}`. Исходный текст — определение/предпосылка, не решение научной задачи. AST с индексами, полями, исходными позициями, структурными рёбрами; структурные рёбра нормального потока выполнения, включая истинную/ложную ветвь, продолжение/выход цикла, возврат, локальные места вызова. Представление всех синтаксических узлов не доказывает покрытие исключений, семантики вызова, вычислительной арифметики или достижимости ветвей. Неизвестные семантические узлы остаются явно записанными; отсутствие доказательства не означает опровержение.

Исполняемый носитель `EXACT_REAL_DECIMAL_RATIONAL_INTERVAL`: точные замкнутые рациональные интервалы; десятичные литералы трактуются как точные десятичные рациональные числа, а не значения и операции IEEE 754. Входные имена совпадают с параметрами функции; значения внешних констант объявляются отдельными точными интервалами. Глобальный код модуля не исполняется, локальные функции образуют определённый язык вызовов. Это ограниченная математическая семантика, не утверждение эквивалентности произвольному Python.

Для `X=[a,b]`, `Y=[c,d]` операции +, −, × вычисляют интервальные замыкания по рациональным концам; деление возможно лишь при `0 ∉ Y`; целые степени учитывают знак и чётность; modulo с положительным точечным делителем возвращает точное замыкание при совпадающем частном либо безопасное `[0,c]` при пересечении границы. Неоднозначные предикаты порождают обе ветви; для прямого сравнения локальной координаты с точечной границей выполняется пересечение с замкнутым ослаблением соответствующего условия. Каждый путь имеет собственную локальную память. Объединение результатов берётся только после того, как все абстрактные пути дали возврат. Циклы, вызовы и рекурсия расходуют явный конечный вычислительный ресурс, а не постоянный предел математического порядка. Неопределённый знаменатель, отсутствующая семантика, неопределённое имя или исчерпание ресурсов дают OPEN без результирующего интервала. Последняя позиция выполнения фиксируется; полноценное возобновление со всеми состояниями ветвей ещё не реализовано. Примитивы интерпретатора являются авторизованной реализацией математического языка, не новым законом, найденным автономным Atlas.

`SOURCE_BOUND_PROGRAM_GRAPH_WITH_OPEN_SEMANTICS` — структурное представление с незакрытыми семантиками. `THEORY_NOT_EXECUTABLE` — fail-closed отказ по области. `EXACT_RATIONAL_PROGRAM_ENCLOSURE` — интервальное вычисление только в объявленной математической семантике. `PROGRAM_ENCLOSURE_OPEN` — никакая частичная оценка не передаётся как итоговая. Сертификат содержит источник, точные входные интервалы, счётчик действий, ветви, digest и границу притязаний. Структурный повтор проверяет содержимое, а не только предоставленный хэш. Ни одно состояние не утверждает научную новизну или полётную безопасность. Интерпретатор не вызывает `eval`/`exec` для входного графа; исторический C23 со своим проверенным ограниченным lowering оставлен без замены.

### Применение и воспроизведение

```
# из каталога atlas, в научном окружении Python 3.11+
python -c 'from evaluation.theory_compiler_qualification import run_program_graph_qualification as q; print(q())'
# полный исходный SGP4 из существующего пакета RSO, через штатный подписанный worker
cd ../RSO_MONITOR
python audit.py --program-graph-study
```

Общий API: `run_autonomous_research({"question": ..., "program_graph_research": {"source": ..., "entry": ..., "arithmetic": "EXACT_REAL_DECIMAL_RATIONAL_INTERVAL"}, "runtime_request": {"inputs": ..., "constants": ..., "resource_budget": ...}, "commit_resident_state": false})`. Результат состоит из трёх раздельных квитанций: representation, compilation, execution. Запрос машинной семантики `BINARY64` не подменяется рациональной. Независимая квалификация покрывает рациональные ветви и пересечение предиката, локальные вызовы, рекурсию, цикл, modulo, десятичные литералы, неизвестные операции, нулевой знаменатель, ресурсный отказ, неинициализированную переменную, повтор на wire, подмену графа с пересчитанным digest, внешний ответ и исторический C23. Проверка 301 рациональной точки — независимая конечная проверка, не доказательство корректности на всех программах.

Точная арифметика интервалов не устраняет все зависимости общей переменной; нужна последующая композиция связанных остатков, полная семантика структур данных, кортежных присваиваний, математических функций, машинных округлений, внешних вызовов и исключений. Полная граница SGP4 остаётся OPEN. Целевой показатель — практическая сертифицированная непрерывная ошибка на реальных TLE, не число структурных узлов. Полётное применение не допускается.
