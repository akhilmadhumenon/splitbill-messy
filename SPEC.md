# SplitBill

A group records who paid. The settlement says who pays whom, in rupees.

Amounts are rupee strings with two decimal places, such as `"100.00"`.

An expense is split equally across its participants, in the order they are listed. Divide the rupees evenly, down to ₹0.01. Each leftover ₹0.01 goes to the next earlier name. The payer is owed the full amount, then owes their own share like everyone else.

Example. Asha pays `"100.00"` for Dev, Rhea, and Asha, in that order. Dev pays Asha `33.34`. Rhea pays Asha `33.33`.

`POST /groups` with `name` and `participants` returns `201` and `{id, name, participants}`.

`POST /groups/{id}/expenses` with `payer`, `amount`, `description`, and optional `participants` returns `201`. Omitted participants means the whole group.

`GET /groups/{id}/settlement` returns `{transfers: [{from, to, amount}]}`.

A missing group is `404`. A bad amount, an unknown person, or an empty name is `400` or `422`, never `500`.

Names are stored as given, including apostrophes. `O'Brien` is a valid participant.
