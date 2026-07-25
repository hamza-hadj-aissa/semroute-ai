from prometheus_client import Counter, Histogram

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
