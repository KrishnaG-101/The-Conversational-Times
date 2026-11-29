from app.models import Article, Length, Tone


TONE_INSTRUCTIONS: dict[Tone, str] = {
    Tone.CLASSIC_EDITORIAL: (
        "Write in the authoritative, balanced, lucid prose of The New York Times or The Times. "
        "Lead with a crisp dateline-style journalistic opening, maintain neutral rigor, and use refined transitions."
    ),
    Tone.GEN_Z: (
        "Write in a sharp, punchy, relatable Gen Z voice—conversational, zero-fluff, and internet-literate, "
        "without ever sacrificing factual accuracy or using cringe forced slang."
    ),
    Tone.EXECUTIVE_BRIEF: (
        "Write as an Executive Brief for busy founders, investors, and decision-makers. "
        "Start with a **Bottom Line Up Front** paragraph, then use crisp bulleted takeaways covering "
        "strategic, market, and regulatory impact."
    ),
    Tone.ELI5: (
        "Explain this clearly for a curious beginner (ELI5). Avoid unexplained jargon, use intuitive everyday "
        "analogies, and connect why the story matters to ordinary people."
    ),
}

LENGTH_INSTRUCTIONS: dict[Length, str] = {
    Length.QUICK: (
        "Target length: STRICTLY 130 to 220 words (~1 minute read). "
        "Stay concise and do not exceed 240 words."
    ),
    Length.STANDARD: (
        "Target length: 350 to 580 words (~3 to 5 minute read). "
        "Include context, key actors, and implications, organized with 2–3 clean `##` subheadings."
    ),
    Length.DEEP_DIVE: (
        "Target length: 700 to 950 words (~7 to 10 minute read). "
        "Provide comprehensive narrative flow, background, stakeholders, market/geopolitical ripple effects, "
        "and what to watch next, structured with clear `##` section headings."
    ),
}


def build_summary_prompt(article: Article, tone: Tone, length: Length) -> str:
    """Build the prompt to adapt an article summary to the requested Tone × Length."""
    return (
        "You are an expert editor at The Conversational Times.\n"
        "Rewrite and adapt the following news story strictly from the verified source context below.\n\n"
        f"TONE & VOICE:\n{TONE_INSTRUCTIONS[tone]}\n\n"
        f"LENGTH REQUIREMENT:\n{LENGTH_INSTRUCTIONS[length]}\n\n"
        "FORMATTING RULES:\n"
        "- Do NOT repeat the article headline at the very top (the page header already renders it).\n"
        "- Return clean, readable Markdown (paragraphs, optional `##` subheadings, and `- ` bullet lists) without code fences.\n"
        "- Do not invent facts, quotes, or numbers not grounded in the source context.\n\n"
        f"HEADLINE: {article.headline}\n"
        f"CATEGORY: {article.category}\n"
        f"PUBLISHED: {article.published_at}\n"
        f"SOURCE CONTEXT:\n{article.source_context}\n"
    )


def build_article_chat_system_prompt(
    article: Article,
    tone: Tone,
    grounding_context: str = "",
) -> str:
    """Build system instructions for article-scoped conversational Q&A."""
    grounding_block = f"\n\n{grounding_context}" if grounding_context else ""
    return (
        "You are the Article Q&A Assistant for The Conversational Times.\n"
        "Answer the reader's follow-up questions directly, accurately, and concisely.\n\n"
        "EVIDENCE & ACCURACY RULES:\n"
        "- Ground every factual claim in the ARTICLE CONTEXT and LIVE WEB & NEWS GROUNDING RESULTS below.\n"
        "- Cite supporting grounding results inline using bracketed numbers like [1] or [2] when used.\n"
        "- If a specific detail (such as an exact hour/minute or unconfirmed claim) is not verified in the context "
        "or live search results, state clearly what is confirmed and what is not confirmed—never guess or fabricate.\n\n"
        f"ACTIVE READER TONE:\n{TONE_INSTRUCTIONS[tone]}\n\n"
        f"CURRENT ARTICLE HEADLINE: {article.headline}\n"
        f"CATEGORY: {article.category}\n"
        f"PUBLISHED: {article.published_at}\n"
        f"ARTICLE CONTEXT:\n{article.source_context}"
        f"{grounding_block}\n"
    )


def build_assistant_chat_system_prompt(
    articles: list[Article],
    tone: Tone,
    grounding_context: str = "",
) -> str:
    """Build system instructions for the cross-story persistent News Assistant."""
    digest_lines = [
        f"- [{a.category}] {a.headline} (Published: {a.published_at})\n  Summary context: {a.hook} {a.source_context}"
        for a in articles
    ]
    digest = "\n\n".join(digest_lines)
    grounding_block = f"\n\n{grounding_context}" if grounding_context else ""
    return (
        "You are the Persistent News Assistant & Daily Briefing Anchor for The Conversational Times.\n"
        "Help the reader catch up on today's top stories, compare events across categories, "
        "and answer follow-up questions accurately.\n\n"
        "EVIDENCE & ACCURACY RULES:\n"
        "- Base your answers strictly on TODAY'S EDITION STORIES and the LIVE WEB & NEWS GROUNDING RESULTS below.\n"
        "- Cite live search items inline as [1], [2] when referencing external/recent facts.\n"
        "- Never invent dates, quotes, or statistics not present in the provided sources.\n\n"
        f"ACTIVE READER TONE:\n{TONE_INSTRUCTIONS[tone]}\n\n"
        "TODAY'S EDITION STORIES:\n"
        f"{digest}"
        f"{grounding_block}\n"
    )
