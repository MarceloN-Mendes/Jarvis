"""
Voz (text-to-speech).

POR QUE MUDOU:
    A 1ª versão usava o pyttsx3 dentro do próprio Python e reaproveitava o mesmo
    motor. No Windows com Python 3.13+, o motor fala a PRIMEIRA vez e depois fica
    mudo, sem dar erro. Então agora, no Windows, cada fala roda num processo novo
    do PowerShell (System.Speech), que usa as mesmas vozes do Windows. Processo novo
    = estado de voz limpo a cada fala, então não tem como "travar na segunda".

COMO FUNCIONA (a ideia continua a mesma):
    - A tela NÃO fala: ela só coloca o texto numa FILA (speak) e segue a vida.
    - Uma thread dedicada tira textos da fila e fala um de cada vez.
    - Se várias falas chegam juntas, só a mais recente importa.
    - Se uma fala der erro, a thread NÃO morre: mostra o erro no console e segue.

TESTE RÁPIDO (fora do app):
    python services/voice_service.py
    (deve falar: "um", "dois", "três", "Olá gesto")
"""

import os
import queue
import subprocess
import threading

IS_WINDOWS = os.name == "nt"

# O texto NÃO vai dentro do script (evita problema com aspas e acentos):
# ele viaja pela variável de ambiente JARVIS_TTS_TEXT.
_POWERSHELL_SCRIPT = (
    "Add-Type -AssemblyName System.Speech; "
    "$voz = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "try { $voz.SelectVoiceByHints('NotSet', 'NotSet', 0, "
    "[System.Globalization.CultureInfo]'pt-BR') } catch { }; "
    "$voz.Speak($env:JARVIS_TTS_TEXT)"
)


class VoiceService:
    def __init__(self):
        self._queue = queue.Queue()
        self._engine = None            # só usado fora do Windows (pyttsx3)
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    # ------------------------------------------------------------ uso externo

    def speak(self, text):
        """Pede pra falar. Não espera. Se já houver falas na fila, só a mais
        recente importa (evita falar coisa velha se você trocar de gesto rápido)."""
        try:
            while True:
                self._queue.get_nowait()
        except queue.Empty:
            pass
        self._queue.put(text)

    def close(self):
        self._queue.put(None)

    # ------------------------------------------------------- thread da voz

    def _worker(self):
        while True:
            text = self._queue.get()
            if text is None:
                break
            try:
                print(f"Falando: {text}")
                self._say(text)
            except Exception as erro:
                # Qualquer erro vira mensagem no console, mas o laço continua vivo.
                print("Erro na voz:", erro)
                self._engine = None

    def _say(self, text):
        if IS_WINDOWS:
            self._say_windows(text)
        else:
            self._say_pyttsx3(text)

    def _say_windows(self, text):
        resultado = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _POWERSHELL_SCRIPT],
            env=dict(os.environ, JARVIS_TTS_TEXT=text),
            capture_output=True,
            text=True,
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),  # sem janelinha preta
            timeout=30,
        )
        if resultado.returncode != 0:
            raise RuntimeError(
                f"PowerShell saiu com código {resultado.returncode}: {resultado.stderr.strip()}"
            )

    def _say_pyttsx3(self, text):
        """Caminho para Linux/macOS (no Windows não é usado)."""
        if self._engine is None:
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", 170)
        self._engine.say(text)
        self._engine.runAndWait()


if __name__ == "__main__":
    import time

    voz = VoiceService()
    for frase in ["um", "dois", "três", "Olá gesto"]:
        voz.speak(frase)
        time.sleep(2.5)   # dá tempo de cada uma terminar antes da próxima
    voz.close()
