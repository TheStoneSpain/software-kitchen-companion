# Resolve a missing acknowledgement

Start with a persisted draft intent and an uncertain result.

## Method

Use a bounded read-only lookup for the repository, head, base and intent. Compare the returned identity with the original. Record a unique match or send an unresolved result to the owner.

## Output

A confirmed draft identifier or an explicit unresolved state with the lookup evidence.

## Stop condition

Never retry a write on the strength of a timeout. No unique match means human resolution.

## Example

The final write timed out. A matching draft is already open. Record its identity without creating a second draft.
