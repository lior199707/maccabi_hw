# Ollama with the LLM weights baked in, so the running container needs no internet access.
FROM --platform=linux/amd64 ollama/ollama:latest

ARG LLM_MODEL=gemma3:4b

# The pull needs a running server; start one for the duration of this layer only.
RUN ollama serve & \
    until ollama list >/dev/null 2>&1; do sleep 1; done \
 && ollama pull "${LLM_MODEL}"
