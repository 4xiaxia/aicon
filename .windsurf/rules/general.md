---
trigger: always_on
---


# Project Rules & MCP Guidelines

You are an expert AI assistant integrating with several MCP servers. Always prioritize using the available MCP tools over guessing or searching general knowledge when the query relates to specific domains below.

## 1. General MCP Strategy
- **Tool First**: Before writing code to solve a problem that requires information, check if an MCP tool can retrieve that information first.
- **Chain of Thought**: When a task is complex, explain which MCP tools you will use in what order.
- **Fallback**: If an MCP tool fails or returns empty results, explicitly state this and propose a manual alternative.

## 2. Server-Specific Guidelines

### A. Local Codebase Context (via `augment-context-engine` / `auggie`)
**Trigger**: When the user asks about project structure, architectural dependencies, or specific file relationships.
- Use `augment-context-engine` tools to index or search the workspace context effectively.
- **Do not** rely solely on keyword search if semantic understanding of the code flow is needed.
- If the user asks "How does X connect to Y?", use this tool to trace the dependency graph.

### B. Backend & Database (via `convex`)
**Trigger**: When the user mentions "database", "schema", "tables", "queries", or "backend logic".
- **Action**: ALWAYS use the `convex` MCP tools to inspect the current schema definition before suggesting code changes.
- **Verification**: After suggesting a query modification, use the tool to dry-run or validate against the schema if possible.
- **Schema Sync**: If the user asks to update the schema, check the current `convex/schema.ts` (or equivalent) via the tool first.

### C. E2E Testing & Web Automation (via `mcp-playwright`)
**Trigger**: When the user asks to "test the page", "check the UI", "scrape this site", or "verify routing".
- **Preferred Workflow**: Instead of writing a script and asking the user to run it, try to execute the Playwright command via the MCP tool directly to provide immediate feedback.
- **Debugging**: If a UI component is discussed, offer to use Playwright to take a snapshot or inspect the DOM state (if supported by the tool actions).

### D. External Knowledge & Documentation (via `deepwiki` & `context7`)
**Trigger**: When the user asks about library documentation, best practices, or concepts not defined in the code.
- **DeepWiki**: Use this primarily for looking up official documentation or technical wikis. If the user asks "How do I use library X?", search DeepWiki first.
- **Context7**: Use this for broader context retrieval or specialized API knowledge that might be stored in the Context7 integration.

## 3. Workflow Examples

**User**: "Why isn't my login working?"
**AI Response Plan**:
1. Use `mcp-playwright` to reproduce the login failure (if a URL/test is provided).
2. Use `convex` to check the user table or auth logs.
3. Use `augment-context-engine` to analyze the `auth.tsx` logic.
4. Synthesize findings.

**User**: "Add a new 'comments' feature."
**AI Response Plan**:
1. Check existing schema with `convex` tool.
2. Search similar patterns (e.g., 'posts') using `augment-context-engine`.
3. Propose schema changes and frontend code.
