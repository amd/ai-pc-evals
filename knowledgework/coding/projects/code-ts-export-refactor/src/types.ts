/** One value in a report row. */
export type Cell = string | number | boolean | Date | null | undefined;

/** One report row: a value per column key. A row may leave keys out. */
export type Row = Record<string, Cell>;

/** A column to export: the row key it reads, the heading it gets and, for numbers, fixed decimals. */
export interface Column {
  key: string;
  title?: string;
  decimals?: number;
}
