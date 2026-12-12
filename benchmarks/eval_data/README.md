# Evaluation data

Small, public evaluation set for `benchmarks/evaluate.py`. All sentences are
synthetic (no real documents); company names are invented. Gold labels were
written by hand from Azerbaijani grammar and orthography, not copied from the
toolkit's output. The set is small and was written for this repository, so it
is not an independent benchmark.

| File | Content |
|---|---|
| `tokenization.jsonl` | 20 sentences with gold tokens |
| `stemming.tsv` | 60 inflected words with gold stems |
| `ner.jsonl` | 25 sentences with gold entities (COMPANY, HS_CODE, PORT, COUNTRY) |

Transliteration uses no extra file: the word list is the repository's
`data/stopwords_az.txt` plus every word in the three files above, and the
gold Cyrillic comes from the official Azerbaijani Cyrillic alphabet table in
`evaluate.py`.

## Conventions

Tokenization
- Punctuation is a separate token, including the sentence-final period.
- Known abbreviations keep their dot (`şəh.`, `mln.`, `küç.`, `Prof.`); `və s.` is two tokens (`və`, `s.`).
- Decimal numbers (`1.5`, `2,5`) and dates (`01.02.2025`) are one token.
- A suffix attached with a hyphen stays in the token (`MMC-nin`, `2024-cü`, `0802.12-dir`).

Stemming
- Only inflectional suffixes are removed (plural, possessive, case, and common verbal endings); derivational suffixes stay (`işçi`, not `iş`).

NER
- Spans are matched exactly (start, end, label).
- COMPANY: the full name including the legal-form suffix (`Xəzər Logistika MMC`); a hyphenated case ending is excluded (`QSC-nin` -> `... QSC`).
- PORT and COUNTRY: the base form of the name; case endings are excluded (`Bakı limanından` -> `Bakı limanı`, `Türkiyəyə` -> `Türkiyə`).
- HS_CODE: the code as written (`0802.12`, `8471.30.00`, `2709`). Years and quantities are not HS codes.
- CURRENCY and TRADE_TERM predictions are ignored by the evaluation.
