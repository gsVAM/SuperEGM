<!-- Modified by SuperEGM (gsVAM), 2026: rebuilt around The Algorithm's five steps, applied in order, with the context check as step 0 and the altitude rule as a ground rule (1.3.1 design section 8, U130). -->

# Zoom Out Standard

This standard defines the quality bar for evaluating high-level designs,
architectures, and implementation plans from a high-altitude perspective.

## Core Principle

A design passes if it solves the root problem in the simplest possible way,
leverages existing infrastructure and codebase conventions, avoids premature
optimization or speculative features (YAGNI), and maintains appropriate
abstraction boundaries without getting bogged down in low-level code
implementation details.

The review runs five steps in order, after the context check as step 0.

A later step's finding about something an earlier step would delete is not reported.

## 0. Context Sufficiency (Prerequisite Check)

*   **Understanding the Objective**: The document must contain enough
    information to define the overall objective. If the reviewer cannot
    determine *what* we are trying to achieve and *why*, the review must fail
    immediately with a request for context.

## Ground Rule: Altitude Control

This rule holds for every step below.

*   **Premature Detail**: High-level sections must focus on architecture,
    interfaces, and data flows, not code-level implementation details (e.g.,
    helper functions or loop variables). Detailed pseudocode or a list of minor
    helper functions in a high-level section is a finding.

## The Five Steps

### Question every requirement

*   **Traceability**: Each requirement traces to the owner's words or to a
    reason the document states. A requirement that traces to neither is a
    finding. So is one kept only because an earlier version had it, whoever
    wrote it.
*   **Symptom vs. Root Cause**: The design must solve the underlying problem,
    not just apply a local band-aid to symptoms. A requirement that patches a
    symptom is a finding.
*   **Project Alignment**: The design must align with the high-level goals and
    architectural philosophy defined in the project's root documentation
    (`README.md` or `context.md`). A requirement against the project's stated
    goals is a finding.

### Delete

Name every section, unit, config key, state field or process step the design
could drop.

*   **Codebase Reuse**: Search the codebase and reuse existing utilities,
    classes, or modules instead of reinventing them. When the search finds a
    match, the finding reads "this already exists, so delete the new one".
    Ensure the candidate for reuse is stable, maintained, and does not violate
    dependency boundaries.

### Simplify

Simplify what survives the step above.

*   **YAGNI (You Aren't Gonna Need It)**: Reject abstractions, code paths, or
    features built solely for speculative future requirements.
*   **Premature Optimization**: Avoid introducing complexity (caching, sharding,
    async queues) before performance bottlenecks are proven.
*   **Minimalist Data Flow**: Ensure data passes through the minimal number of
    components.
*   **No Architectural Dead-Ends**: Use clean interfaces and boundaries to allow
    future expansion without blocking it, without implementing speculative
    features now.
*   **Workarounds vs. Structural Fixes**: Avoid complex local workarounds;
    propose changes to the root component if that is cleaner.
*   **Right Placement (Architectural Fit)**: Ensure new logic is placed in the
    correct layer/component according to separation of concerns.
*   **Pattern Consistency**: Follow established design patterns in the codebase.
*   **Platform Standards**: Use established ecosystem frameworks and standard libraries
    instead of bespoke or ad-hoc custom solutions.
*   **Identify Anti-Patterns**: Actively flag known anti-patterns
    (e.g., bypassing standard authentication, hardcoding deployment configurations).

### Accelerate

Find the waits, round trips and serial gates the design could shorten, run in
parallel or drop.

### Automate last

Automation proposed for a step that steps 1 to 4 have not justified is a
finding.
