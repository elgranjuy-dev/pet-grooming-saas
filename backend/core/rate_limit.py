import threading
import time
from collections import deque
from typing import Deque, Dict, Optional
from fastapi import HTTPException, Request


class SlidingWindowRateLimiter:
    """
    Limitador de tasa en memoria con ventana deslizante (thread-safe) para mitigación
    de fuerza bruta y credential stuffing (OWASP A07 / NIST SP 800-63B).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: Dict[str, Deque[float]] = {}

    def _prune(self, key: str, window_seconds: int, now: float) -> Deque[float]:
        bucket = self._events.get(key)
        if bucket is None:
            bucket = deque()
            self._events[key] = bucket
        cutoff = now - window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        return bucket

    def check_or_raise(
        self,
        scope: str,
        identifier: str,
        max_attempts: int = 5,
        window_seconds: int = 60,
        detail: Optional[str] = None,
    ) -> None:
        """Verifica si la llave excedió el límite de intentos y lanza HTTP 429 con Retry-After."""
        now = time.monotonic()
        full_key = f"{scope}:{identifier}"
        with self._lock:
            bucket = self._prune(full_key, window_seconds, now)
            if len(bucket) >= max_attempts:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                raise HTTPException(
                    status_code=429,
                    detail=detail
                    or f"Demasiados intentos fallidos. Espera {retry_after} segundos antes de volver a intentar.",
                    headers={"Retry-After": str(retry_after)},
                )

    def record(
        self,
        scope: str,
        identifier: str,
        window_seconds: int = 60,
    ) -> int:
        """Registra un intento/evento dentro de la ventana y devuelve el conteo actual."""
        now = time.monotonic()
        full_key = f"{scope}:{identifier}"
        with self._lock:
            bucket = self._prune(full_key, window_seconds, now)
            bucket.append(now)
            return len(bucket)

    def reset(self, scope: str, identifier: str) -> None:
        """Limpia el contador de una llave tras un inicio de sesión exitoso."""
        full_key = f"{scope}:{identifier}"
        with self._lock:
            self._events.pop(full_key, None)

    def clear_all(self) -> None:
        """Reinicia todos los contadores (útil en suites de pruebas)."""
        with self._lock:
            self._events.clear()


def get_client_ip(request: Optional[Request]) -> str:
    """Extrae la IP del cliente respetando proxies confiables (X-Forwarded-For)."""
    if request is None:
        return "local"
    xff = (request.headers.get("x-forwarded-for") or "").strip()
    if xff:
        return xff.split(",")[0].strip() or "unknown"
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


# Instancia global compartida por routers de autenticación y Super Admin
auth_rate_limiter = SlidingWindowRateLimiter()
