# Nusantara AI — Universal Backend Architecture

## Objective

Evolve Nusantara AI from a Blender-centred agent into a universal local-first
agent without rebuilding the working system. Existing Memory Brain data,
conversation persistence, the Blender MCP integration, controlled execution,
verification, and desktop API compatibility must be preserved.

## Architectural boundary

```text
nusantara_ai/
├── core/
│   ├── agent.py
│   ├── router.py
│   ├── model.py
│   ├── planner.py
│   ├── memory/
│   ├── knowledge/
│   ├── verification/
│   ├── policy/
│   └── skills.py
└── skills/
    ├── chat/
    ├── code/
    ├── research/
    ├── blender/
    ├── image_gen/
    ├── image_edit/
    ├── remove_bg/
    └── file/
```

The core owns universal orchestration, model access, conversation context,
memory interfaces, policies, capability routing, and shared verification
contracts. Each skill owns its domain instructions, domain code, adapters,
capability declarations, and tests.

A skill must not be able to silently expand its permissions by writing to a
prompt. Executable capabilities must be explicitly registered and separately
guarded by policy and approval.

## Migration rules

1. Preserve the existing `AgentEngine` import as a compatibility façade until
   all existing CLI, desktop API, and test callers are migrated.
2. Move a subsystem only after its imports and public interfaces are mapped.
   Keep a compatibility module at the old path when external callers or tests
   still import it.
3. Do not rename, recreate, migrate, or initialize the existing Memory Brain,
   Knowledge Brain, conversation database, or user runtime directories as part
   of package reorganization.
4. Keep the current Blender MCP tool names, arguments, preflight sequence,
   live-facts formatting, plan schema, fixed action templates, approval
   requirement, and verification comparisons unchanged during relocation.
5. A move is accepted only when the existing full unit suite, skill-owned
   tests, compile check, CLI check, and relevant workstation smoke test pass.
6. Do not claim live Blender verification from GitHub CI. CI can verify Python
   contracts; the actual MCP session must still be smoke-tested on the user's
   workstation.
7. Avoid dynamic import or execution of arbitrary skill code. Registration is
   explicit and deterministic.

## Capability lifecycle

A capability is not considered executable merely because it appears in a
manifest. It must have:
- an explicit request/dispatch route;
- input schema and validation;
- a bounded tool adapter;
- a policy/permission check;
- execution audit when it changes external state;
- a verification strategy and failure reporting;
- skill-owned tests and integration tests.

For file, image, and research skills, read-only operations and externally
mutating operations must be distinguished.

## Ordered delivery

### Phase 1 — Core and Blender boundary
- Introduce universal skill contracts and an explicit registry.
- Declare the existing Blender capability surface and move Blender-owned code
  behind `skills/blender/` in compatibility-preserving increments.
- Make Blender connectivity optional to the universal core; this change must
  wait until the generic chat path and skill lifecycle are covered by tests.
- Acceptance: all current tests pass, Blender skill tests pass, live Blender
  MCP smoke test still returns current scene data, and controlled plan checks
  remain unchanged.

### Phase 2 — General chat and code
- Add a general chat skill that can work without Blender.
- Add code explanation, generation, and review as a separate skill.
- Do not execute generated code by default. Execution requires explicit,
  narrowly scoped tools and approval.

### Phase 3 — Research
- Add source discovery, retrieval, citations, freshness metadata, and
  untrusted-source handling.
- Distinguish local knowledge search from actual internet research.

### Phase 4 — Image
- Add image generation, image editing, and background removal as independent
  skills with explicit input/output contracts and provider configuration.

### Phase 5 — File operations and expansion
- Add safe file reading, creation, conversion, and export skills.
- Add format-specific limits, path permissions, size constraints, and tests.

Every phase is gated by its own tests before the next phase begins.

## Current implementation status

The first registry foundation is being introduced:
- universal `SkillManifest` and `SkillRegistry` contracts;
- the Blender skill manifest and its own instruction/test package;
- the backend status response exposes registered skill metadata.

The universal registry foundation is active. The following Blender
subsystems have been relocated into `skills/blender/`:

- Runtime orchestration, MCP adapter, Blender intent router, and response guard.
- API registry, planner, fixed execution templates, evidence validation,
  verification, and cognitive plan critic/evaluation.
- Blender documentation synchronizer, retrieval, API catalog, local knowledge
  database, live facts, and scene facts.
- Blender project/scene memory, modeling plan/checkpoint/execution audit
  extensions, and recovery helpers under `skills/blender/memory/`.

Persistent conversation storage and vendor-neutral memory protocols live in
`core/`. Old root/package import paths remain as compatibility façades for
the CLI, desktop API, and established tests.

These moves preserve the existing SQLite filenames and schemas. No Blender
MCP tool names, arguments, preflight ordering, live-facts formatting,
plan schema, approval checks, fixed action templates, or verifier comparisons
have been intentionally changed. Live Blender behavior still requires a
workstation smoke test; CI validates import and unit contracts only.

The next Phase 1 boundary is to introduce a generic core runtime and make the
Blender skill lifecycle optional for universal chat. The current Blender
runtime still requires Blender MCP when connected; it has not yet been
decoupled.


## Phase 2 — Chat and Code skill implementation

The Desktop API now uses `core.agent.UniversalAgentCore` instead of constructing
the Blender `AgentEngine` during application startup.

- Shared Ollama model access lives under `core/model.py`.
- A vendor-neutral route contract lives under `core/router.py`.
- Chat and Code each have independent manifests, instructions, implementations,
  and tests.
- The selected Chat/Code mode from the desktop client is passed through the
  authenticated `/api/chat` request.
- The Blender runtime is imported and connected only when the route selects
  Blender or a Blender-only endpoint is invoked.
- The old terminal `nusantara-ai run` entry point remains the specialist
  Blender workflow and is not replaced in this phase.
- Generic Chat/Code startup does not audit, create, open, or modify the Blender
  Memory Brain database.
- Code Skill only returns and syntax-checks code; it does not execute generated
  code or shell commands.

Acceptance is split: CI validates deterministic unit/contract behavior and
the desktop API can start without Blender Memory/MCP. Workstation smoke tests
must still verify a Chat request with Blender closed, a Code request, and the
existing live Blender scene query through the desktop API.
