# Protect or unlock

## What it does
Adds a password, or removes one you know. Output: `secured.pdf`.

## How it works
`protect()` uses pypdf with AES-256. It cannot recover a forgotten password.

## Limits
50 MB. Unlocking a file that has no password also reports success.

## Errors
- "Enter a password".
- "The two passwords don't match".
- "Wrong password".
- "Oops, something didn't work": open the browser console for details.
