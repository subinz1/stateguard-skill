# 📋 StateGuard — Roadmap & Action Items

## ✅ Phase 1: Core Architecture (Completed)
- [x] Initial project setup & directory structure
- [x] Resilient UI State Rulebook & 6 Laws specification
- [x] Zero-dependency scanner engine (`scripts/stateguard.py`)
- [x] Inaccessible click handler detection (WCAG 2.1)
- [x] Missing empty state `.map()` collection auditor
- [x] Unprotected form submit button double-submit detector
- [x] Extreme z-index override detector
- [x] Missing image `alt` detector
- [x] Standalone executable wrapper (`bin/stateguard`)
- [x] Native MCP server (`scripts/mcp_server.py` and `.mcp.json`)
- [x] Test suite (`tests/test_stateguard.py`) with happy-path vs resilient fixtures
- [x] Universal `SKILL.md` specification for Claude Code, Cursor, and Cline

## 🚀 Phase 2: Next Enhancements
- [ ] Auto-fixer mode (`stateguard --fix`) that injects boilerplate empty states and converts `<div onClick>` into `<button>`
- [ ] React Suspense & ErrorBoundary scanner
- [ ] React Native & Flutter `ListView.builder` semantic parser
- [ ] VS Code inline diagnostics extension
