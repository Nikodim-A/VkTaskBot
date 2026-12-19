import json
import os
import requests
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.environ["GROQ_API_KEY"])


def parse_voice_to_json(audio_url: str, current_dt_str: str, day_of_week: str) -> dict:
    audio_bytes = requests.get(audio_url).content

    transcription = client.audio.transcriptions.create(
        file=("voice.mp3", audio_bytes), model="whisper-large-v3", language="ru"
    )
    spoken_text = transcription.text

    return parse_text_to_json(spoken_text, current_dt_str, day_of_week)



def parse_text_to_json(text: str, current_dt_str: str, day_of_week: str) -> dict:
    prompt = f"""
    Текущая дата: {current_dt_str}.
    Текущий день недели: {day_of_week}
    Разбери текст пользователя на поля для календаря и верни СТРОГО JSON с ключами:
    - "note": суть события (строка)
    - "event_at": дата и время события в формате "dd-mm-yy HH-MM"
    - "remind_at": дата и время напоминания в формате "dd-mm-yy HH-MM" (если не указано, сделай за 1 час до event_at)

    Текст пользователя: "{text}"
    """

    chat_completion = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )

    return json.loads(chat_completion.choices[0].message.content)

