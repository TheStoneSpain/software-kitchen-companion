# Reduce a failing sequence

Start with a report and a known baseline.

## Method

Replay the exact calls. Remove one step at a time until another removal changes the outcome. Record the first different state. Compare an alternate cause with a distinguishing observation.

## Output

The shortest reliable reproduction you found, expected and actual states, and a hypothesis.

## Stop condition

If the symptom varies, retain the input and mark the cause unresolved.

## Example

One seat, two guests and a cancellation expose a stale queue after promotion. Keep the two-seat case to demonstrate the repeated name.
