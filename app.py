#!/usr/bin/env python3
"""Interface local para transcrever áudios com o whisper.cpp."""

import json
import shutil
import subprocess
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).resolve().parent
WHISPER = BASE / "whisper.cpp" / "build" / "bin" / "whisper-cli"
MODELO = BASE / "whisper.cpp" / "models" / "ggml-large-v3-turbo.bin"
PAGINA = BASE / "index.html"

HOST = "127.0.0.1"  # só este computador consegue acessar
PORTA = 8000
TAMANHO_MAXIMO = 2 * 1024**3  # 2 GB por arquivo

# Uma transcrição por vez, para não estourar a memória.
fila = threading.Lock()


def transcrever(audio: Path, pasta: Path) -> str:
    wav = pasta / "audio.wav"
    conversao = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(audio),
         "-vn", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)],
        capture_output=True, text=True, errors="replace",
    )
    if conversao.returncode != 0:
        raise RuntimeError("Não consegui ler o áudio. O arquivo é um áudio ou vídeo válido?")

    resultado = subprocess.run(
        [str(WHISPER), "-m", str(MODELO), "-f", str(wav),
         "-l", "pt", "--no-timestamps", "--no-prints"],
        capture_output=True, text=True, errors="replace",
    )
    if resultado.returncode != 0:
        raise RuntimeError("Falha no whisper.cpp: " + resultado.stderr[-500:])

    return "\n".join(l.strip() for l in resultado.stdout.splitlines() if l.strip())


class Servidor(BaseHTTPRequestHandler):
    def responder(self, status: int, corpo: bytes, tipo: str):
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def json(self, status: int, dados: dict):
        self.responder(status, json.dumps(dados).encode(), "application/json; charset=utf-8")

    def host_valido(self) -> bool:
        return self.headers.get("Host") in (f"localhost:{PORTA}", f"{HOST}:{PORTA}")

    def do_GET(self):
        if not self.host_valido() or self.path != "/":
            return self.json(404, {"erro": "Não encontrado"})
        self.responder(200, PAGINA.read_bytes(), "text/html; charset=utf-8")

    def do_POST(self):
        # O cabeçalho próprio impede que outros sites enviem arquivos para cá.
        if (not self.host_valido() or self.path != "/transcrever"
                or self.headers.get("X-Transcrever") != "1"):
            return self.json(403, {"erro": "Pedido recusado"})

        tamanho = int(self.headers.get("Content-Length") or 0)
        if not 0 < tamanho <= TAMANHO_MAXIMO:
            return self.json(400, {"erro": "Arquivo vazio ou maior que 2 GB"})

        # Os arquivos temporários são apagados ao final.
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            audio = pasta / "entrada"
            restante = tamanho
            with audio.open("wb") as destino:
                while restante:
                    bloco = self.rfile.read(min(restante, 1024 * 1024))
                    if not bloco:
                        return
                    destino.write(bloco)
                    restante -= len(bloco)
            try:
                with fila:
                    texto = transcrever(audio, pasta)
            except Exception as erro:
                return self.json(500, {"erro": str(erro)})

        self.json(200, {"texto": texto})


def main():
    if not WHISPER.exists() or not MODELO.exists():
        raise SystemExit("whisper.cpp ou o modelo não foram encontrados. Veja o LEIAME.md.")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg não encontrado. Instale com: brew install ffmpeg")

    url = f"http://localhost:{PORTA}"
    try:
        servidor = ThreadingHTTPServer((HOST, PORTA), Servidor)
    except OSError:
        raise SystemExit(f"A porta {PORTA} está em uso. O app já está aberto? Tente {url}")

    print(f"Transcritor rodando em {url}  (Ctrl+C para encerrar)")
    threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")


if __name__ == "__main__":
    main()
