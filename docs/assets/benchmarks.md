Measured on 2026-12-27 (UTC) with normal-form 0.7.13, canonaut 1.4.0 and Python 3.14.6, on one core of an Intel(R) Xeon(R) Processor @ 2.30GHz.

| File | Entries | Time to generate | Size | Compressed |
| --- | --- | --- | --- | --- |
| `n1.jsonl` | 1 | 0.006 s | 69 bytes | 87 bytes |
| `n2.jsonl` | 3 | 0.001 s | 242 bytes | 120 bytes |
| `n3.jsonl` | 39 | 0.014 s | 4 kB | 439 bytes |
| `n4.jsonl` | 42,220 | 27.2 s | 6.7 MB | 254 kB |

## Estimate for 5 variables

| For `n5.jsonl` | Estimate |
| --- | --- |
| Entries | 1 × 10<sup>13</sup> (samples gave 8.7 × 10<sup>12</sup> to 1.5 × 10<sup>13</sup>) |
| Mean number of clauses | 19 |
| Size | 3.1 PB |
| Compressed | 119 TB |
| SQLite database | 5.6 PB |
| CNFs that the search grows | 1.2 × 10<sup>14</sup> |
| Time to search, on one core | 1,900 years |
| Time to rewrite the entries, on one core | 2,000 years |
| Memory for the search | 175 PB |

## Earlier runs

| Date | normal-form | canonaut | `n1` | `n2` | `n3` | `n4` |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-27 | 0.7.13 | 1.4.0 | 0.006 s | 0.001 s | 0.014 s | 27.2 s |
