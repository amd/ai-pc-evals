# plantime

The sorted-array helpers behind the planner's timeline view. No dependencies; the TypeScript runs directly
on Node 22 (type stripping), so imports name the `.ts` file.

## `src/sorted.ts`

```ts
type Compare<T> = (a: T, b: T) => number;

insertSorted<T>(list: T[], item: T, compare: Compare<T>): number
rank<T>(list: readonly T[], item: T, compare: Compare<T>): number
uniqueSorted<T>(items: readonly T[], compare: Compare<T>): T[]
intersectSorted<T>(a: readonly T[], b: readonly T[], compare: Compare<T>): T[]
```

`compare(a, b)` is negative when `a` sorts before `b`, zero when the two are equal and positive when `a` sorts
after `b`. Only the sign matters: any negative or positive number may come back, not just `-1` and `1`.
Elements are only ever compared through `compare`; two elements can be equal without being the same object.
Lists passed in must already be sorted by the same `compare` (except `items` of `uniqueSorted`).

- `insertSorted(list, item, compare)` inserts `item` into `list` **after every element equal to it** and
  returns the index it went to. It is the only function that changes what it is given.
- `rank(list, item, compare)` is the number of elements of `list` that are **less than** `item`; equal
  elements are not counted. It is the index the first element equal to `item` has, or would have.
- `uniqueSorted(items, compare)` returns a new sorted array holding one element of each group of equal
  `items`: **the one that comes first in `items`**. `items` need not be sorted.
- `intersectSorted(a, b, compare)` returns a new array of the elements of `a` that have an equal element in
  `b`, **in `a`'s order**. Each element of `a` appears at most once, however many equal elements `b` has, and
  equal elements of `a` all appear: `a = [1, 1, 2]`, `b = [1, 1, 1]` gives `[1, 1]`.
- Apart from `insertSorted`'s `list`, the arrays passed in are not changed, and results are new arrays.

Empty lists are fine everywhere: inserting into `[]` gives index 0, and `rank` of anything in `[]` is 0.

## `src/timeline.ts`

`Timeline` keeps a plan's events sorted by minute; events at the same minute keep the order they were added
in. `add`, `events`, `countBefore(at)`, `moments()` (the first event added at each minute) and
`sharedWith(other)` are built on the helpers above.

## Tests

    npm test
