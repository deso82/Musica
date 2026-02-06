import os
import json
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Song, Lyrics, MusicGenerateRecord
from django.conf import settings
from queue import Queue
from threading import Thread
from typing import Optional
import requests

# Try to import AI/ML dependencies (optional for development)
AI_PACKAGES_AVAILABLE = True
try:
    import soundfile as sf
    import torch
    import torchaudio
    import numpy as np
    from transformers import MusicgenForConditionalGeneration, MusicgenProcessor
    from transformers.generation.streamers import BaseStreamer
    from diffusers import StableDiffusionPipeline
    import openai
except ImportError as e:
    AI_PACKAGES_AVAILABLE = False
    print(f"Warning: AI packages not available: {e}")
    print("Music and image generation features will be disabled.")
    # Create placeholder classes
    class BaseStreamer:
        pass
    np = None
    torch = None

# Initialize AI models only if packages are available
model = None
processor = None
pipe = None

if AI_PACKAGES_AVAILABLE:
    try:
        print("Loading MusicGen model...")
        model = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-small")
        processor = MusicgenProcessor.from_pretrained("facebook/musicgen-small")
        print("MusicGen model loaded successfully")
    except Exception as e:
        print(f"Error loading MusicGen: {e}")

    try:
        print("Loading Stable Diffusion model...")
        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        pipe = StableDiffusionPipeline.from_pretrained("stabilityai/stable-diffusion-2-1", torch_dtype=torch.float16)
        pipe = pipe.to(device)
        print("Stable Diffusion model loaded successfully")
    except Exception as e:
        print(f"Error loading Stable Diffusion: {e}")
        pipe = None


class MusicgenStreamer(BaseStreamer):
    def __init__(
        self,
        model,
        device: Optional[str] = None,
        play_steps: Optional[int] = 10,
        stride: Optional[int] = None,
        timeout: Optional[float] = None,
    ):
        if not AI_PACKAGES_AVAILABLE:
            raise RuntimeError("AI packages not available")

        self.decoder = model.decoder
        self.audio_encoder = model.audio_encoder
        self.generation_config = model.generation_config
        self.device = device if device is not None else model.device

        self.play_steps = play_steps
        if stride is not None:
            self.stride = stride
        else:
            hop_length = np.prod(self.audio_encoder.config.upsampling_ratios)
            self.stride = hop_length * (play_steps - self.decoder.num_codebooks) // 6
        self.token_cache = None
        self.to_yield = 0

        self.audio_queue = Queue()
        self.stop_signal = None
        self.timeout = timeout

    def apply_delay_pattern_mask(self, input_ids):
        _, decoder_delay_pattern_mask = self.decoder.build_delay_pattern_mask(
            input_ids[:, :1],
            pad_token_id=self.generation_config.decoder_start_token_id,
            max_length=input_ids.shape[-1],
        )
        input_ids = self.decoder.apply_delay_pattern_mask(input_ids, decoder_delay_pattern_mask)

        input_ids = input_ids[input_ids != self.generation_config.pad_token_id].reshape(
            1, self.decoder.num_codebooks, -1
        )

        input_ids = input_ids[None, ...]
        input_ids = input_ids.to(self.audio_encoder.device)

        output_values = self.audio_encoder.decode(
            input_ids,
            audio_scales=[None],
        )
        audio_values = output_values.audio_values[0, 0]
        return audio_values.cpu().float().numpy()

    def put(self, value):
        batch_size = value.shape[0] // self.decoder.num_codebooks
        if batch_size > 1:
            raise ValueError("MusicgenStreamer only supports batch size 1")

        if self.token_cache is None:
            self.token_cache = value
        else:
            self.token_cache = torch.concatenate([self.token_cache, value[:, None]], dim=-1)

        if self.token_cache.shape[-1] % self.play_steps == 0:
            audio_values = self.apply_delay_pattern_mask(self.token_cache)
            self.on_finalized_audio(audio_values[self.to_yield: -self.stride])
            self.to_yield += len(audio_values) - self.to_yield - self.stride

    def end(self):
        if self.token_cache is not None:
            audio_values = self.apply_delay_pattern_mask(self.token_cache)
        else:
            audio_values = np.zeros(self.to_yield)

        self.on_finalized_audio(audio_values[self.to_yield:], stream_end=True)

    def on_finalized_audio(self, audio, stream_end: bool = False):
        self.audio_queue.put(audio, timeout=self.timeout)
        if stream_end:
            self.audio_queue.put(self.stop_signal, timeout=self.timeout)

    def __iter__(self):
        return self

    def __next__(self):
        value = self.audio_queue.get(timeout=self.timeout)
        if not isinstance(value, np.ndarray) and value == self.stop_signal:
            raise StopIteration()
        else:
            return value


def index(request):
    return HttpResponse("Hello, world. You're at the musica index.")


@csrf_exempt
def music_generation(request):
    if request.method == 'POST':
        if not AI_PACKAGES_AVAILABLE or model is None:
            # Return mock response for development
            return JsonResponse({
                "error": "Music generation unavailable",
                "message": "AI packages are not installed. Install torch, transformers, and diffusers to enable music generation.",
                "song1": None,
                "song2": None,
                "status": "unavailable"
            }, status=503)

        description = request.POST.get('description', '')
        lyrics = request.POST.get('lyrics', '')
        style = request.POST.get('style', '')
        title = request.POST.get('title', '')
        audio_length_in_s = float(request.POST.get('audio_length', 15.0))
        play_steps_in_s = float(request.POST.get('play_steps', 1.5))
        seed = int(request.POST.get('seed', 0))

        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        if device != model.device:
            model.to(device)
            if device == "cuda:0":
                model.half()

        max_new_tokens = int(model.config.frame_rate * audio_length_in_s)
        play_steps = int(model.config.frame_rate * play_steps_in_s)

        inputs = processor(
            text=f"{style} {title}: {description}",
            padding=True,
            return_tensors="pt",
        )

        streamer = MusicgenStreamer(model, device=device, play_steps=play_steps)

        def generate_audio():
            torch.manual_seed(seed)
            model.generate(
                **inputs.to(device),
                streamer=streamer,
                max_new_tokens=max_new_tokens,
            )

        thread = Thread(target=generate_audio)
        thread.start()

        def generate_thumbnail(description, seed):
            if pipe is not None:
                from io import BytesIO
                import base64
                image = pipe(description, num_inference_steps=50, guidance_scale=7.5, seed=seed).images[0]
                buffered = BytesIO()
                image.save(buffered, format="JPEG")
                img_str = base64.b64encode(buffered.getvalue()).decode()
                return img_str
            else:
                return None

        # Generate thumbnail in a separate thread
        thumbnail_thread = Thread(target=generate_thumbnail, args=(description, seed))
        thumbnail_thread.start()

        def audio_stream():
            for new_audio in streamer:
                yield new_audio.tobytes()

        response = StreamingHttpResponse(audio_stream(), content_type="audio/wav")
        return response
    else:
        return JsonResponse({"error": "Method not allowed"}, status=405)


def save_audio(audio_tensor):
    if not AI_PACKAGES_AVAILABLE:
        raise RuntimeError("AI packages not available for audio processing")

    import uuid
    audio_numpy = audio_tensor.cpu().numpy()

    audio_dir = os.path.join(settings.MEDIA_ROOT, 'generated_audio')
    os.makedirs(audio_dir, exist_ok=True)

    filename = f"audio_{uuid.uuid4().hex[:10]}.wav"
    file_path = os.path.join(audio_dir, filename)

    sf.write(file_path, audio_numpy, samplerate=32000)

    audio_url = settings.MEDIA_URL + f'generated_audio/{filename}'

    return audio_url


@csrf_exempt
def homeData(request):
    """Return home page data"""
    try:
        songs = Song.objects.filter(public=True).order_by('-created_date')[:10]
        data = [{
            "id": song.id,
            "title": song.title,
            "audio_url": song.audio_url,
            "image_url": song.image_url,
            "type": song.type,
            "lyric": song.lyric,
        } for song in songs]
        return JsonResponse({"songs": data}, safe=False)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
def lyricsGeneration(request):
    """Generate lyrics using Ollama API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            prompt = data.get('prompt', 'Write lyrics for a song')

            # Try local Ollama first, fall back to mock lyrics
            try:
                # Use local Ollama API (no API key needed)
                payload = {
                    "model": "llama3.2:3b",  # Change to your installed model
                    "prompt": f"""You are a professional songwriter. Write creative song lyrics about: {prompt}

Include:
- [Verse 1], [Chorus], [Verse 2] structure
- Rhyming and rhythm
- Emotional and engaging content

Lyrics:""",
                    "stream": False
                }

                # Try local Ollama API first
                response = requests.post('http://localhost:11434/api/generate', json=payload, timeout=30)

                if response.status_code == 200:
                    data = response.json()
                    lyrics = data.get('response', '').strip()
                    if lyrics:
                        lyrics_obj = Lyrics.objects.create(prompt=prompt, content=lyrics)
                        return JsonResponse({"lyrics": lyrics, "id": lyrics_obj.id})
            except Exception as e:
                print(f"Ollama error: {e}")
                # Fall back to mock lyrics
                pass

            # Fallback to mock lyrics if Ollama is not available
            mock_lyrics = f"""[Verse 1]
{prompt}
In the light of day
Music shows the way

[Chorus]
Sing along with me
Let the rhythm set you free
Feel the melody
In perfect harmony

[Verse 2]
Every note we play
Takes our breath away
In this moment here
Music makes it clear"""
            lyrics_obj = Lyrics.objects.create(prompt=prompt, content=mock_lyrics)
            return JsonResponse({"lyrics": mock_lyrics, "id": lyrics_obj.id})

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    else:
        return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def songDetailsFetch(request):
    """Fetch song details by ID(s)"""
    if request.method == 'GET':
        # Support multiple song IDs (song1, song2, etc.) or single id
        song_ids = []

        # Check for song1, song2, etc.
        for i in range(1, 10):  # Support up to 9 songs
            song_id = request.GET.get(f'song{i}')
            if song_id and song_id != 'undefined':
                song_ids.append(song_id)

        # Also check for single 'id' parameter
        single_id = request.GET.get('id')
        if single_id and single_id != 'undefined':
            song_ids.append(single_id)

        if not song_ids:
            return JsonResponse({"error": "Song ID required"}, status=400)

        # Fetch all requested songs
        songs_data = []
        for song_id in song_ids:
            try:
                song = Song.objects.get(id=song_id)
                songs_data.append({
                    "id": song.id,
                    "title": song.title,
                    "audioUrl": song.audio_url,  # Match frontend expected format
                    "imageUrl": song.image_url,
                    "type": song.type,
                    "lyric": song.lyric,
                    "prompt": song.prompt,
                    "tags": song.tags,
                    "duration": song.duration,
                    "playNum": song.play_num,
                    "favoriteNum": song.favorite_num,
                })
            except Song.DoesNotExist:
                # Return placeholder for missing song
                songs_data.append({
                    "id": song_id,
                    "title": None,
                    "audioUrl": None,
                    "imageUrl": None,
                    "type": None,
                    "lyric": None,
                })

        # Return data array if multiple songs, single object if one song
        if len(song_ids) > 1:
            return JsonResponse({"data": songs_data})
        else:
            return JsonResponse(songs_data[0] if songs_data else {"error": "Song not found"})
    else:
        return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def corsProxy(request):
    """CORS proxy for external requests"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            url = data.get('url')
            if not url:
                return JsonResponse({"error": "URL required"}, status=400)

            response = requests.get(url)
            return JsonResponse({"data": response.content.decode()}, status=response.status_code)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    else:
        return JsonResponse({"error": "Method not allowed"}, status=405)
