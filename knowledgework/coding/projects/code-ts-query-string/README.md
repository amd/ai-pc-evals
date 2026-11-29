# linkkit

Query-string helpers behind the dashboard's shareable links. No dependencies; the TypeScript runs
directly on Node 22 (type stripping), so imports name the `.ts` file.

## `src/query.ts`

```ts
type QueryValue = string | string[];
type QueryParams = Record<string, QueryValue>;

parse(query: string): QueryParams
stringify(params: Record<string, QueryValue | undefined>): string
```

### `parse`

- A leading `?` is optional. Pairs are separated by `&`; empty pairs (`a=1&&b=2`, a trailing `&`) are ignored.
- A pair is split at its first `=`: `expr=a=b` is the key `expr` with the value `a=b`.
- In keys and values `+` means a space and `%XX` sequences are percent-decoded, in that order, so
  `a+b` is `a b`, `a%20b` is `a b` and `a%2Bb` is `a+b`. Text with a malformed escape (`100%`) is kept
  as it is, apart from `+` still turning into a space.
- A key with an empty value (`q=`) or with no `=` at all (`debug`) has the value `""`.
- Pairs with an empty key (`=5`) are ignored.
- A key that appears once gives a string. A key that appears more than once gives an array with all
  its values, in the order they appear: `tag=a&tag=b&tag=` is `{ tag: ["a", "b", ""] }`.
- Keys keep the order of their first appearance. `parse("")` and `parse("?")` are `{}`.

### `stringify`

- Writes `key=value` pairs joined with `&`, keys in the object's own order, no leading `?`.
- Keys and values are encoded with `encodeURIComponent`, so a space is written as `%20`.
- An array is written as one pair per element, in order; an empty array writes nothing.
- An empty string is written as `key=`. A key whose value is `undefined` is left out.

For any params whose values are strings or arrays of two or more strings, and whose keys are not empty,
`parse(stringify(params))` gives the same params back.

## `src/url.ts`

- `getParam(url, name)` is the first value of `name` in the URL's query, or `undefined`.
- `getAll(url, name)` is every value of `name`, as an array (empty when the key is absent).
- `withParams(url, changes)` returns the URL with `changes` applied to its query: a string or array
  replaces the key's values, `undefined` removes the key, other keys are left alone. The path and
  the `#fragment` are kept.

## Tests

    npm test
