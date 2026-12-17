# Audit a test record

Use the candidate identity, mapping, execution inputs and fresh run logs.

## Method

Check the suite and scenario digests, test identities and outcomes. Compare the same failing assertions with the passing run and a clean rerun. Account for missing or skipped cases.

## Output

One row per criterion with runner evidence, freshness and any gap.

## Stop condition

A missing scenario or mismatched candidate invalidates the affected evidence.

## Example

B4 requires the public call sequence. A log from a scenario with just one promotion cannot establish the second result.
