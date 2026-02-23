from powers import PowerManager
from dotenv import load_dotenv
load_dotenv()
import os
import json
import base64
import threading
from flask import Flask, render_template, request, jsonify
import openai
from jarvis_protocol import JarvisProtocol

# =============================================
#  COLOQUE SUA API KEY DA OPENAI AQUI
# =============================================
API_KEY = os.getenv("OPENAI_API_KEY")
# =============================================

# Modelo principal e fallback econômico
MODEL_PRIMARY = "gpt-4o-mini"
MODEL_FAST = "gpt-4o-mini"

app = Flask(__name__)
client = openai.OpenAI(api_key=API_KEY)
jarvis = JarvisProtocol(project_root=".")
powers = PowerManager()
history = []

# =============================================
#  XTTS — VOZ CLONADA DO BORGETH
# =============================================

BORGETH_REF = "borgeth_ref.wav"
xtts_model = None
xtts_ready = False

def convert_mp3_to_wav():
    """Converte o áudio MP3 de referência pra WAV se necessário."""
    mp3_file = "Jarvis (MCU) J.A.R.V.I.S Gerador de Voz AI _ Fish Audio - Google Chrome 2026-02-22 21-10-41.mp3"
    if os.path.exists(BORGETH_REF):
        return True
    if not os.path.exists(mp3_file):
        print(f"⚠️ Áudio de referência não encontrado: {mp3_file}")
        return False
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_mp3(mp3_file)
        audio = audio.set_frame_rate(22050).set_channels(1)
        audio.export(BORGETH_REF, format="wav")
        print(f"✅ Áudio convertido: {mp3_file} → {BORGETH_REF}")
        return True
    except ImportError:
        # Fallback sem pydub — usa ffmpeg direto
        try:
            import subprocess
            subprocess.run([
                "ffmpeg", "-y", "-i", mp3_file,
                "-ar", "22050", "-ac", "1", BORGETH_REF
            ], check=True, capture_output=True)
            print(f"✅ Áudio convertido via ffmpeg: {mp3_file} → {BORGETH_REF}")
            return True
        except Exception as e:
            print(f"⚠️ Erro ao converter áudio: {e}")
            print("   Instale pydub (pip install pydub) ou ffmpeg")
            return False


def load_xtts():
    """Carrega o modelo XTTS em background thread."""
    global xtts_model, xtts_ready
    try:
        if not convert_mp3_to_wav():
            print("⚠️ XTTS desativado — áudio de referência indisponível")
            return

        from TTS.api import TTS
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"🔄 Carregando XTTS v2 no {device.upper()}... (pode levar 1-2 min)")

        xtts_model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
        xtts_ready = True
        print(f"✅ XTTS v2 carregado com sucesso no {device.upper()}")
        print(f"🎙️ Voz de referência: {BORGETH_REF}")

    except ImportError:
        print("⚠️ Coqui TTS não instalado. Rode: pip install TTS")
        print("   Fallback: usando OpenAI TTS (voz onyx)")
    except Exception as e:
        print(f"⚠️ Erro ao carregar XTTS: {e}")
        print("   Fallback: usando OpenAI TTS (voz onyx)")


def tts_borgeth(text):
    """Sintetiza texto com a voz clonada do Borgeth via XTTS."""
    global xtts_model, xtts_ready
    if not xtts_ready or not xtts_model:
        return None

    try:
        temp_out = "temp_tts_output.wav"
        xtts_model.tts_to_file(
            text=text,
            file_path=temp_out,
            speaker_wav=BORGETH_REF,
            language="pt"
        )

        with open(temp_out, "rb") as f:
            audio_bytes = f.read()

        if os.path.exists(temp_out):
            os.remove(temp_out)

        return base64.b64encode(audio_bytes).decode("utf-8")

    except Exception as e:
        print(f"⚠️ XTTS falhou: {e} — usando fallback OpenAI")
        return None


def tts_openai_fallback(text):
    """Fallback TTS via OpenAI."""
    try:
        tts_response = client.audio.speech.create(
            model="tts-1",
            voice="onyx",
            input=text[:500]
        )
        return base64.b64encode(tts_response.content).decode("utf-8")
    except Exception:
        return None


def generate_tts(text):
    """TTS principal: tenta Borgeth (XTTS), fallback pra OpenAI."""
    if not text or not text.strip():
        return None

    tts_text = text[:500]

    # Tenta voz do Borgeth primeiro
    audio = tts_borgeth(tts_text)
    if audio:
        return audio

    # Fallback OpenAI
    return tts_openai_fallback(tts_text)


# =============================================
#  CLASSIFICAÇÃO & FORMATAÇÃO
# =============================================

def classify_complexity(message):
    """Decide qual modelo usar baseado na complexidade."""
    msg = message.lower()

    heavy_keywords = [
        "cria", "crie", "desenvolv", "implement", "refator",
        "arquitetura", "sistema", "integr", "migr", "complex",
        "banco de dados", "api", "autenticação", "deploy"
    ]
    for kw in heavy_keywords:
        if kw in msg:
            return MODEL_PRIMARY

    return MODEL_FAST


def format_power_result(power_name, action, result):
    """Formata o resultado de um poder pra exibição legível."""
    if isinstance(result, dict):
        if "error" in result:
            return f"⚠️ Erro ao executar {power_name}.{action}: {result['error']}"
        lines = []
        for k, v in result.items():
            if isinstance(v, dict):
                lines.append(f"**{k}:**")
                for k2, v2 in v.items():
                    lines.append(f"  • {k2}: {v2}")
            elif isinstance(v, list):
                lines.append(f"**{k}:**")
                for item in v[:10]:
                    lines.append(f"  • {item}")
            else:
                lines.append(f"**{k}:** {v}")
        return "\n".join(lines)
    return str(result)


# =============================================
#  ROTAS
# =============================================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    user_msg = data.get("message", "").strip()

    if not user_msg:
        return jsonify({"error": "Mensagem vazia"}), 400

    model = classify_complexity(user_msg)

    system_prompt = jarvis.build_system_prompt()
    history.append({"role": "user", "content": user_msg})

    messages = [{"role": "system", "content": system_prompt}] + history[-20:]

    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.2
        )
        raw = response.choices[0].message.content
        history.append({"role": "assistant", "content": raw})
    except Exception as e:
        if model == MODEL_PRIMARY:
            try:
                response = client.chat.completions.create(
                    model=MODEL_FAST,
                    messages=messages,
                    temperature=0.2
                )
                raw = response.choices[0].message.content
                history.append({"role": "assistant", "content": raw})
            except Exception as e2:
                return jsonify({"error": f"Erro na API: {str(e2)}"}), 500
        else:
            return jsonify({"error": f"Erro na API: {str(e)}"}), 500

    # Processar resposta
    result = jarvis.process_response(raw)

    # Executar poder se solicitado
    poder_resultado = None
    poder_texto = ""
    if result.get("executar_poder"):
        poder_spec = result["executar_poder"]
        p_name = poder_spec.get("power", "")
        p_action = poder_spec.get("action", "")
        p_params = poder_spec.get("params", {})
        poder_resultado = powers.execute(p_name, p_action, **p_params)
        poder_texto = format_power_result(p_name, p_action, poder_resultado)

    # Montar fala final — inclui resultado do poder se houver
    fala_final = result["fala"]
    if poder_texto:
        fala_final = fala_final + "\n\n" + poder_texto if fala_final else poder_texto

    # TTS — voz do Borgeth (XTTS) ou fallback OpenAI
    tts_text = result["fala"] or "Pronto, senhor."
    audio_b64 = generate_tts(tts_text)

    return jsonify({
        "fala": fala_final,
        "mutacao": result["mutacao"],
        "poder_resultado": poder_resultado,
        "modelo_usado": model,
        "audio": audio_b64
    })


@app.route("/api/transcribe", methods=["POST"])
def transcribe():
    if "audio" not in request.files:
        return jsonify({"error": "Nenhum áudio enviado"}), 400

    audio_file = request.files["audio"]
    temp_path = "temp_audio.webm"
    audio_file.save(temp_path)

    try:
        with open(temp_path, "rb") as f:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                language="pt"
            )
        text = transcript.text
    except Exception:
        text = ""
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    return jsonify({"text": text})


@app.route("/api/powers", methods=["GET"])
def list_powers():
    return jsonify({"powers": powers.list_powers()})


@app.route("/api/powers/execute", methods=["POST"])
def execute_power():
    data = request.json
    power = data.get("power", "")
    action = data.get("action", "")
    kwargs = data.get("params", {})
    result = powers.execute(power, action, **kwargs)
    return jsonify(result)


@app.route("/api/health", methods=["GET"])
def health():
    diag = powers.get("diagnostics")
    return jsonify(diag.health_check())


@app.route("/api/alerts", methods=["GET"])
def alerts():
    sched = powers.get("scheduler")
    return jsonify(sched.get_alerts())


@app.route("/api/tts-status", methods=["GET"])
def tts_status():
    """Retorna status do engine de TTS."""
    return jsonify({
        "xtts_ready": xtts_ready,
        "voice": "borgeth_clone" if xtts_ready else "openai_onyx",
        "ref_file": BORGETH_REF,
        "ref_exists": os.path.exists(BORGETH_REF)
    })


if __name__ == "__main__":
    # Carrega XTTS em background pra não travar o boot
    xtts_thread = threading.Thread(target=load_xtts, daemon=True)
    xtts_thread.start()

    print()
    print("=" * 50)
    print("  JARVIS DNA PROTOCOL — GOD MODE")
    print("  http://localhost:5000")
    print(f"  Core protegido: {jarvis.dna_manager.PROTECTED_CORE}")
    print(f"  Poderes ativos: {powers.list_powers()}")
    print("  🎙️ Voz: Borgeth (XTTS) carregando em background...")
    print("=" * 50)
    print()
    app.run(debug=True, port=5000)