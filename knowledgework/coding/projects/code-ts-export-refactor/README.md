# rowexport

Writes the rows of a report three ways: as CSV for spreadsheets, as a Markdown table for the wiki, and
as aligned plain text for e-mail. No dependencies; the TypeScript runs directly on Node 22 (type
stripping), so imports name the `.ts` file.

```ts
type Cell = string | number | boolean | Date | null | undefined;
type Row = Record<string, Cell>;
interface Column { key: string; title?: string; decimals?: number }

toCsv(rows: Row[], columns?: Column[]): string        // src/export/csv.ts
toMarkdown(rows: Row[], columns?: Column[]): string   // src/export/markdown.ts
toText(rows: Row[], columns?: Column[]): string       // src/export/text.ts
```

All three choose their columns and write each cell by the same rules, below. Only the layout differs.

## Which columns

- When `columns` is given, those columns are written, in that order, and only those. A row that has no
  value for a column's key has an empty cell there.
- When `columns` is left out, the columns are every key that appears in any of the rows, in the order the
  keys first appear (row by row, and within a row in its own key order).
- A column's heading is its `title`, or its `key` when it has no title.
- With no columns at all (no rows and no `columns`), every exporter returns the empty string.

## How cells are written

- `null` and `undefined` (and a missing key) are written as empty text.
- `true` is written `yes` and `false` is written `no`.
- A number in a column with `decimals` is written with exactly that many decimals (`toFixed`). A value
  that rounds to zero is written without a minus sign: `-0.004` with two decimals is `0.00`, never
  `-0.00`. In a column without `decimals` a number is written as `String(n)`.
- A `Date` is written as its calendar day in UTC, `YYYY-MM-DD`, month and day with two digits:
  `2024-03-05`.
- A string is written as it is.

## Layouts

- **CSV**: a heading line, then one line per row; fields are separated by `,` and every line ends in
  `\n`. A field that holds a `,`, a `"` or a line break is put in double quotes, with each `"` inside
  written as `""`.
- **Markdown**: a heading line, a separator line with `---` for each column, then one line per row.
  Each line is `| a | b |` and ends in `\n`. In headings and cells a `|` is written as `\|` and a line
  break as `<br>`.
- **Text**: the headings, a line of dashes as wide as each column, then one line per row. Each column is
  as wide as its widest text (heading included), cells are padded with spaces on the right, columns are
  two spaces apart, trailing spaces are cut and every line ends in `\n`. A line break inside a heading
  or a cell is written as a space.

## Known problem

Each exporter has its own private copy of the cell formatting and of the column choice, and the copies
have drifted from the rules above:

- CSV writes booleans as `true` and `false`, and when no columns are given it sorts the keys
  alphabetically.
- Markdown writes a value that rounds to zero as `-0.00`, and writes a date's month without its leading
  zero (`2024-3-05`).
- Text takes the columns from the first row only, so a key that first appears in a later row is lost,
  and writes empty cells as `-`.

## Tests

    npm test
