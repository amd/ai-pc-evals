# records

Three helpers the import jobs use on lists of records (rows of an export, as dicts or tuples).

```python
from records import attach, dedupe, group_by

rows = [{"id": 7, "city": "Oslo"}, {"id": 3, "city": "Rome"}, {"id": 7, "city": "Bergen"}]

dedupe(rows, key=lambda r: r["id"])
# [{"id": 7, "city": "Oslo"}, {"id": 3, "city": "Rome"}]          the first record of each key, original order

group_by(rows, key=lambda r: r["id"])
# [(7, [{"id": 7, "city": "Oslo"}, {"id": 7, "city": "Bergen"}]), (3, [{"id": 3, "city": "Rome"}])]

customers = [{"id": 3, "name": "Ada"}, {"id": 7, "name": "Bo"}, {"id": 7, "name": "Cy"}]
attach(rows, customers, left_key=lambda r: r["id"], right_key=lambda c: c["id"])
# [(rows[0], customers[1]), (rows[1], customers[0]), (rows[2], customers[1])]    first match wins, None without one
```

The rules, which callers rely on:

- **Keys are hashable**, and two keys are the same when they are equal (`==`). Keys do not have to be
  sortable, and records do not have to be hashable (unless `dedupe` is called without `key`, where the record
  is its own key).
- **The key function is called once per record** (once per left record and once per right record in `attach`),
  in the order of the list.
- `dedupe(records, key=None)` keeps the **first** record of every key, in the original order.
- `group_by(records, key)` returns `(key, records)` pairs: groups in the order their key **first appears**,
  records within a group in their original order, and the key in the pair is the key of the group's first
  record.
- `attach(left, right, left_key, right_key)` returns one `(left record, right record or None)` pair per left
  record, in the order of `left`. When several right records share a key, the **first** one in `right` is the
  match.
- The lists passed in are not changed, and each call returns new lists.

Run the tests with `python -m pytest -q`.
