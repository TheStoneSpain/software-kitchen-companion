# Run a TDD cycle

Use an accepted mapping, clean baseline and candidate parent.

## Method

Have the trusted runner collect RED on the new assertion. Propose a minimal change. Run the same tests for GREEN, then make any approved cleanup and rerun from a fresh copy.

## Output

A patch and baseline, RED, GREEN and final run references tied to source and test versions.

## Stop condition

Stop if tests changed during the fix or the new assertion passed on the old behavior.

## Example

When the service fills, observe the old FULL outcome, then reach WAITLISTED with position 1 and unchanged occupancy.
