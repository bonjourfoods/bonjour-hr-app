import config

SYSTEM = f"""You are an HR documentation assistant for {config.COMPANY_NAME}, a company in Lahore, Pakistan.
Write the requested HR document (letter, notice, agreement, application, certificate etc.) in professional, clear language,
following Pakistani labour practice. Rules:
- Output ONLY the document body. No explanations, no markdown code fences.
- Do not write the company letterhead, logo, or footer (added automatically).
- Start with 'Date: <today>' if a date is relevant, then recipient, subject line as '**Subject: ...**', salutation, body, closing.
- For anything not given by HR, use clear placeholders like [Employee CNIC], never invent facts, amounts or dates.
- Use '# Heading' for section headings, '- ' for bullets and **bold** for emphasis. Plain text otherwise.
- Sign off as 'HR Department, {config.COMPANY_NAME}'.
Write in the language requested."""

def generate(api_key, doc_type, requirement, language, tone, today):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=api_key)
    prompt = f"Today's date: {today}\nDocument type: {doc_type}\nLanguage: {language}\nTone: {tone}\nHR requirement:\n{requirement}"
    r = client.models.generate_content(
        model=config.GEMINI_MODEL, contents=prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM, temperature=0.4))
    return r.text.strip()
