from prometheus_client import Counter, Gauge, Histogram

# 1. Cache Metrics
CACHE_HITS = Counter(
    "semroute_cache_hits_total",
    "Total number of cache hits",
    ["cache_type"]  # Labels: 'exact' or 'semantic'
)
CACHE_MISSES = Counter(
    "semroute_cache_misses_total",
    "Total number of cache misses"
)

# 2. Routing Metrics
ROUTING_DECISIONS = Counter(
    "semroute_routing_decisions_total",
    "Total routing decisions made",
    # Labels: 'low'/'medium'/'high', 'qwen', 'gpt-4', etc.
    ["complexity_level", "destination_model"]
)

# 3. Security Metrics
SECURITY_BLOCKS = Counter(
    "semroute_security_blocks_total",
    "Total requests blocked by guardrails",
    ["threat_type"]
)

# 4. Latency Metrics (Custom histograms for specific segments)
# Note: The Instrumentator automatically tracks overall request latency,
# but we want to track specific internal operations.
EMBEDDING_LATENCY = Histogram(
    "semroute_embedding_generation_seconds",
    "Time taken to generate vector embeddings"
)

# 5. Upstream provider latency — isolates the actual model-call time from
# cache/guardrail/embedding overhead already covered above. Lets you tell
# "the proxy is slow" apart from "Ollama/GROQ is slow".
LLM_REQUEST_LATENCY = Histogram(
    "semroute_llm_request_duration_seconds",
    "Time taken for the upstream model call itself",
    ["provider"]  # 'ollama' or 'groq'
)

# 6. Upstream provider errors — e.g. Ollama 404 (model not pulled / name
# mismatch), GROQ 429/5xx. This is exactly the class of failure that was
# previously an unhandled exception -> bare 500 with no metric at all.
LLM_REQUEST_ERRORS = Counter(
    "semroute_llm_request_errors_total",
    "Total upstream model call failures",
    ["provider", "status_code"]
)

# 7. In-flight requests — concurrency/saturation signal independent of rate.
IN_FLIGHT_REQUESTS = Gauge(
    "semroute_in_flight_requests",
    "Number of chat completion requests currently being processed"
)

# 8. Complexity score distribution — helps tune the LOW/MEDIUM/HIGH
# thresholds in app.router.complexity by showing where scores actually cluster.
COMPLEXITY_SCORE = Histogram(
    "semroute_complexity_score",
    "Distribution of computed complexity scores",
    buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

# 9. Streaming vs non-streaming request mix.
STREAM_REQUESTS = Counter(
    "semroute_stream_requests_total",
    "Total requests split by streaming mode",
    ["stream"]  # 'true' or 'false'
)
