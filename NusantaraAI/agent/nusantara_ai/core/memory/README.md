# Core memory boundary

The core depends on memory contracts, not on Blender-specific database modules.

- `ConversationStore` describes persisted chat/session memory.
- `ProjectMemoryStore` describes the common project/task/event operations needed
  by orchestration.
- Skills may supply specialized persistence adapters for domain facts.

The current scene-snapshot schema and Blender modeling plan/checkpoint/execution
tables remain owned by the Blender skill. They continue using the existing
SQLite file and schema; this refactor does not migrate or initialize databases.
