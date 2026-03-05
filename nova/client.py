"""
Amazon Nova Bedrock client - unified interface for all Nova models.
"""
import boto3
import json
import base64
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")


def get_bedrock_client():
    """Return a boto3 Bedrock runtime client."""
    kwargs = {"region_name": AWS_REGION}
    if AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY:
        kwargs["aws_access_key_id"] = AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = AWS_SECRET_ACCESS_KEY
    return boto3.client("bedrock-runtime", **kwargs)


# ─── Nova Lite (Text Generation) ─────────────────────────────────────────────

def nova_lite_generate(
    prompt: str,
    system_prompt: str = "",
    max_tokens: int = 1024,
    temperature: float = 0.7,
) -> str:
    """Generate text using Amazon Nova Lite."""
    client = get_bedrock_client()
    messages = [{"role": "user", "content": [{"text": prompt}]}]
    body = {
        "messages": messages,
        "inferenceConfig": {
            "max_new_tokens": max_tokens,
            "temperature": temperature,
        },
    }
    if system_prompt:
        body["system"] = [{"text": system_prompt}]

    response = client.invoke_model(
        modelId="amazon.nova-lite-v1:0",
        body=json.dumps(body),
        contentType="application/json",
    )
    result = json.loads(response["body"].read())
    return result["output"]["message"]["content"][0]["text"]


# ─── Nova Multimodal Embeddings ───────────────────────────────────────────────

def nova_embed_text(text: str) -> list[float]:
    """Get embedding vector for a text string."""
    client = get_bedrock_client()
    body = {"inputText": text, "embeddingTypes": ["float"]}
    response = client.invoke_model(
        modelId="amazon.titan-embed-text-v2:0",  # Falls back to Titan if Nova embedding not available
        body=json.dumps(body),
        contentType="application/json",
    )
    result = json.loads(response["body"].read())
    return result.get("embedding", [])


def nova_multimodal_embed(text: str = "", image_b64: str = "") -> list[float]:
    """Get multimodal embedding (text + optional image)."""
    client = get_bedrock_client()
    input_body: dict = {}
    if text:
        input_body["inputText"] = text
    if image_b64:
        input_body["inputImage"] = image_b64

    try:
        response = client.invoke_model(
            modelId="amazon.nova-embed-v1:0",
            body=json.dumps(input_body),
            contentType="application/json",
        )
        result = json.loads(response["body"].read())
        return result.get("embedding", [])
    except Exception:
        # Fallback to Titan text embeddings
        return nova_embed_text(text) if text else []


# ─── Nova Canvas (Image Generation) ──────────────────────────────────────────

def nova_canvas_generate(
    prompt: str,
    negative_prompt: str = "blurry, low quality, distorted",
    width: int = 1024,
    height: int = 576,
    seed: Optional[int] = None,
    quality: str = "premium",
) -> Optional[bytes]:
    """Generate an image using Amazon Nova Canvas. Returns PNG bytes."""
    client = get_bedrock_client()
    body: dict = {
        "taskType": "TEXT_IMAGE",
        "textToImageParams": {
            "text": prompt,
            "negativeText": negative_prompt,
        },
        "imageGenerationConfig": {
            "numberOfImages": 1,
            "quality": quality,
            "width": width,
            "height": height,
            "cfgScale": 8.0,
        },
    }
    if seed is not None:
        body["imageGenerationConfig"]["seed"] = seed

    try:
        response = client.invoke_model(
            modelId="amazon.nova-canvas-v1:0",
            body=json.dumps(body),
            contentType="application/json",
        )
        result = json.loads(response["body"].read())
        images = result.get("images", [])
        if images:
            return base64.b64decode(images[0])
    except Exception as e:
        print(f"[Canvas] Error: {e}")
    return None


# ─── Nova Sonic (Text-to-Speech via Polly fallback) ──────────────────────────

def generate_speech(text: str, voice_id: str = "Joanna") -> Optional[bytes]:
    """
    Generate speech audio for the news anchor script.
    Uses Amazon Polly as a reliable TTS fallback for demo purposes.
    Nova Sonic's full speech-to-speech requires WebRTC (use LiveKit in prod).
    """
    try:
        polly = boto3.client(
            "polly",
            region_name=AWS_REGION,
            **(
                {
                    "aws_access_key_id": AWS_ACCESS_KEY_ID,
                    "aws_secret_access_key": AWS_SECRET_ACCESS_KEY,
                }
                if AWS_ACCESS_KEY_ID
                else {}
            ),
        )
        response = polly.synthesize_speech(
            Text=text,
            OutputFormat="mp3",
            VoiceId=voice_id,
            Engine="neural",
        )
        return response["AudioStream"].read()
    except Exception as e:
        print(f"[TTS] Error: {e}")
        return None
