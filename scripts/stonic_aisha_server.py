"""
Stonic AI - Aisha Zero-Shot Voice Cloning Server
Powered by F5-TTS / Indic Voice Cloning
Runs on GPU (Google Colab, RunPod, or local NVIDIA GPU)
"""

import os
import io
import base64
import argparse
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import soundfile as sf
import gradio as gr

# Reference audio configuration
DEFAULT_REF_AUDIO = "voices/reference/aisha_sweet_companion.wav"
DEFAULT_REF_TEXT = "आज सुबह से सोच रही थी, मैं तुझे बहुत ज्यादा लव करती हूँ यार, इतना कि खुद डर जाती हूँ, पर सच है।"

print("=" * 65)
print("🎙️ STONIC AI - AISHA VOICE CLONING SERVER INITIALIZING...")
print("=" * 65)

# Initialize F5-TTS model
try:
    from f5_tts.api import F5TTS
    print("Loading F5-TTS neural voice model...")
    f5tts = F5TTS(model_type="F5-TTS")
    print("✓ F5-TTS model loaded successfully onto GPU/device.")
except Exception as err:
    print(f"Notice: F5-TTS direct package load error: {err}")
    f5tts = None

app = FastAPI(title="Stonic Aisha Voice Cloner API", version="1.0.0")

class TTSRequest(BaseModel):
    text: str
    emotion: str = "calm"
    ref_audio: str = None
    ref_text: str = None

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "voice": "aisha_sweet_companion",
        "engine": "F5-TTS Zero-Shot",
        "ready": f5tts is not None
    }

def synthesize_aisha_voice(text: str, emotion: str = "calm", ref_file: str = None, ref_text: str = None):
    """Core synthesis function using F5-TTS conditioned on Aisha reference audio."""
    if not text or not text.strip():
        raise ValueError("Empty text provided")
    
    target_ref_file = ref_file or (DEFAULT_REF_AUDIO if os.path.exists(DEFAULT_REF_AUDIO) else "aisha_ref.wav")
    target_ref_text = ref_text or DEFAULT_REF_TEXT

    if not os.path.exists(target_ref_file):
        raise FileNotFoundError(f"Reference audio file not found: {target_ref_file}")

    if f5tts is None:
        raise RuntimeError("F5-TTS model is not loaded.")

    wav, sr, _ = f5tts.infer(
        ref_file=target_ref_file,
        ref_text=target_ref_text,
        gen_text=text.strip(),
        file_wave=None,
        seed=-1
    )
    
    # Export to memory buffer as 24kHz standard WAV
    buf = io.BytesIO()
    sf.write(buf, wav, sr, format="WAV")
    audio_bytes = buf.getvalue()
    return audio_bytes, sr

@app.post("/api/tts")
@app.post("/synthesize")
def api_synthesize(req: TTSRequest):
    try:
        audio_bytes, sr = synthesize_aisha_voice(req.text, req.emotion, req.ref_audio, req.ref_text)
        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
        return {
            "success": True,
            "voice": "aisha_sweet_companion",
            "provider": "f5-tts-cloned",
            "audio_base64": audio_b64,
            "format": "audio/wav",
            "sample_rate": sr,
            "emotion": req.emotion
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def build_gradio_ui():
    with gr.Blocks(title="Stonic Aisha Voice Cloner") as demo:
        gr.Markdown("## 🎙️ Stonic AI - Aisha Voice Cloner (F5-TTS)")
        gr.Markdown("Zero-shot emotional female voice synthesis for Roman Urdu, Hindi, and English.")
        with gr.Row():
            with gr.Column():
                input_text = gr.Textbox(
                    label="Input Text (Roman Urdu / Hindi / English)",
                    placeholder="e.g. Main bilkul theek hoon Abdullah! Aap sunao aaj ka din kaisa raha?",
                    lines=3
                )
                emotion_dropdown = gr.Dropdown(
                    choices=["calm", "happy", "empathetic", "playful"],
                    value="happy",
                    label="Emotion Mood"
                )
                btn = gr.Button("Generate Aisha Voice 💖", variant="primary")
            with gr.Column():
                audio_output = gr.Audio(label="Synthesized Aisha Voice", type="filepath")
        
        def gradio_generate(t, emo):
            audio_bytes, sr = synthesize_aisha_voice(t, emo)
            out_file = "/tmp/aisha_output.wav"
            with open(out_file, "wb") as f:
                f.write(audio_bytes)
            return out_file

        btn.click(gradio_generate, inputs=[input_text, emotion_dropdown], outputs=audio_output)
    return demo

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8002)
    parser.add_argument("--share", action="store_true", help="Generate public Gradio link")
    args = parser.parse_args()

    demo = build_gradio_ui()
    # Mount FastAPI app onto Gradio
    app = gr.mount_gradio_app(app, demo, path="/")
    
    print("\n" + "=" * 65)
    print(f"🚀 Starting Aisha Cloned TTS Server on port {args.port}...")
    if args.share:
        print("🌐 Public Gradio sharing enabled!")
        demo.launch(server_name="0.0.0.0", server_port=args.port, share=True, app_kwargs={"docs_url": "/docs"})
    else:
        uvicorn.run(app, host="0.0.0.0", port=args.port)
