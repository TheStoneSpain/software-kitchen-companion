# Follow one request

Start at the public entry point with a reproducible input and a source snapshot.

## Method

Trace each call until the value changes. Follow the return value back to the caller. Link each boundary to its tests and record any paths you could not inspect.

## Output

A short list of paths, symbols, effects, tests and unknown dependencies.

## Stop condition

A missing caller leaves an open risk. Report the gap.

## Example

A new booking status reaches the JSON response through the booking object even if the serializer is untouched.
