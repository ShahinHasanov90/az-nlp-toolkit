"""Evaluate az-nlp-toolkit on the small public evaluation set in eval_data/.

Usage (from the repository root, no extra dependencies)::

    PYTHONPATH=src python benchmarks/evaluate.py

The evaluation set is small and was written for this repository (see
eval_data/README.md). Treat the numbers as a regression check and a rough
indication, not as a benchmark against an independent corpus.
"""

from __future__ import annotations

import json
import platform
from pathlib import Path

from az_nlp.ner.trade_entities import TradeNER
from az_nlp.stemmer import AzStemmer
from az_nlp.stopwords import _DEFAULT_STOPWORDS_PATH, _load_stopwords
from az_nlp.tokenizer import AzTokenizer
from az_nlp.transliterate import AzTransliterator

DATA = Path(__file__).resolve().parent / "eval_data"

# Reference Azerbaijani Cyrillic alphabet (1958-1991), used as gold for
# transliteration. Written independently of az_nlp.transliterate.
_REF_L2C_LOWER = {
    "a": "а", "b": "б", "c": "ҹ", "ç": "ч", "d": "д",
    "e": "е", "ə": "ә", "f": "ф", "g": "ҝ", "ğ": "ғ",
    "h": "һ", "x": "х", "ı": "ы", "i": "и", "j": "ж",
    "k": "к", "q": "г", "l": "л", "m": "м", "n": "н",
    "o": "о", "ö": "ө", "p": "п", "r": "р", "s": "с",
    "ş": "ш", "t": "т", "u": "у", "ü": "ү", "v": "в",
    "y": "ј", "z": "з",
}
_REF_L2C_UPPER = {
    "A": "А", "B": "Б", "C": "Ҹ", "Ç": "Ч", "D": "Д",
    "E": "Е", "Ə": "Ә", "F": "Ф", "G": "Ҝ", "Ğ": "Ғ",
    "H": "Һ", "X": "Х", "I": "Ы", "İ": "И", "J": "Ж",
    "K": "К", "Q": "Г", "L": "Л", "M": "М", "N": "Н",
    "O": "О", "Ö": "Ө", "P": "П", "R": "Р", "S": "С",
    "Ş": "Ш", "T": "Т", "U": "У", "Ü": "Ү", "V": "В",
    "Y": "Ј", "Z": "З",
}
REF_L2C = {**_REF_L2C_LOWER, **_REF_L2C_UPPER}
AZ_LETTERS = set(REF_L2C)


def ref_to_cyrillic(word: str) -> str:
    return "".join(REF_L2C[ch] for ch in word)


def read_jsonl(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def spans(text: str, pieces: list[str]) -> list[tuple[int, int]]:
    """Locate pieces in text left to right; raise if one is missing."""
    out, pos = [], 0
    for p in pieces:
        i = text.find(p, pos)
        if i < 0:
            raise ValueError(f"{p!r} not found in {text!r} after offset {pos}")
        out.append((i, i + len(p)))
        pos = i + len(p)
    return out


def prf(tp: int, n_pred: int, n_gold: int) -> tuple[float, float, float]:
    p = tp / n_pred if n_pred else 0.0
    r = tp / n_gold if n_gold else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def eval_tokenization() -> dict:
    tok = AzTokenizer()
    tp = n_pred = n_gold = exact = 0
    rows = read_jsonl("tokenization.jsonl")
    for row in rows:
        gold = set(spans(row["text"], row["tokens"]))
        pred = set(spans(row["text"], tok.tokenize(row["text"])))
        tp += len(gold & pred)
        n_pred += len(pred)
        n_gold += len(gold)
        exact += gold == pred
    p, r, f = prf(tp, n_pred, n_gold)
    return {"sentences": len(rows), "gold_tokens": n_gold, "precision": p,
            "recall": r, "f1": f, "sentence_exact_match": exact / len(rows)}


def eval_stemming() -> dict:
    stemmer = AzStemmer()
    pairs = []
    with open(DATA / "stemming.tsv", encoding="utf-8") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                word, gold = line.rstrip("\n").split("\t")
                pairs.append((word, gold))
    correct = sum(stemmer.stem(w) == g for w, g in pairs)
    return {"words": len(pairs), "accuracy": correct / len(pairs)}


def transliteration_words() -> list[str]:
    """Deterministic word list: repo stopwords + words from the other eval files."""
    words: set[str] = set()
    for w in _load_stopwords(_DEFAULT_STOPWORDS_PATH):
        words.update(w.split())
    for row in read_jsonl("tokenization.jsonl") + read_jsonl("ner.jsonl"):
        words.update(row["text"].split())
    with open(DATA / "stemming.tsv", encoding="utf-8") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                words.update(line.split())
    cleaned = {w.strip(".,;:!?()\"%") for w in words}
    return sorted(w for w in cleaned if w and all(ch in AZ_LETTERS for ch in w))


def eval_transliteration() -> dict:
    tr = AzTransliterator()
    words = transliteration_words()
    l2c = sum(tr.to_cyrillic(w) == ref_to_cyrillic(w) for w in words)
    c2l = sum(tr.to_latin(ref_to_cyrillic(w)) == w for w in words)
    rt = sum(tr.to_latin(tr.to_cyrillic(w)) == w for w in words)
    n = len(words)
    return {"words": n, "latin_to_cyrillic_vs_reference": l2c / n,
            "cyrillic_to_latin_from_reference": c2l / n, "round_trip": rt / n}


NER_LABELS = {"COMPANY", "HS_CODE", "PORT", "COUNTRY"}


def eval_ner() -> dict:
    ner = TradeNER()
    rows = read_jsonl("ner.jsonl")
    tp = n_pred = n_gold = 0
    per_label = {lab: [0, 0, 0] for lab in sorted(NER_LABELS)}  # tp, pred, gold
    for row in rows:
        surfaces = [e[0] for e in row["entities"]]
        gold = {(s, e, lab) for (s, e), (_, lab) in
                zip(spans(row["text"], surfaces), row["entities"])}
        pred = {(e["start"], e["end"], e["label"]) for e in ner.extract(row["text"])
                if e["label"] in NER_LABELS}
        tp += len(gold & pred)
        n_pred += len(pred)
        n_gold += len(gold)
        for lab in NER_LABELS:
            g = {x for x in gold if x[2] == lab}
            p = {x for x in pred if x[2] == lab}
            per_label[lab][0] += len(g & p)
            per_label[lab][1] += len(p)
            per_label[lab][2] += len(g)
    p, r, f = prf(tp, n_pred, n_gold)
    return {"sentences": len(rows), "gold_entities": n_gold, "precision": p,
            "recall": r, "f1": f,
            "per_label_f1": {lab: prf(*v)[2] for lab, v in per_label.items()}}


def main() -> None:
    results = {
        "python": platform.python_version(),
        "tokenization": eval_tokenization(),
        "stemming": eval_stemming(),
        "transliteration": eval_transliteration(),
        "ner": eval_ner(),
    }

    def fmt(v):
        if isinstance(v, float):
            return round(v * 100, 1) if v <= 1 else round(v, 3)
        if isinstance(v, dict):
            return {k: fmt(x) for k, x in v.items()}
        return v

    print(json.dumps({k: fmt(v) for k, v in results.items()}, ensure_ascii=False, indent=2))
    print("(rates shown as percentages)")


if __name__ == "__main__":
    main()
