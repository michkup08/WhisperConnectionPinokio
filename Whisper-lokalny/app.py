import os
import json
import tkinter as tk
from tkinter import filedialog
import gradio as gr
import whisper
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.request

class LoaderHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if urllib.request.urlopen("http://127.0.0.1:7860", timeout=0.5).status == 200:
                self.send_response(302)
                self.send_header("Location", "http://127.0.0.1:7860")
                self.end_headers()
                return
        except Exception:
            pass
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"""
        <html><body style="font-family:sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;background:#111;color:#fff;">
        <div><h3>Uruchamianie Whisper UI...</h3><p>Trwa ladowanie interfejsu, strona odswiezy sie automatycznie.</p></div>
        <script>setTimeout(() => location.reload(), 1000);</script>
        </body></html>
        """)
    def log_message(self, format, *args):
        pass

# Obsługiwane formaty dźwięku
AUDIO_EXTENSIONS = (".wav", ".mp3", ".ogg", ".flac", ".m4a", ".mp4")

# Cache załadowanego modelu, aby nie wczytywać go od nowa dla każdego pliku
loaded_models = {}

def get_model(model_name):
    if model_name not in loaded_models:
        loaded_models[model_name] = whisper.load_model(model_name)
    return loaded_models[model_name]

def browse_folder():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    folder_selected = filedialog.askdirectory(title="Wybierz folder z plikami dźwiękowymi")
    root.destroy()
    return folder_selected if folder_selected else ""

def transcribe_folder(folder_path, language_choice, model_name, word_timestamps, progress=gr.Progress()):
    if not folder_path or not os.path.isdir(folder_path):
        return "❌ Błąd: Podaj prawidłową ścieżkę do istniejącego folderu."

    # Znajdź wszystkie pliki audio w wybranym folderze
    files = [
        os.path.join(folder_path, f)
        for f in os.listdir(folder_path)
        if f.lower().endswith(AUDIO_EXTENSIONS)
    ]

    if not files:
        return f"⚠️ Nie znaleziono plików audio ({', '.join(AUDIO_EXTENSIONS)}) w folderze:\n{folder_path}"

    # Mapowanie wyboru języka
    lang_map = {
        "Polski (pl)": "pl",
        "Angielski (en)": "en",
        "Niemiecki (de)": "de",
        "Hiszpański (es)": "es",
        "Francuski (fr)": "fr",
        "Włoski (it)": "it",
        "Ukraiński (uk)": "uk",
        "Automatyczne wykrywanie": None
    }
    lang_code = lang_map.get(language_choice, "pl")

    logs = [f"⏳ Ładowanie modelu '{model_name}'..."]
    yield "\n".join(logs)

    model = get_model(model_name)
    logs.append(f"✅ Model załadowany. Znaleziono plików: {len(files)}\n")
    yield "\n".join(logs)

    for idx, file_path in enumerate(progress.tqdm(files, desc="Transkrypcja"), start=1):
        filename = os.path.basename(file_path)
        base_name = os.path.splitext(file_path)[0]
        output_json_path = f"{base_name}.json"

        logs.append(f"[{idx}/{len(files)}] Przetwarzanie: {filename}...")
        yield "\n".join(logs)

        try:
            transcribe_kwargs = {
                "word_timestamps": word_timestamps
            }
            if lang_code:
                transcribe_kwargs["language"] = lang_code

            result = model.transcribe(file_path, **transcribe_kwargs)

            with open(output_json_path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            logs.append(f"   💾 Zapisano: {os.path.basename(output_json_path)}")
        except Exception as e:
            logs.append(f"   ❌ Błąd przy pliku {filename}: {str(e)}")

        yield "\n".join(logs)

    logs.append("\n🎉 Zakończono przetwarzanie całego folderu!")
    yield "\n".join(logs)

# Budowa interfejsu Gradio
with gr.Blocks(title="Whisper Batch Transcriber") as demo:
    gr.Markdown("## 🎙️ Whisper – Transkrypcja całego folderu (z zapisem obok plików)")

    with gr.Row():
        folder_input = gr.Textbox(
            label="Ścieżka do folderu z plikami dźwiękowymi",
            placeholder=r"Np. C:\Users\Michal\Desktop\Unity\Studia\Detective-hach\Assets\Interlude\Example1",
            scale=4
        )
        browse_btn = gr.Button("📁 Wybierz folder...", scale=1)

    with gr.Row():
        language_dropdown = gr.Dropdown(
            choices=[
                "Polski (pl)",
                "Angielski (en)",
                "Niemiecki (de)",
                "Hiszpański (es)",
                "Francuski (fr)",
                "Włoski (it)",
                "Ukraiński (uk)",
                "Automatyczne wykrywanie"
            ],
            value="Polski (pl)",
            label="Język nagrania"
        )
        model_dropdown = gr.Dropdown(
            choices=["tiny", "base", "small", "medium", "large-v3"],
            value="medium",
            label="Model Whisper"
        )
        word_ts_checkbox = gr.Checkbox(
            value=True,
            label="Word Timestamps (znaczniki czasu dla słów)"
        )

    start_btn = gr.Button("🚀 Rozpocznij transkrypcję folderu", variant="primary")
    status_output = gr.Textbox(label="Postęp i logi", lines=14, interactive=False)

    browse_btn.click(fn=browse_folder, outputs=folder_input)
    start_btn.click(
        fn=transcribe_folder,
        inputs=[folder_input, language_dropdown, model_dropdown, word_ts_checkbox],
        outputs=status_output
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", inbrowser=False)