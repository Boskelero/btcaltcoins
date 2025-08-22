import base64
import openai
from django.conf import settings
from typing import Optional, Tuple

openai.api_key = settings.OPENAI_API_KEY  

def generate_tweet_text(*, prompt="", image_file=None, user_prompt=None, base_prompt=None):
    try:
        messages = [
            {
                "role": "system",
                "content": "You are a helpful assistant that creates tweet captions from images and user prompts."
            }
        ]

        if image_file:
            base64_image = base64.b64encode(image_file.read()).decode("utf-8")
            messages.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt or "Describe this image and create a tweet caption."},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
                ]
            })
        else:
            messages.append({
                "role": "user",
                "content": prompt or "Write a tweet based on this prompt."
            })

        response = openai.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            max_tokens=300,
            temperature=0.7
        )

        return response.choices[0].message.content.strip()

    except Exception as e:
        print("GPT Error:", str(e))  # 👈 log to console
        return None  # 👈 return None for error
