# 🛡️ StateGuard — The AI UI State & Accessibility Guard

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Standard: SKILL.md](https://img.shields.io/badge/Standard-SKILL.md-purple.svg)](https://agentskills.io)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencies-Zero-emerald.svg)](#zero-dependencies)
[![Compatible: Claude Code | Cursor | Codex | Cline](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Cursor%20%7C%20Codex%20%7C%20Cline-black.svg)](#-agent-setup)

**StateGuard** is an Agent Skill (`SKILL.md`) and heuristic static scanner for common UI-state and accessibility issues.

The scanner checks selected empty-state, submit-button, click-handler, image-alt,
and z-index patterns. It does not verify loading or error handling or prove WCAG
compliance; review those behaviors and test keyboard interaction separately.

---

## 🚨 The Problem: AI "Happy-Path" Slop

When engineers and designers prompt Claude or Codex to build a component, the AI outputs code that works in a static tutorial but fails in production:
* **The Empty State Void**: An array is mapped with `.map(...)` without checking `length === 0`. When a user has 0 items, they see an awkward empty white blank.
* **The Layout Shift (CLS)**: Asynchronous data is rendered without skeleton loaders or spinners, causing disruptive UI jank.
* **The Unhandled Crash**: Network errors cause unhandled exceptions that crash the component tree because the AI assumed 200 OK.
* **The Double-Submit Glitch**: Submit buttons lack `disabled={isSubmitting}`, creating race conditions and duplicate database entries.
* **The Inaccessible Container**: The AI attaches `onClick` to a `<div>` or `<span>` without keyboard accessibility (`role="button"`, `tabIndex={0}`).

---

## 💻 Quickstart & Terminal Audit

Audit any component, folder, or pull request with zero external dependencies:

```bash
# 1. Audit current directory
$ stateguard

# 2. Audit specific folder or component
$ stateguard src/components/

# 3. Output JSON for CI pipelines
$ stateguard --json

# 4. Install automated pre-commit hook in 1 second
$ stateguard --install-hook
```

```
🛡️ StateGuard: Found 4 UI state & accessibility issue(s) (1 critical, 3 warnings):
================================================================
  • [WARNING] missing_empty_state at src/components/TransactionList.tsx:13
    Issue   : Collection 'transactions.map(...)' rendered without an explicit empty state fallback check.
    Offender: {transactions.map((t) => (
    💡 Fix  : Guard with: `if (!transactions || transactions.length === 0) return <EmptyState />` or ternary fallback.

  • [CRITICAL] inaccessible_click_handler at src/components/TransactionList.tsx:15
    Issue   : Interactive click handler on non-semantic element without keyboard accessibility (role/tabIndex).
    Offender: <div key={t.id} onClick={() => onSelect(t)} className="item">
    💡 Fix  : Use semantic `<button onClick=...>` or add `role="button" tabIndex={0}` with onKeyDown handler.

  • [WARNING] unprotected_submit_button at src/components/TransactionList.tsx:24
    Issue   : Submit button lacks disabled state during loading/submission (risk of double-submit).
    Offender: <button type="submit">Submit New Transaction</button>
    💡 Fix  : Add `disabled={isSubmitting || isLoading}` to prevent race conditions.
```

---

## 🛡️ The 6 Laws of Resilient UI States

1. **Empty State Fallback**: Any collection iteration must provide a zero-item fallback view.
2. **Loading State Indicator**: Async data sources must provide a loading skeleton, spinner, or placeholder.
3. **Error Boundary & Retry**: Network and async hooks must handle failure with user-facing retry actions.
4. **Protected Submissions**: Form triggers must be disabled during loading/submitting to prevent race conditions.
5. **Semantic Accessibility**: Prefer a `<button>`; custom interactive elements also need a suitable role, keyboard focus, and keyboard handling.
6. **Managed Stacking**: Avoid arbitrary `z-[999999]` overrides; use standard design token tiers.

---

## 🤖 Universal Agent Setup (SKILL.md)

StateGuard follows the open agent standard supported by 70+ coding agent tools:

* **Claude Code**: Put `SKILL.md` in `.claude/skills/stateguard/SKILL.md`
* **Cursor**: Add `SKILL.md` to `.cursor/rules/stateguard.mdc`
* **Cline**: Place in `~/.cline/skills/stateguard/SKILL.md`
* **MCP Stdio**: Add to `.mcp.json` to expose `stateguard_audit` tool natively.

---

## 📄 License

MIT © 2026 Subin George
