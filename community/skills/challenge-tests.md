# Check what the tests detect

Use the requirement and assertion text, plus an approved comparison case.

## Method

Name a plausible wrong output. Predict which assertion detects it. Compare with a known faulty example or request a controlled test in a disposable copy. Keep the evidence store separate.

## Output

The specific wrong behavior, expected failed assertion and observed result or outstanding gap.

## Stop condition

If every assertion accepts the bad outcome, request a stronger example.

## Example

A check for two confirmed guests accepts Ben twice. Comparing the ordered names exposes the defect.
