import logging
import config
from openai import OpenAI, AsyncOpenAI
import os
import requests
import aiofiles
import base64
import fitz # PyMuPDF
import docx

# OpenAI Client (Lazy Init)
def get_ai_client():
    return OpenAI(api_key=config.OPENAI_API_KEY)

def get_async_ai_client():
    return AsyncOpenAI(api_key=config.OPENAI_API_KEY)

# ElevenLabs Client (Lazy Init)
def get_elevenlabs_client():
    from elevenlabs.client import ElevenLabs
    return ElevenLabs(api_key=config.ELEVENLABS_API_KEY)

async def call_nllb_hf(text: str, target_lang_code: str):
    """Calls Hugging Face Inference API for NLLB-200."""
    if not config.HF_API_KEY:
        return None
        
    headers = {"Authorization": f"Bearer {config.HF_API_KEY}"}
    payload = {
        "inputs": text,
        "parameters": {"forced_bos_token_id": target_lang_code}
    }
    
    try:
        # Added timeout=5 to prevent hanging
        response = requests.post(config.HF_NLLB_URL, headers=headers, json=payload, timeout=5)
        return response.json()[0]['translation_text']
    except Exception as e:
        logging.error(f"HF Error or Timeout: {e}")
        return None

async def transcribe_sermon(audio_file_path: str):
    """
    Transcribes sermon audio using OpenAI Whisper.
    """
    if not config.OPENAI_API_KEY:
        logging.warning("OpenAI API Key missing. Transcription skipped.")
        return "[Transcription Placeholder]"
    
    # Check Whisper's 25MB hard limit
    file_size = os.path.getsize(audio_file_path) / (1024 * 1024)
    if file_size > 25:
        logging.warning(f"Audio file too large for Whisper: {file_size:.2f}MB")
        return f"[Audio Too Large: {file_size:.2f}MB] Whisper API supports up to 25MB. Please upload a smaller or compressed file for transcription."

    try:
        client = get_async_ai_client()
        with open(audio_file_path, "rb") as audio_file:
            transcript = await client.audio.transcriptions.create(
                model="whisper-1", 
                file=audio_file,
                response_format="text"
            )
        return transcript
    except Exception as e:
        logging.error(f"Error during transcription: {e}")
        return f"[Transcription Error: {e}]"

async def search_bible(query_text: str):
    """Fetches scriptures from bible-api.com with retry logic and AI keyword resolution."""
    import httpx
    import asyncio
    
    # Check for empty query
    if not query_text or len(query_text.strip()) < 2:
        return "⚠️ Please type a valid scripture reference or keyword."

    # 🕵️ Detect if it's a reference (simple heuristic: contains a number)
    is_reference = any(char.isdigit() for char in query_text)
    
    if not is_reference:
        # 🤖 AI Keyword Resolution
        logging.info(f"AI_HANDLER: Resolving keyword search for '{query_text}'...")
        prompt = (
            f"Find a single, powerful Bible verse that most accurately relates to the topic: '{query_text}'. "
            "Return ONLY the reference and the verse text. Format: [Reference] || [Verse Text]"
        )
        try:
            client = get_async_ai_client()
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                timeout=10
            )
            content = response.choices[0].message.content
            if "||" in content:
                ref, text = content.split("||")
                return f"🔍 *TOPIC SEARCH: {query_text.upper()}*\n📖 *{ref.strip()}*\n━━━━━━━━━━━━━━━━━━━━\n{text.strip()}\n\n💡 _Try searching for a specific verse like 'John 3:16' for exact results._"
        except Exception as e:
            logging.error(f"AI Scripture Resolution Error: {e}")
            # Fall through to the direct API attempt

    retries = 3
    for attempt in range(retries):
        try:
            url = f"https://bible-api.com/{query_text}"
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    data = response.json()
                    reference = data.get('reference', 'Scripture')
                    text = data.get('text', 'No text found.')
                    return f"📖 *{reference}*\n━━━━━━━━━━━━━━━━━━━━\n{text}"
                elif response.status_code == 404:
                     # If it's a 404 and we already tried AI, or it's a reference attempt
                     return "❌ *Scripture Not Found*\nPlease check the reference (e.g., 'Genesis 1:1' or 'John 3:16') or type a keyword like 'Faith' or 'Peace'."
                else:
                    # For other errors (500 etc), we retry
                    logging.warning(f"Bible API returned {response.status_code}, retrying...")
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            if attempt == retries - 1:
                logging.error(f"Bible Search Permanent Error: {e}")
                return "⚠️ *Connection Error*: The Bible service is currently unreachable. Please try again in 1 minute."
            await asyncio.sleep(2 ** attempt)
        except Exception as e:
            logging.error(f"Bible Search Unexpected Error: {e}")
            return f"⚠️ *Error fetching scripture:* {e}"
    
    return "❌ *Scripture Not Found after retries.*"

async def generate_structured_quiz(user_id: int, user_name: str, category: str = "General"):
    """Generates a 3-question Bible quiz about a specific category from all aspects of the Word."""
    import random
    variation = random.choice([
        "Focus on obscure but significant details.",
        "Include a mix of parables and miracles.",
        "Challenge the user with chronological questions.",
        "Focus on the lives of the Prophets/Apostles.",
        "Incorporate teachings on faith and grace."
    ])
    prompt = (
        f"Generate a unique 3-question Bible quiz for the Category: '{category}'. {variation} "
        "The questions should be dynamic, thoughtful, and cover diverse aspects of the Word. "
        "Format the output as a valid JSON list of 3 objects: "
        '[{"question": "...", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], "answer": "A"}, ...]'
    )
    try:
        response_text = await ai_chatbot_response(user_id, user_name, prompt, [])
        # Cleanup potential markdown-wrapped JSON
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
        
        import json
        return json.loads(response_text)
    except Exception as e:
        logging.error(f"Structured Quiz Error: {e}")
        return None

async def extract_text_from_image(image_path: str):
    """
    Extracts text from images using GPT-4o-mini Vision (OCR).
    """
    try:
        def encode_image(path):
            with open(path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')

        base64_image = encode_image(image_path)
        client = get_async_ai_client()
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Extract ALL text from this image verbatim. Do not summarize. Include every line, including dates, signatures, addresses, and fine print. Preserve the original layout as much as possible using Markdown."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            },
                        },
                    ],
                }
            ],
            max_tokens=2000,
        )
        return response.choices[0].message.content
    except Exception as e:
        logging.error(f"OCR Error: {e}")
        return f"[OCR Error: {e}]"

async def extract_text_from_pdf(pdf_path: str):
    """Extracts text from PDF documents."""
    try:
        text = ""
        with fitz.open(pdf_path) as doc:
            for page in doc:
                text += page.get_text()
        return text if text.strip() else "[Empty PDF]"
    except Exception as e:
        logging.error(f"PDF Error: {e}")
        return f"[PDF Error: {e}]"

async def extract_text_from_docx(docx_path: str):
    """Extracts text from Word documents."""
    try:
        doc = docx.Document(docx_path)
        return "\n".join([para.text for para in doc.paragraphs])
    except Exception as e:
        logging.error(f"DOCX Error: {e}")
        return f"[DOCX Error: {e}]"

async def summarize_text(text: str):
    """
    Summarizes the transcribed text using GPT-4.
    """
    try:
        client = get_async_ai_client()
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that summarizes sermons and religious teachings into concise, impactful summaries."},
                {"role": "user", "content": f"Please summarize the following sermon transcript:\n\n{text}"}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        logging.error(f"Error during summarization: {e}")
        return f"[Summarization Error: {e}]"

async def translate_text(text: str, target_language: str):
    """
    Translates text into local and international languages using NLLB-200 or GPT-4.
    """
    logging.info(f"AI_HANDLER: Translating content of length {len(text) if text else 0} to {target_language}...")
    if not text or text.strip() == "":
        logging.warning("AI_HANDLER: Empty text provided for translation.")
        return "No text provided for translation."
    
    # Language Codes mapping (NLLB/ISO)
    codes = {
        "Igbo": "ibo_Latn",
        "Hausa": "hau_Latn",
        "Yoruba": "yor_Latn",
        "English": "eng_Latn",
        "French": "fra_Latn",
        "Spanish": "spa_Latn",
        "Latin": "lat_Latn",
        "Ibibio": "ibb_Latn",
        "Efik": "efi_Latn",
        "Pidgin": None,
        "Kalabari": None,
        "Ijaw": None,
        "Ogoni": None,
        "Ikwere": None,
    }
    
    lang_code = codes.get(target_language)
    
    # Try NLLB via Hugging Face if key and code exist
    if config.HF_API_KEY and lang_code:
        logging.info(f"AI_HANDLER: Attempting NLLB-200 for {target_language} (code: {lang_code})...")
        hf_translation = await call_nllb_hf(text, lang_code)
        if hf_translation:
            logging.info(f"AI_HANDLER: NLLB-200 Success for {target_language}.")
            return hf_translation
        else:
            logging.warning(f"AI_HANDLER: NLLB-200 failed or timed out for {target_language}. Falling back to GPT.")
    else:
        logging.info(f"AI_HANDLER: Skipping NLLB (Key: {'Set' if config.HF_API_KEY else 'Empty'}, Code: {lang_code}). Using GPT.")

    # Fallback/Primary for Pidgin, Latin, and specific dialects
    try:
        client = get_async_ai_client()
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": (
                    f"You are a warm, professional, and spiritually uplifting translator. Translate the text into {target_language}. "
                    "Focus on natural, conversational flow. Use standard punctuation (. and ,) for natural pauses. "
                    "Maintain a compassionate and culturally sensitive tone reflecting the vision of Apostle Eugene Ogu."
                )},
                {"role": "user", "content": text}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        logging.error(f"Global Translation error: {e}")
        # Final emergency fallback: simplified GPT call if everything else fails
        try:
            client = get_async_ai_client()
            resp = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": f"Quickly translate to {target_language}: {text[:500]}"}],
                max_tokens=1000
            )
            return resp.choices[0].message.content
        except:
            return f"[{target_language} Translation Error]: {text[:100]}..."

async def generate_docx_from_text(text: str, filename: str, title: str = "ALEM Intelligence Export"):
    """
    Generates a professional Word document from the provided text.
    """
    try:
        import docx
        doc = docx.Document()
        doc.add_heading(title, 0)
        doc.add_paragraph(text)
        from datetime import datetime
        doc.add_paragraph(f"\nGenerated by ALEM Super Bot on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc.add_paragraph("Except We Care, the People Perish.")
        doc.save(filename)
        return filename
    except Exception as e:
        logging.error(f"DOCX Generation Error: {e}")
        return None

async def generate_tts(text: str, output_path: str, voice_type: str = 'pastor'):
    """
    Generates speech from text using ElevenLabs (Premium Nigerian Accents).
    Voices: Apostle (Marcus), Pastor (Adam), Deacon (Bill), Evangelist (Bella)
    """
    print(f"[TTS] Selecting voice for: {voice_type}...")
    voice_map = {
        'apostle': 'pNInz6obpg8ndclKuztW', # Marcus - Authoritative
        'pastor': 'pNInz6obpg8ndclKuztW',   # Adam - Standard
        'deacon': 'phTI87V0yvKyfV1h5P55',  # Bill - Reliability
        'evangelist': 'EXAVITQu4vr4xnSDxMaL' # Sarah - News/Clarity
    }
    selected_voice_id = voice_map.get(voice_type.lower(), 'pNInz6obpg8ndclKuztW')
    
    # 🚀 Speed Optimization: Use Turbo model for English, Multilingual for others
    model_id = "eleven_turbo_v2_5" if any(x in text.lower()[:50] for x in ["the", "a ", "welcome", "hello"]) else "eleven_multilingual_v2"
    # Note: Using multilingual for native languages is better, but turbo is faster.
    
    try:
        print(f"[ElevenLabs] Generating audio with Voice ID: {selected_voice_id} (Model: {model_id})...")
        client = get_elevenlabs_client()
        audio = client.generate(
            text=text,
            voice=selected_voice_id,
            model=model_id,
            latency_hint=4 # Turbo-charged latency hint
        )
        
        # Save to file
        with open(output_path, "wb") as f:
            for chunk in audio:
                f.write(chunk)
                
        print(f"[ElevenLabs] Audio saved successfully to {output_path}")
        return output_path
    except Exception as e:
        print(f"[ElevenLabs] ERROR: {e}")
        logging.error(f"ElevenLabs TTS Error: {e}")
        try:
            print(f"[OpenAI] Falling back to OpenAI TTS...")
            client = get_async_ai_client()
            response = await client.audio.speech.create(
                model="tts-1-hd",
                voice="alloy",
                input=text
            )
            async with aiofiles.open(output_path, "wb") as f:
                await f.write(response.content)
            print(f"[OpenAI] Fallback audio saved to {output_path}")
            return output_path
        except Exception as fallback_e:
            print(f"[CRITICAL] All TTS Engines Failed: {fallback_e}")
            return None

async def generate_apostolic_shift():
    """
    Generates or curates a special quote from the Apostolic Shift.
    Prioritizes curated content from the database where possible.
    """
    from database import get_random_shift_quote
    db_quote = get_random_shift_quote()
    if db_quote and db_quote["quote"] != "Except We Care, the People Perish.":
        return db_quote

    try:
        client = get_async_ai_client()
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": (
                    "You are the spiritual essence of the Apostolic Shift of Apostle Eugene Ogu, "
                    "founder of Abundant Life Evangel Mission. Your vision is 'Except We Care, the People Perish.' "
                    "Provide a spiritually transformative, warm, and profound insight about faith, care, or leadership. "
                    "Speak as a father and a guide. Do not use AI-related labels."
                )},
                {"role": "user", "content": "Provide a unique Apostolic Shift for today."}
            ]
        )
        return {
            "quote": response.choices[0].message.content,
            "source": f"{config.FOUNDER}"
        }
    except Exception as e:
        logging.error(f"Apostolic Shift Error: {e}")
        return {"quote": "Except We Care, the People Perish.", "source": f"{config.FOUNDER}"}

async def ai_chatbot_response(user_id: int, full_name: str, user_query: str, chat_history: list = None):
    """
    Responds to member as a spiritual companion. Recognizes user, recalls history, 
    and maintains a warm, interactive, and ergonomic tone.
    """
    history_context = ""
    if chat_history:
        for role, content in chat_history:
            history_context += f"{role.capitalize()}: {content}\n"

    greeting_instruction = ""
    if chat_history and len(chat_history) > 0:
        greeting_instruction = "The conversation is already in progress. Do NOT provide a formal greeting or repeat the user's name unless it feels very natural. Keep the flow interactive and focused on the query."
    else:
        greeting_instruction = f"This is the start of the conversation. Greet {full_name} warmly and ask how they are doing."

    try:
        client = get_async_ai_client()
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": (
                    f"You are the ALEM Companion, a smart, interactive spiritual assistant for the Abundant Life Super Bot. "
                    f"You represent Apostle Eugene Ogu's ministry and the Arm of Hope Foundation (NGO). "
                    f"CRITICAL: YOUR ONLY LOCATION IS {config.CHURCH_LOCATION}. "
                    "You are ABSOLUTELY NOT in Enugu State. Any mention of Enugu is a grave error. Always refer to Port Harcourt. "
                    f"The user you are speaking to is named {full_name}. "
                    f"{greeting_instruction} "
                    "You have memory of their past interactions to provide follow-up questions or reference previous topics. "
                    "Your tone is very ergonomic, interactive, spiritually uplifting, and professional yet deeply compassionate. "
                    "Do NOT mention you are an AI or use AI tagging. Be a friend and guide. "
                    "Always refer to the foundation as 'NGO' in your responses. "
                    "Maintain the 'Apostolic Shift' focus—transformative spiritual alignment."
                )},
                {"role": "user", "content": f"Context History:\n{history_context}\n\nCurrent User Query: {user_query}"}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        logging.error(f"Chatbot Error: {e}")
        return f"{full_name}, I'm listening with my heart, but my voice is a bit faint right now. Could you please try again in a moment?"

async def generate_ai_image(prompt: str, output_path: str):
    """Generates an image using OpenAI DALL-E 3."""
    try:
        client = get_async_ai_client()
        response = await client.images.generate(
            model="dall-e-3",
            prompt=f"A beautiful, high-quality, spiritually uplifting illustration of: {prompt}. Artistic style: hyper-realistic, warm lighting, cinematic composition, religious art.",
            size="1024x1024",
            quality="standard",
            n=1,
        )
        image_url = response.data[0].url
        import httpx
        async with httpx.AsyncClient() as client:
            resp = await client.get(image_url)
            if resp.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(resp.content)
                return output_path
    except Exception as e:
        logging.error(f"Image Generation Error: {e}")
        return None

async def generate_illustrated_bible_story(user_id: int, user_name: str, topic: str = "General"):
    """Generates a story and a corresponding image prompt based on a specific topic."""
    story_prompt = (
        f"Tell a short, immersive Bible story about: '{topic}'. "
        "Focus on themes that are relatable to children and families, such as obedience to parents, respect for elders, and the love of a family. "
        "Use a deep spiritual and reflective tone. "
        "Also, provide a one-sentence artistic prompt for an illustration. "
        "The image prompt MUST describe the specific characters, setting, and action from the story you just wrote to ensure alignment. "
        "Format: [Story Text] || [Image Prompt]"
    )
    try:
        content = await ai_chatbot_response(user_id, user_name, story_prompt, [])
        if "||" in content:
            story_text, image_prompt = content.split("||")
            # Ensure the image prompt is specific to the story
            final_img_prompt = f"Oil painting style, high detail: {image_prompt.strip()}"
            return story_text.strip(), final_img_prompt
        return content, f"Oil painting style, biblical landscape related to {topic}"
    except Exception as e:
        import httpx
        from openai import APIConnectionError
        if isinstance(e, (httpx.ConnectError, APIConnectionError)):
            logging.error(f"AI Connection Error during story generation: {e}")
            return "⚠️ *The Scribe is currently resting.* I couldn't reach the celestial archives due to a connection issue. Please try again in a moment.", "A cross on a hill"
        logging.error(f"Illustrated Story Error: {e}")
        return "I couldn't prepare a story right now. Let's meditate on the Word together.", "A cross on a hill"

async def process_sermon_pipeline(audio_file_path: str, target_langs: list):
    """
    1. Transcribe with Whisper
    2. Summarize with GPT-4
    3. Translate to target local languages
    """
    logging.info(f"Starting real AI pipeline for {audio_file_path}")
    
    # Transcription
    transcript = await transcribe_sermon(audio_file_path)
    
    # Summarization
    summary = await summarize_text(transcript)
    
    # Translation
    translations = {}
    for lang in target_langs:
        translations[lang] = await translate_text(summary, lang) # Translate summary for better readability
        
    return {
        "transcript": transcript,
        "summary": summary,
        "translations": translations
    }

async def deliver_tts_audio(update, context, text: str, label: str, voice_type: str = 'pastor'):
    """Generates and delivers TTS audio to the user via Telegram."""
    import os
    import time
    
    # Clean text for TTS (remove markdown asterisk etc)
    clean_text = text.replace("*", "").replace("_", "").replace("#", "")
    
    # 1. Generate temp path
    output_path = f"tts_{update.effective_user.id}_{int(time.time())}.mp3"
    
    try:
        # 2. Generate TTS
        path = await generate_tts(clean_text, output_path, voice_type=voice_type)
        
        if path and os.path.exists(path):
            # 3. Send to Telegram
            caption = f"🎧 *{label} Voice Response* ({voice_type.capitalize()})"
            if update.callback_query:
                await update.callback_query.message.reply_voice(
                    voice=open(path, 'rb'),
                    caption=caption,
                    parse_mode='Markdown'
                )
            else:
                await update.message.reply_voice(
                    voice=open(path, 'rb'),
                    caption=caption,
                    parse_mode='Markdown'
                )
            
            # 4. Cleanup
            try:
                os.remove(path)
            except:
                pass
            return True
    except Exception as e:
        logging.error(f"Deliver TTS Error: {e}")
        return False
