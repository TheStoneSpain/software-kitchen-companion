# v1.2.0 — interactive learning companion

This release accompanies the 16 December 2026 revision of *The Software Kitchen*.

- Optional Streamlit app for feature and bug labs, organized as Prepare → Prove → Deliver.
- Inspect each role's inputs, actions, outputs and gate; view real recorded TDD
  results, assertion output, current candidate diff and persisted event history.
- Happy path, missing-test blocking, review rework and bounded builder failure scenarios.
- Separate simulated PR, approval, merge and release actions through the existing controller.
- Resume local runs and download their evidence as JSON.
- New SVG/Mermaid flow and [app setup/walkthrough](learning-app.md).
- Seven new standard-library tests (62 total) and four optional Streamlit UI tests.

The build executes its complete sequence; the checkpoint selector is an evidence
replay, not live stepping inside RED/GREEN. Agent judgments and all remote actions
remain simulated. Actual product tests and local persistence are real.

Streamlit 1.68.0 is an optional dependency. The CLI course remains standard-library
only. Python 3.11+ and macOS/Linux are required. The UI binds to localhost and is
intended for one local learner, not unauthenticated public hosting.

The CLI controller, commands, product counts and seven-job capstone totals remain
unchanged. Releases v1.0.0 and v1.1.0 remain available for earlier book files.
The commercial manuscript and private reference pipeline are not included.
