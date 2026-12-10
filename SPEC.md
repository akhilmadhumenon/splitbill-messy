# SplitBill

A group records who paid. The settlement says who pays whom, to the paise.

Money is integer paise. `"1.00"` is 100 paise. Amounts in the API are strings with two decimal places.

An expense is split equally across its participants, in the order they are listed. Divide the paise evenly. Each leftover paise goes to the next earlier name, one paise each. The payer is owed the full amount, then owes their own share like everyone else.

Example. Asha pays `"1.00"` for Dev, Rhea, and Asha, in that order. The shares are 34, 33, and 33 paise. Dev pays Asha `0.34`. Rhea pays Asha `0.33`.

`POST /groups` with `name` and `participants` returns `201` and `{id, name, participants}`.

`POST /groups/{id}/expenses` with `payer`, `amount`, `description`, and optional `participants` returns `201`. Omitted participants means the whole group.

`GET /groups/{id}/settlement` returns `{transfers: [{from, to, amount}]}`.

A missing group is `404`. A bad amount, an unknown person, or an empty name is `400` or `422`, never `500`.

Names are stored as given, including apostrophes. `O'Brien` is a valid participant.
