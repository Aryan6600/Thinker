"""Shared application services."""

import redis

# Redis defaults to localhost:6379.
redis_client = redis.Redis(decode_responses=True)
