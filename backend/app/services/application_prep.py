
from app.services.llm_service import complete_json_with_status


async def prepare_application(
    profile: dict,
    resume_text: str,
    job: dict,
) -> dict:

    prompt = (
        "Prepare truthful application materials using only supplied "
        "candidate facts. "
        "Do not invent employers, dates, skills, certifications, "
        "metrics, or outcomes. "
        "Tailor the resume by reordering and emphasizing existing facts "
        "only; preserve all factual details. "
        "Return JSON keys tailored_summary, tailored_resume, cover_letter. "
        "The tailored_resume must be a complete editable resume text, "
        "not just a summary."
    )

    user = (
        f"CANDIDATE PROFILE:\n{profile}\n"
        f"SOURCE RESUME:\n{resume_text[:22000]}\n"
        f"JOB:\n{job}"
    )

    result, generation = await complete_json_with_status(prompt, user)

    required_fields = (
        "tailored_summary",
        "tailored_resume",
        "cover_letter",
    )

    # Require all three fields to be non-empty strings.
    valid_result = (
        isinstance(result, dict)
        and all(
            isinstance(result.get(field), str)
            and bool(result[field].strip())
            for field in required_fields
        )
    )

    if valid_result:
        result["generation"] = generation
        return result

    if generation["mode"] == "ai":
        generation.update({
            "mode": "fallback",
            "fallback_used": True,
            "fallback_reason": "AI response missing required application fields",
        })

    return {
        "tailored_summary": profile.get("summary", ""),
        "tailored_resume": resume_text,
        "cover_letter": (
            "AI cover-letter generation was unavailable. "
            "This is a safe fallback; review and edit it before using it."
        ),
        "generation": generation,
    }
