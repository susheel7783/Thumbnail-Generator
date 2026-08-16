import base64
from openai import asyncOpenAI
from config import OPENAI_API_KEY

client=asyncOpenAI(api_key=OPENAI_API_KEY)

async def generate_thumbnail(prompt: str, style_prompt: str,headshot_url: str)->bytes:
    """
    Use responce API with gpt-image-2 as a built-in image generation model.
    pass the headshot_url directly as an input image
    return raw PNG bytes
    """
    full_prompt=(
        f"{style_prompt}\n\n"
        f"User request: {prompt}\n\n"
        "Important: The generated thumbnail must be prominently feature the Person"
        "shown in the provided reference headshot photo. Keep their likeness accurate."
    )
    response=await client.responses.create(
        model="gpt-4o",
        input=[
            {
                "role":"user",
                "content":[
                    {"type":"input_image","url":headshot_url},
                    {"type":"text","text":full_prompt}
                ]
            }
        ],
        tools=[
            {
                "type":"image_generation",
                "model":"gpt-image-2",
                "size":"1024x1024",
                "quality":"high",
                "output_format":"png"
            },

        ],
    )

    for item in response.output:
        if item.type=="image_generation_call and item.result":
            return base64.b64decode(item.result)
    raise RuntimeError("No image generated in the response.")    
            