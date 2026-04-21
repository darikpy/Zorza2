import functools
import hashlib
import hmac
import json
import logging
import pickle
from typing import Callable

import redis.asyncio as redis
from fastapi.responses import HTMLResponse
from starlette.templating import _TemplateResponse

from app.core.config import Redis, Main

redis_client = redis.Redis(
    host=Redis.HOST,
    port=Redis.PORT,
    db=Redis.DB,
)


async def save_redis_data(key: str, data: object, expire: int = None):
    pickled_data = pickle.dumps(data)
    signature = hmac.new(Main.SECRET_KEY, pickled_data, hashlib.sha256).digest()
    payload = signature + pickled_data

    await redis_client.set(key, payload, ex=expire)


async def get_redis_data(key: str):
    raw_payload = await redis_client.get(key)
    if raw_payload is None:
        return None

    signature = raw_payload[:32]
    pickled_data = raw_payload[32:]

    expected_signature = hmac.new(Main.SECRET_KEY, pickled_data, hashlib.sha256).digest()

    if not hmac.compare_digest(signature, expected_signature):
        raise ValueError("Data corruption or tampering detected!")

    return pickle.loads(pickled_data)


async def delete_redis_data(key: str) -> bool:
    result = await redis_client.delete(key)
    return result > 0


async def get_all_redis_keys(pattern: str = "*") -> list[str]:
    keys = await redis_client.keys(pattern)
    return [key.decode('utf-8') for key in keys]


def cache_response(expire: int = 60, key_prefix: str = "fastapi-cache"):
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            ignored_types = ('Request', 'Response', 'AsyncSession', 'Session', 'BackgroundTasks')

            safe_kwargs = {}
            for k, v in kwargs.items():
                if type(v).__name__ not in ignored_types and k not in ('session', 'request', 'db', 'response'):
                    try:
                        safe_kwargs[k] = str(v)
                    except Exception:
                        pass

            safe_args = []
            for arg in args:
                if type(arg).__name__ not in ignored_types:
                    try:
                        safe_args.append(str(arg))
                    except Exception:
                        pass

            key_data = {"args": safe_args, "kwargs": safe_kwargs}
            arg_str = json.dumps(key_data, sort_keys=True)
            raw_key = f"{key_prefix}:{func.__module__}:{func.__name__}:{arg_str}" 
            cache_key = hashlib.md5(raw_key.encode()).hexdigest()

            try:
                cached_data = await get_redis_data(cache_key)
                if cached_data is not None:
                    if isinstance(cached_data, str) and (
                            "<html" in cached_data.lower() or cached_data.startswith("<!DOCTYPE")):
                        return HTMLResponse(content=cached_data)

                    return cached_data
            except Exception as e:
                pass

            result = await func(*args, **kwargs)

            try:
                if isinstance(result, _TemplateResponse) or isinstance(result, HTMLResponse):
                    data_to_store = result.body.decode("utf-8")
                    await save_redis_data(cache_key, data_to_store, expire=expire)
                else:
                    await save_redis_data(cache_key, result, expire=expire)
            except Exception as e:
                logging.error(f"Cache write error: {e}")
                pass

            return result

        return wrapper

    return decorator
