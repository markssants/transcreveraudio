# Transcrever Áudio

Transcrição local em português (Brasil) com [whisper.cpp](https://github.com/ggml-org/whisper.cpp).

## Usar

Dê dois cliques em `iniciar.command` (ou rode `python3 app.py`).
O navegador abre em http://localhost:8000. Para encerrar, `Ctrl+C` no Terminal.

## Reinstalar do zero

```sh
brew install cmake ffmpeg
git clone https://github.com/ggml-org/whisper.cpp.git
cd whisper.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j --config Release
sh ./models/download-ggml-model.sh large-v3-turbo
```

Se mover a pasta do projeto, apague `whisper.cpp/build` e compile de novo.
