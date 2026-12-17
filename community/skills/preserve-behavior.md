# Move code on green

Use a named structural goal and passing characterization tests.

## Method

Capture current outputs and side effects. Move one responsibility. Compare the same inputs through the old entry point and the new boundary. Keep optional behavior changes separate.

## Output

A structural diff, matching observations and a list of any callers still using the old path.

## Stop condition

Stop when the starting suite fails or the observable result changes.

## Example

Extract the simulated reviewer. Compare request-changes and favorable outcomes, counters and restart behavior.
