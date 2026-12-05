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

class AIError(Exception):
    pass

def generate(api_key, doc_type, requirement, language, tone, today):
    from google import genai
    from google.genai import types, errors
    client = genai.Client(api_key=api_key)
    prompt = (f"Today's date: {today}\nDocument type: {doc_type}\nLanguage: {language}\n"
              f"Tone: {tone}\nHR requirement:\n{requirement}")
    last = None
    for model in config.GEMINI_MODELS:
        try:
            r = client.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(system_instruction=SYSTEM))
            if r.text:
                return r.text.strip()
        except errors.APIError as e:
            last = e
            if getattr(e, "code", None) in (400, 401, 403):
                msg = str(e).lower()
                if "api key" in msg or "api_key" in msg or e.code in (401, 403):
                    raise AIError("The Gemini API key is invalid or not permitted. Please check the key in Settings > Secrets.")
            continue
    code = getattr(last, "code", None)
    if code == 429:
        raise AIError("The free daily limit of the AI service has been reached. Please try again later.")
    raise AIError(f"The AI service is not available right now (code {code}). Please try again shortly.")
