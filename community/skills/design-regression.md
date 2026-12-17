# Make the failure meaningful

Use one criterion, a reproduction and the public entry point.

## Method

Predict the specific mismatch. Write an assertion that observes it. Run against the earlier code, capture the failing assertion and preserve the test identity for the next run.

## Output

A proposed regression and a record of what should fail and why.

## Stop condition

Import errors, timeouts and skipped tests cannot establish the intended failure.

## Example

B1 expects Cleo on the second call. A result of Ben reproduces the defect. A missing module supplies no such evidence.
