# Stage 1: Build the environment
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Force the use of a virtual environment to isolate dependencies
ENV UV_PROJECT_ENVIRONMENT="/app/.venv"
# Compile files to bytecode to improve startup time
ENV UV_COMPILE_BYTECODE="1"

WORKDIR /app

# Copy the dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies 
RUN uv sync --frozen --no-dev

# Stage 2: Production Image
FROM python:3.12-slim

WORKDIR /app

# Copy the virtual environment from the builder stage
COPY --from=builder /app/.venv /app/.venv

# Copy the application code
COPY ./app /app/app

# Install the sentence-transformers model to avoid downloading it at runtime
RUN /app/.venv/bin/python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2', device='cpu')"

# Set the PATH to include the virtual environment's bin directory
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]