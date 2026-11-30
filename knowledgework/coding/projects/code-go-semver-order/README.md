# upcheck

The part of the desktop app's updater that decides which release to offer. It reads the list of release
tags from the download feed and picks the newest one for the user's channel.

## Packages

- `internal/feed` reads the feed text: one tag per line, blank lines and `#` comments ignored.
- `internal/semver` parses and compares version numbers.
- `internal/release` picks a release: `Latest(tags, includePrerelease)` and `Newer(current, candidate)`.

## Versions

A version is `MAJOR.MINOR.PATCH`, optionally followed by `-PRERELEASE` and then `+BUILD`, with an
optional leading `v`: `1.4.0`, `v1.4.0-rc.2`, `2.0.0-beta.1+linux.amd64`.

`PRERELEASE` is one or more identifiers separated by dots. An identifier is made of ASCII letters,
digits and `-`. An identifier made only of digits is *numeric*.

`semver.Compare(a, b)` returns -1, 0 or +1, and orders versions like this:

1. By major, then minor, then patch, each as a number.
2. With those equal, a version with a prerelease comes before the same version without one:
   `1.4.0-rc.1` is older than `1.4.0`.
3. Two prereleases are compared identifier by identifier, left to right, and the first difference decides:
   - two numeric identifiers are compared as numbers (`rc.9` is older than `rc.10`);
   - a numeric identifier comes before one that is not numeric (`1.0.0-1` is older than `1.0.0-alpha`);
   - two identifiers that are not both numeric are compared as text, byte by byte (`alpha` before `beta`,
     `beta` before `rc`).
   If one prerelease runs out of identifiers first and all of those were equal, the shorter one is older:
   `1.0.0-alpha` is older than `1.0.0-alpha.1`.
4. `BUILD` never matters: `1.0.0+a` and `1.0.0+b` compare as equal.

Numeric identifiers in the versions we ship fit in an `int`.

## Picking a release

`release.Latest(tags, includePrerelease)` returns the tag of the newest version in `tags`, exactly as it
was written in the list, and `true`. Tags that are not versions are skipped. With `includePrerelease`
false, versions that have a prerelease are skipped too. When nothing is left it returns `""` and `false`.
When two tags are the same version, the one that comes first in the list is returned.

`release.Newer(current, candidate)` says whether `candidate` is a newer version than `current`.

## Tests

    go test ./...
