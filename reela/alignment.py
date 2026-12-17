from __future__ import annotations

import difflib
import hashlib
import json
import re
from pathlib import Path
from typing import Any

ALIGNMENT_VERSION = "forced-sequence-v4"
_WORD_RE = re.compile(r"[A-Za-z](?:\+\+|#)|\d+(?:[.,]\d+)*|[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)
_ONES = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_TEENS = ("ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
_TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
_LETTER_NAMES = {"a":"ay", "b":"bee", "c":"see", "d":"dee", "e":"ee", "f":"eff", "g":"gee", "h":"aitch", "i":"eye", "j":"jay", "k":"kay", "l":"ell", "m":"em", "n":"en", "o":"oh", "p":"pee", "q":"cue", "r":"are", "s":"ess", "t":"tee", "u":"you", "v":"vee", "w":"doubleyou", "x":"ex", "y":"why", "z":"zee"}


def tokens(text: str) -> list[str]:
    return [m.group(0) for m in _WORD_RE.finditer(text)]


def _norm(value: str) -> str:
    value = value.lower().replace("’", "'")
    value = value.strip().strip(".,!?;:\"'()[]{}")
    if value in ("c++", "c#"):
        return value
    return re.sub(r"[^a-z0-9]", "", value)


def _number_words(value: int) -> tuple[str, ...]:
    if value < 10:
        return (_ONES[value],)
    if value < 20:
        return (_TEENS[value-10],)
    if value < 100:
        return tuple(x for x in (_TENS[value//10], _ONES[value%10] if value%10 else "") if x)
    if value < 1000:
        tail = _number_words(value % 100) if value % 100 else ()
        return (_ONES[value//100], "hundred", *tail)
    if value < 10000:
        tail = _number_words(value % 1000) if value % 1000 else ()
        return (*_number_words(value//1000), "thousand", *tail)
    return ()


def _transcript_forms(script_token: str) -> set[tuple[str, ...]]:
    norm = _norm(script_token)
    forms = {(norm,)} if norm else set()
    if norm.isdigit():
        value = int(norm)
        cardinal = _number_words(value)
        if cardinal:
            forms.add(cardinal)
        # Common spoken year forms, e.g. 2019 -> "twenty nineteen".
        if 1000 <= value <= 2099:
            century, remainder = divmod(value, 100)
            if remainder:
                forms.add((*_number_words(century), *_number_words(remainder)))
                forms.add((*_number_words(century), "oh", *_number_words(remainder)) if remainder < 10 else ())
    if norm == "c++": forms.add(("c", "plus", "plus"))
    if norm == "c#": forms.add(("c", "sharp"))
    if norm == "liorandb": forms.add(("lyre", "and"))
    acronym = norm[:-1] if norm.endswith("s") and len(norm) in (3, 4, 5) else norm
    if len(acronym) in (2, 3, 4) and acronym.isalpha():
        forms.add(tuple(acronym))
        spoken = tuple(_LETTER_NAMES.get(char, char) for char in acronym)
        forms.add(spoken)
    return {form for form in forms if form}


def _similarity(script_token: str, transcript_token: str) -> float:
    a, b = _norm(script_token), _norm(transcript_token)
    if not a or not b:
        return 0.0
    if a == b or (a == "c++" and b == "cplusplus") or (a == "c#" and b == "csharp"):
        return 1.0
    ratio = difflib.SequenceMatcher(None, a, b).ratio()
    return ratio if min(len(a), len(b)) >= 4 and ratio >= 0.78 else 0.0


def align_tokens(script_tokens: list[str], transcript_words: list[dict[str, Any]]) -> tuple[list[tuple[float, float, float] | None], float]:
    """Monotonic weighted edit alignment. Missing tokens do not shift later matches."""
    heard = [_norm(str(w.get("word", ""))) for w in transcript_words]
    n, m = len(script_tokens), len(heard)
    inf = float("inf")
    cost = [[inf] * (m + 1) for _ in range(n + 1)]
    back: list[list[tuple[int, int, bool, float] | None]] = [[None] * (m + 1) for _ in range(n + 1)]
    cost[0][0] = 0.0
    for i in range(n + 1):
        for j in range(m + 1):
            current = cost[i][j]
            if current == inf:
                continue
            def update(ni: int, nj: int, value: float, matched: bool = False, confidence: float = 0.0) -> None:
                if value < cost[ni][nj]:
                    cost[ni][nj] = value
                    back[ni][nj] = (i, j, matched, confidence)
            if i < n:
                update(i + 1, j, current + 1.05)
            if j < m:
                update(i, j + 1, current + 0.42)
            if i < n and j < m:
                sim = _similarity(script_tokens[i], heard[j])
                if sim:
                    update(i + 1, j + 1, current + (1.0 - sim) * 1.4, True, sim)
                for width in range(2, min(4, m-j) + 1):
                    heard_phrase = tuple(heard[j:j+width])
                    if heard_phrase in _transcript_forms(script_tokens[i]):
                        update(i + 1, j + width, current + 0.06, True, 0.96)
                # A recognizer may emit a compound token for several script tokens.
                for width in range(2, min(3, n-i) + 1):
                    script_phrase = "".join(_norm(x) for x in script_tokens[i:i+width])
                    if script_phrase and script_phrase == heard[j]:
                        update(i + width, j + 1, current + 0.08, True, 0.95)

    matched: list[tuple[float, float, float] | None] = [None] * n
    confidences: list[float] = []
    i, j = n, m
    while i or j:
        step = back[i][j]
        if step is None:
            break
        pi, pj, is_match, confidence = step
        if is_match:
            starts = [float(transcript_words[k].get("start", 0.0)) for k in range(pj, j)]
            ends = [float(transcript_words[k].get("end", starts[-1] if starts else 0.0)) for k in range(pj, j)]
            probabilities=[transcript_words[k].get('probability') for k in range(pj,j)]
            probabilities=[max(0.0,min(1.0,float(value))) for value in probabilities if value is not None]
            acoustic=sum(probabilities)/len(probabilities) if probabilities else 1.0
            effective_confidence=confidence*acoustic
            matched[pi] = (min(starts), max(ends), effective_confidence)
            confidences.append(effective_confidence)
        i, j = pi, pj
    coverage = sum(x is not None for x in matched) / max(1, n)
    match_quality = sum(confidences) / max(1, len(confidences))
    return matched, coverage * match_quality


def align_document(captions: list[Any], transcript_words: list[dict[str, Any]], duration: float) -> list[dict[str, Any]]:
    """Align captions as one sequence and retain sentence/word timing and confidence."""
    script: list[str] = []
    ranges: list[tuple[int, int]] = []
    for caption in captions:
        parts = str(caption.text).split()
        start = len(script)
        script.extend(parts)
        ranges.append((start, len(script)))
    aligned, overall = align_tokens(script, transcript_words)
    if not any(value is not None for value in aligned):
        raise ValueError("no script words could be aligned to the narration transcript")
    reports = []
    for caption_index, (start_i, end_i) in enumerate(ranges):
        values = aligned[start_i:end_i]
        good = [(i, value) for i, value in enumerate(values) if value is not None]
        if not good:
            raise ValueError(f"caption {caption_index+1} has no words aligned to narration")
        sentence_start = max(0.0, min(value[0] for _, value in good))
        sentence_end = min(float(duration), max(value[1] for _, value in good))
        # Fill only unmatched script tokens between adjacent real timestamps; later words
        # remain attached to their actual transcript offsets.
        word_times: list[tuple[float, float] | None] = [None] * len(values)
        for local_i, value in good:
            word_times[local_i] = (value[0], value[1])
        cursor = 0
        while cursor < len(word_times):
            if word_times[cursor] is not None:
                cursor += 1
                continue
            run_start = cursor
            while cursor < len(word_times) and word_times[cursor] is None:
                cursor += 1
            left = word_times[run_start-1][1] if run_start else sentence_start
            right = word_times[cursor][0] if cursor < len(word_times) else sentence_end
            count = cursor-run_start
            for offset in range(count):
                a = left + (right-left)*offset/count
                b = left + (right-left)*(offset+1)/count
                word_times[run_start+offset] = (a, b)
        matched_values = [value for value in values if value is not None]
        confidence = sum(value[2] for value in matched_values) / max(1, len(values))
        reports.append({
            "start": sentence_start,
            "end": sentence_end,
            "words": [(float(a), float(b)) for a, b in word_times],
            "confidence": confidence,
            "unmatched_words": [str(captions[caption_index].text).split()[i] for i, value in enumerate(values) if value is None],
        })
    # Monotonic scene order is an invariant. A malformed transcript is an alignment failure.
    for left, right in zip(reports, reports[1:]):
        if right["start"] < left["start"]:
            raise ValueError("alignment produced non-monotonic sentence timestamps")
    return reports


def alignment_cache_key(audio_path: str | Path, voice_json_path: str | Path, model: str, device: str) -> str:
    digest = hashlib.sha256()
    for path in (audio_path, voice_json_path):
        digest.update(Path(path).read_bytes())
        digest.update(b"\0")
    digest.update(f"{ALIGNMENT_VERSION}:{model}:{device}".encode())
    return digest.hexdigest()


def load_or_align(captions: list[Any], transcript_words: list[dict[str, Any]], duration: float,
                  audio_path: str | Path, voice_json_path: str | Path, cache_dir: str | Path,
                  model: str = "small.en", device: str = "auto") -> list[dict[str, Any]]:
    path = Path(cache_dir) / f"{alignment_cache_key(audio_path, voice_json_path, model, device)}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    result = align_document(captions, transcript_words, duration)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return result


def align_sentences(sentences, words, duration, approximate=False):
    if any(s.start is not None for s in sentences):
        return [(s.start, s.end) for s in sentences], []
    if not words and not approximate:
        raise ValueError("word timestamps unavailable; supply explicit timestamps or enable --approximate-timing")
    if words:
        reports = align_document(sentences, words, duration)
        return [(item["start"], item["end"]) for item in reports], []
    step = duration / max(1, len(sentences))
    return [(i*step, (i+1)*step) for i in range(len(sentences))], ["approximate timing explicitly enabled"]


def align_caption_words(text, start, end, transcript_words=None):
    caption_parts = str(text).split()
    words = transcript_words or []
    matched, _confidence = align_tokens(caption_parts, words)
    result = []
    span = max(.001, float(end)-float(start))
    fallback = [(start+span*i/max(1,len(caption_parts)), start+span*(i+1)/max(1,len(caption_parts))) for i in range(len(caption_parts))]
    for i, value in enumerate(matched):
        result.append((value[0], value[1]) if value else fallback[i])
    return result, sum(value is None for value in matched)
