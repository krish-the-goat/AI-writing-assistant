import logging
from google import genai
from google.genai import types
from config import settings

logger = logging.getLogger(__name__)

# Initialize Gemini client
client = genai.Client(api_key=settings.GEMINI_API_KEY)

async def generate_content_stream(prompt: str, content_type: str, tone: str, word_count: int):
    """
    Generate content using Google Gemini API with streaming.
    Returns an async generator yielding text chunks.
    """

    system_instruction = f"""
    You are an expert AI writing assistant. Your task is to generate high-quality content.
    
    Requirements:
    - Content Type: {content_type}
    - Tone: {tone}
    - Approximate Length: {word_count} words
    
    Ensure the output strictly follows the requested tone and format. 
    For blog posts, use markdown formatting. 
    For LinkedIn posts, use appropriate emojis and spacing.
    For emails, include a subject line and professional sign-off.
    """

    try:
        logger.info("Generating content: type=%s, tone=%s, words=%d", content_type, tone, word_count)

        # Use gemini-2.5-flash as the standard fast text model
        response_stream = await client.aio.models.generate_content_stream(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.7,
            )
        )

        async for chunk in response_stream:
            if chunk.text:
                yield chunk.text

    except Exception as e:
        logger.error("AI generation failed: %s", str(e), exc_info=True)
        yield f"[Error] Content generation failed. Please try again."
