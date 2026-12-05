"""Ask the configured AI provider for quiz and final-exam questions."""

import json
import re
import urllib.error
import urllib.request

from django.conf import settings

MIN_QUIZ = 10
MIN_FINAL_EXAM = 30
OPTIONS_PER_QUESTION = 4
PROMPT_CHAR_BUDGET = 180_000

MINIMUMS = {"quiz": MIN_QUIZ, "final_exam": MIN_FINAL_EXAM}

# Questions about the document itself are useless to a learner, so drop them.
META_QUESTION = re.compile(
    r"\bsection\s+S\d+\b"
    r"|\bsection identifier\b"
    r"|\bsection titled\b"
    r"|\bin the course material\b"
    r"|\bthe course material (is|contains|uses)\b"
    r"|\bthe document (is|contains|uses|format)",
    re.IGNORECASE,
)


class GenerationError(Exception):
    """Question generation failed or produced too few usable questions."""


def generate_question_sets(sections):
    """Return (questions, coverage) for both a quick quiz and a final exam."""
    quiz = _generate_kind(sections, "quiz", MIN_QUIZ)
    final = _generate_kind(sections, "final_exam", MIN_FINAL_EXAM)
    questions = quiz + final
    return questions, build_coverage(sections, questions)


def ai_is_configured():
    provider = getattr(settings, "AI_PROVIDER", "gemini")
    if provider == "nvidia":
        return bool(getattr(settings, "NVIDIA_API_KEY", ""))
    return bool(getattr(settings, "GEMINI_API_KEY", ""))


def build_coverage(sections, questions):
    rows = []
    for section in sections:
        quiz = sum(
            1
            for question in questions
            if question["kind"] == "quiz" and question["section"] == section["id"]
        )
        final = sum(
            1
            for question in questions
            if question["kind"] == "final_exam"
            and question["section"] == section["id"]
        )
        rows.append(
            {
                "id": section["id"],
                "title": section["title"],
                "quiz": quiz,
                "final": final,
            }
        )
    covered = sum(1 for row in rows if row["quiz"] or row["final"])
    return {"rows": rows, "covered": covered, "total": len(rows)}


def _generate_kind(sections, kind, count):
    label = "quick quiz" if kind == "quiz" else "comprehensive final exam"
    by_id = {section["id"]: section for section in sections}
    batch_size = 10 if kind == "quiz" else 12
    batches = max(1, -(-count // batch_size))
    questions = []
    last_error = None

    for group in _section_groups(sections, batches):
        for _attempt in range(2):
            prompt = _prompt(
                group,
                kind,
                batch_size,
                label,
                exclude=[question["text"] for question in questions],
            )
            try:
                raw = _call_model(prompt)
                questions = _dedupe(questions + _parse(raw, kind, by_id))
                break
            except GenerationError as exc:
                last_error = exc

    if len(questions) < count:
        prompt = _prompt(
            sections,
            kind,
            count - len(questions),
            label,
            exclude=[question["text"] for question in questions],
        )
        try:
            raw = _call_model(prompt)
            questions = _dedupe(questions + _parse(raw, kind, by_id))
        except GenerationError as exc:
            last_error = exc

    if len(questions) < count:
        if last_error is not None and not questions:
            raise last_error
        raise GenerationError(
            f"The AI model returned {len(questions)} usable "
            f"{kind.replace('_', ' ')} questions but {count} are required. "
            "Try generating again."
        )
    return questions[:count]


def _section_groups(sections, groups):
    """Split sections into contiguous groups so each batch covers new material."""
    if groups <= 1 or len(sections) <= 1:
        return [sections]
    result = []
    total = len(sections)
    for index in range(groups):
        start = round(index * total / groups)
        end = round((index + 1) * total / groups)
        if end > start:
            result.append(sections[start:end])
    return result or [sections]


def _prompt(sections, kind, count, label, exclude=None):
    focus = (
        "a short knowledge-check quiz after the lessons"
        if kind == "quiz"
        else "a comprehensive final exam that covers the whole course"
    )
    lines = [
        "You are an exam author for an online course.",
        f"Write exactly {count} multiple-choice questions for {focus}.",
        "",
        "Rules:",
        "- Ground every question in the course material below. Never invent facts.",
        "- Spread the questions across the whole document: beginning, middle and end.",
        "- Each question must have exactly 4 options and exactly one correct answer.",
        "- Distractors should be plausible but clearly wrong.",
        "- Mix recall, understanding and application questions.",
        "- Ask only about the subject the material teaches (for example Python, "
        "maths or English). Never ask about section numbers, section titles, the "
        "document, its formatting, or the course material itself.",
        '- Set "section" to the section id the question comes from (for example "S3"). '
        "This is metadata for the teacher; never mention it inside the question text.",
        "- Return JSON only, in this shape:",
        '{"questions": [{"section": "S3", "question": "...", '
        '"options": ["...", "...", "...", "..."], "correct": 0}]}',
        'where "correct" is the zero-based index of the right option.',
        "",
        f"Task: {label}.",
    ]
    if exclude:
        lines.append("")
        lines.append("Do not repeat or paraphrase any of these existing questions:")
        lines.extend(f"- {text}" for text in exclude[:60])

    lines.append("")
    lines.append("Course material, split into numbered sections:")
    used = 0
    included = 0
    for section in sections:
        block = f"### {section['id']}: {section['title']}\n{section['text']}\n"
        if used + len(block) > PROMPT_CHAR_BUDGET:
            break
        lines.append(block)
        used += len(block)
        included += 1
    if included < len(sections):
        lines.append(
            f"({len(sections) - included} later sections were omitted "
            "because the document is very long.)"
        )
    return "\n".join(lines)


def _call_model(prompt):
    """Send the prompt to the configured AI provider."""
    provider = getattr(settings, "AI_PROVIDER", "gemini")
    if provider == "nvidia":
        return _call_nvidia(prompt)
    return _call_gemini(prompt)


def _call_gemini(prompt):
    key = getattr(settings, "GEMINI_API_KEY", "")
    if not key:
        raise GenerationError(
            "No Gemini API key is configured. Add GEMINI_API_KEY to your "
            "environment or .env file."
        )
    model = getattr(settings, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    base = getattr(
        settings,
        "GEMINI_API_URL",
        "https://generativelanguage.googleapis.com/v1beta",
    )
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.4,
        },
    }
    request = urllib.request.Request(
        f"{base}/models/{model}:generateContent",
        data=json.dumps(payload).encode("utf-8"),
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise GenerationError(
                "Gemini's rate limit was reached. Wait a minute and try again."
            ) from None
        if exc.code in (400, 401, 403):
            raise GenerationError(
                "Gemini rejected the API key or the request. "
                "Check GEMINI_API_KEY and GEMINI_MODEL."
            ) from None
        raise GenerationError(
            f"Gemini could not answer right now (HTTP {exc.code}). Try again."
        ) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        raise GenerationError(
            "The AI request timed out or could not reach Gemini. "
            "Check your connection and try again."
        ) from None

    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        raise GenerationError("Gemini returned an empty answer. Try again.") from None


def _call_nvidia(prompt):
    key = getattr(settings, "NVIDIA_API_KEY", "")
    if not key:
        raise GenerationError(
            "No NVIDIA API key is configured. Add NVIDIA_API_KEY to your "
            "environment or .env file."
        )
    model = getattr(
        settings, "NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"
    )
    base = getattr(
        settings, "NVIDIA_API_URL", "https://integrate.api.nvidia.com/v1"
    )
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You author exam questions. Reply with JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 32768,
    }
    request = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise GenerationError(
                "The AI provider's rate limit was reached. Wait a minute and "
                "try again."
            ) from None
        if exc.code in (401, 403):
            raise GenerationError(
                "NVIDIA rejected the API key. Check NVIDIA_API_KEY."
            ) from None
        if exc.code == 404:
            raise GenerationError(
                "NVIDIA could not find that model. Check NVIDIA_MODEL."
            ) from None
        raise GenerationError(
            f"NVIDIA could not answer right now (HTTP {exc.code}). Try again."
        ) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        raise GenerationError(
            "The AI request timed out or could not reach NVIDIA. "
            "Check your connection and try again."
        ) from None

    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        content = None
    if not content:
        raise GenerationError("The AI model returned an empty answer. Try again.")
    return content


def _load_json(text):
    """Parse JSON, tolerating prose or code fences around the object."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        return None
    candidate = text[start : end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


def _parse(raw, kind, by_id):
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    data = _load_json(text)
    if data is None:
        raise GenerationError(
            "The AI model returned an answer that was not valid JSON. "
            "Try again."
        )

    items = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []

    questions = []
    for item in items:
        if not isinstance(item, dict):
            continue
        question_text = str(item.get("question") or item.get("text") or "").strip()
        options = item.get("options") or item.get("choices") or []
        if not question_text or not isinstance(options, list):
            continue
        if META_QUESTION.search(question_text):
            continue

        cleaned = []
        correct_flag = None
        for index, option in enumerate(options):
            if isinstance(option, dict):
                cleaned.append(str(option.get("text") or "").strip())
                if option.get("is_correct"):
                    correct_flag = index
            else:
                cleaned.append(str(option).strip())
        cleaned = [option for option in cleaned if option]
        if len(cleaned) != OPTIONS_PER_QUESTION:
            continue

        correct = item.get("correct")
        if isinstance(correct, str) and correct.strip().isdigit():
            correct = int(correct)
        if correct is None:
            correct = correct_flag
        if (
            isinstance(correct, bool)
            or not isinstance(correct, int)
            or not 0 <= correct < len(cleaned)
        ):
            continue

        section = str(item.get("section") or "").strip()
        title = by_id.get(section, {}).get("title", "")
        questions.append(
            {
                "kind": kind,
                "text": question_text[:400],
                "section": section if section in by_id else "",
                "section_title": title[:200],
                "choices": [
                    {"text": option[:300], "is_correct": index == correct}
                    for index, option in enumerate(cleaned)
                ],
            }
        )
    return questions


def _dedupe(questions):
    seen = set()
    unique = []
    for question in questions:
        key = question["text"].strip().lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(question)
    return unique
