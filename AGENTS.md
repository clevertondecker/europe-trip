# Project instructions

## Logistics research and DATA PRs

- Read [the active habitual-connectivity policy](docs/POLITICA_CONECTIVIDADE_HABITUAL.md) before selecting, reviewing or rejecting transport evidence.
- For structural planning of the 2027 trip, temporary disruptions outside the travel dates do not veto nominal, source-backed connectivity. Do not spend research effort systematically checking unrelated short-lived notices.
- Keep dates, direction, station identity, clocks, regular service calendar, permissions and transfers faithful to the evidence. Do not imply operation on a disrupted date, availability in 2027, commercial connection protection or a verified return. Structural closures and recurring calendar restrictions are material. For operational planning, verify the actual travel dates.
- Preserve original extracts and their hashes where available; never treat missing/expired evidence as verified. Check coverage against the same universe, record limitations, and submit a formal review on each new DATA PR before merge. CI passing alone is not a data review.
- Keep historical audits as historical snapshots; current policy and current code govern future decisions.

## Documentation lifecycle

- Treat implementation prompts as work specifications, not permanent instructions. At PR closure, distinguish current contracts, historical evidence, superseded proposals and unfinished work. Consolidate durable rules in existing canonical documentation; consult [the documentation index](docs/INDEX_VIGENTE_HISTORICO.md).
- Preserve unique research observations, original extracts, source metadata, hashes, benchmarks and QA/review results with their limitations. Keep unfinished work and contracts with consumers. Never substitute current assumptions for historical results.
- Remove superseded documents only after checking equivalent contracts, literal and dynamic references, concurrent PRs, recovery at an immutable Git commit and maintainer approval. Repair references before removal; do not duplicate prompts in an archive merely to reduce clutter. Code, data, fixtures and private records require separate review.
- For financial tasks, start with [the financial contract and task map](docs/FINANCIAL_CONTRACT.md), then read the relevant producers and tests. The DOC02B contract is the approved navigation entry for financial tasks; integrated code and tests govern. Open historical prompts and evidence only when needed to establish decisions, provenance or unresolved conflicts. Preserve the existing logistics, privacy and documentation-retention boundaries.
- For logistics tasks, use [the logistics contract and task map](docs/LOGISTICS_CONTRACT.md) as the approved navigation entry, then inspect the relevant producers and tests. Do not replace the mandatory habitual-connectivity policy above or original research evidence; integrated contracts govern. Preserve the scope and historical-retention boundaries.
- For base-city evaluation, destination scope, itinerary or grouping tasks, start with [the planning contract and task map](docs/PLANNING_CONTRACT.md). DOC02C2 is the approved navigation entry; inspect the relevant integrated producers and tests. Keep wishlist, evaluation, scenarios and official TripPlan separate. Apply the financial/logistics contracts and mandatory habitual-connectivity policy where relevant; preserve private state and historical evidence.

- For architecture, state, continuity, persistence, integration or privacy tasks, start with [the technical contract and task map](docs/ARCHITECTURE_CONTRACT.md), then inspect integrated producers/tests. Keep TripPlan, private GCS, public GitHub and read-only Drive distinct; do not treat login or CI as proof of remote persistence or complete account isolation.

- For UX, navigation, widget state, shared presentation, visual hierarchy or visual QA tasks, start with [the UX contract and task map](docs/UX_CONTRACT.md), then inspect integrated UI producers and tests. Preserve domain authorities, native actions and scoped styling; structural tests do not prove appearance. For real visual changes, use comparable synthetic browser evidence and review screenshots where relevant.

- For research planning, source qualification, evidence admission, data coverage, sufficiency or data review, start with [the research contract and task map](docs/RESEARCH_CONTRACT.md), then inspect relevant producers/tests and original evidence. Preserve the mandatory habitual-connectivity policy, source registry, domain authority and provenance; do not infer missing evidence or treat CI as content review.
