---
name: stateguard
description: Review frontend changes for relevant UI states and common accessibility issues.
license: MIT
metadata:
  author: Subin George
  version: "1.0.0"
  tags: frontend, ui-ux, accessibility, a11y, state-management, quality
---

# StateGuard: The AI UI State & Accessibility Guard

## 🎯 Purpose & Scope
AI coding models (Claude, Codex, GPT) routinely write "Happy-Path Only" code. They generate components that look functional when data is populated, but fail in production:
1. **0 Empty State**: Collections are rendered with `.map(...)` without checking `length === 0`, leaving empty white voids when users have no items.
2. **0 Loading Indicator**: Asynchronous data is rendered without skeleton placeholders or spinners, causing disruptive layout shifts.
3. **0 Error Fallback**: Async network operations lack error boundaries or retry buttons, crashing React trees when APIs fail.
4. **0 Disabled Protection**: Form submit buttons omit `disabled={isSubmitting}`, allowing race-condition double-submits.
5. **Inaccessible Elements**: Interactive click handlers are placed on non-semantic `<div>` or `<span>` elements without keyboard navigation (`role="button"`, `tabIndex={0}`).
6. **Uncontrolled Stacking**: Arbitrary `z-[999999]` overrides break design hierarchy.

Check the states relevant to the component and its data flow. The static
scanner uses heuristics; it cannot prove accessibility or WCAG compliance.

---

## ⚡ Activation Triggers
Activate this skill whenever:
- Authoring or modifying frontend UI components (`.tsx`, `.jsx`, `.vue`, `.svelte`, `.dart`, `.html`).
- Rendering lists, tables, data grids, or collections.
- Building forms, buttons, and async action triggers.
- Conducting code reviews or pre-commit checks on frontend pull requests.

---

## 🛡️ UI State and Accessibility Checks

Apply the following examples only where the component needs those states.

### Law 1: The Empty State Fallback
- ❌ **Violation**: Direct array mapping `{items.map(i => <Card item={i} />)}` without an empty check.
- ✅ **Example**:
  ```tsx
  if (!items || items.length === 0) {
    return <EmptyState title="No items found" action={<CreateButton />} />;
  }
  ```

### Law 2: The Loading Skeleton / Indicator
- ❌ **Violation**: Rendering directly from async sources without handling pending state.
- ✅ **Example**:
  ```tsx
  if (isLoading) {
    return <ComponentSkeleton count={3} />;
  }
  ```

### Law 3: The Error Boundary & Retry
- ❌ **Violation**: Assuming API requests always succeed.
- ✅ **Example**:
  ```tsx
  if (error) {
    return (
      <ErrorBanner
        message={error.message}
        onRetry={() => refetch()}
      />
    );
  }
  ```

### Law 4: Protected Form Submissions
- ❌ **Violation**: `<button type="submit">Save</button>` without pending state protection.
- ✅ **Example**:
  ```tsx
  <button type="submit" disabled={isSubmitting || isLoading}>
    {isSubmitting ? 'Saving...' : 'Save'}
  </button>
  ```

### Law 5: Semantic Accessibility (WCAG 2.1)
- ❌ **Violation**: `<div onClick={handleClick}>Click Me</div>`
- ✅ **Example**:
  Use semantic interactive tags `<button type="button" onClick={handleClick}>Click Me</button>`.
  If a custom container is strictly required, you must provide: `role="button"`, `tabIndex={0}`, and an `onKeyDown` handler.

### Law 6: Managed Z-Index Stacking Context
- ❌ **Violation**: `z-[9999]`, `z-[999999]`.
- ✅ **Example**: Use the project's established stacking tiers.

---

## 💻 CLI Commands

```bash
# Audit current directory
$ stateguard

# Audit specific folder or file
$ stateguard src/components/

# Fail CI builds on any state violation
$ stateguard --strict

```

The scanner does not detect every missing loading or error state. Check those
paths manually and verify keyboard behavior with the relevant tests. Install a
Git hook only when requested; the installer leaves an existing hook untouched.
