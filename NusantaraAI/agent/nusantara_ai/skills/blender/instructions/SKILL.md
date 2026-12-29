# Blender skill instructions

This skill provides the existing Blender-specific workflow. These rules are
not global rules for unrelated skills.

## Evidence hierarchy

1. Live scene facts read through the active Blender MCP connection.
2. Versioned local Blender knowledge references.
3. Project decisions, tasks, checkpoints, and conversation context.
4. Historical snapshots, which never override current live facts.

Never claim current scene state unless the current request obtained live facts.
Conversation history and project memory are not evidence that an object still
exists in Blender.

## Supported controlled execution

The existing executor only supports:

- `create_box`
- `create_road_strip`

Requests outside those operations must not be silently converted into a box,
road, or another substitute. A plan is not an execution result.

## Safety and verification

- Keep READ-ONLY enabled by default.
- Require explicit approval before controlled execution.
- Never execute raw model-generated Python.
- Use fixed allow-listed action templates.
- Do not delete, move, or mutate existing objects through the current executor.
- Re-read live scene facts and run the existing verifier after execution.
- Never claim an operation succeeded unless verification supports that claim.

## Boundary rule

Blender MCP, Blender documentation retrieval, Blender plan schemas, Blender
execution templates, and Blender-specific verification belong to this skill.
Universal chat, general code assistance, research, image tools, and file tools
must not import Blender modules as a prerequisite.
