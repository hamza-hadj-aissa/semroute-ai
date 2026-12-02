#!/bin/sh
set -eu

OLLAMA_URL="http://ollama:11434"

MODELS="
qwen2.5:0.5b
qwen2.5:3b
"

echo "Waiting for Ollama..."

READY=0

for attempt in $(seq 1 30); do
    if curl -fsS "${OLLAMA_URL}/api/tags" >/dev/null 2>&1; then
        echo "Ollama is ready."
        READY=1
        break
    fi

    echo "Waiting for Ollama... (attempt ${attempt}/30)"
    sleep 2
done

if [ "$READY" -ne 1 ]; then
    echo "ERROR: Ollama did not become ready."
    exit 1
fi

echo "Ollama version:"
curl -fsS "${OLLAMA_URL}/api/version"
echo

for model in $MODELS; do
    echo "Pulling Ollama model: ${model}"

    curl -fS "${OLLAMA_URL}/api/pull" \
        -X POST \
        -H "Content-Type: application/json" \
        -d "{\"name\":\"${model}\",\"stream\":false}"

    echo
    echo "Model ready: ${model}"
done

echo "Installed models:"
curl -fsS "${OLLAMA_URL}/api/tags"
echo