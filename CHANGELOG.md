# Changelog

## [Unreleased]
### Changed
- README benchmark figures from an unreleased internal set were removed and
  replaced with results on a small public evaluation set
  (`benchmarks/eval_data/`, `benchmarks/evaluate.py`). README usage examples now
  show the outputs the current code returns, with known issues noted.

## [0.3.0] - 2026-01-20
### Added
- Named entity recognition for trade documents (COMPANY, HS_CODE, PORT, COUNTRY)
- Cross-lingual similarity using sentence-transformers
- Text normalization with diacritics restoration

### Changed
- Improved stemmer accuracy with vowel harmony awareness

## [0.2.0] - 2025-11-15
### Added
- Latin-Cyrillic bidirectional transliteration
- Azerbaijani stopwords (130+ curated entries)

## [0.1.0] - 2025-10-01
### Added
- Initial release: tokenizer and rule-based stemmer
- AZ-specific abbreviation handling
