"""Servidor HTTP loopback (/health) leve para monitoramento do Bot Minha Casa pelo Farol."""

from __future__ import annotations

import json
import logging
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional

logger = logging.getLogger("minha_casa.health")

DEFAULT_HEALTH_HOST = "127.0.0.1"
DEFAULT_HEALTH_PORT = 3812


class BotHealthServer:
    """Expõe GET /health exclusivamente em 127.0.0.1 para sondagem somente leitura do Farol."""

    def __init__(
        self,
        bot_username: str = "cuidador_casa_bot",
        host: str = DEFAULT_HEALTH_HOST,
        port: int = DEFAULT_HEALTH_PORT,
    ) -> None:
        """Configura host loopback, porta e metadados não sensíveis do healthcheck."""
        self.bot_username = bot_username
        self.host = host
        self.port = port
        self._started_monotonic = time.monotonic()
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def _build_payload(self) -> dict[str, Any]:
        """Monta payload JSON mínimo de saúde sem expor tokens ou dados pessoais."""
        return {
            "status": "ok",
            "service": "minha-casa-bot",
            "bot_username": self.bot_username,
            "uptime_seconds": int(max(0.0, time.monotonic() - self._started_monotonic)),
        }

    def start(self) -> int:
        """Inicia o servidor HTTP em thread daemon e retorna a porta efetivamente vinculada."""
        outer = self

        class _HealthHandler(BaseHTTPRequestHandler):
            """Handler HTTP minimalista respondendo 200 em /health e / e 404 nas demais rotas."""

            def do_GET(self) -> None:  # noqa: N802
                """Responde JSON de saúde em /health ou / sem logar ruído no stderr."""
                clean_path = (self.path or "/").split("?", 1)[0]
                if clean_path in ("/", "/health"):
                    body = json.dumps(outer._build_payload(), ensure_ascii=False).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                body = b'{"status":"not_found"}'
                self.send_response(404)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                """Suprime logs verbosos de acesso HTTP para manter bot.log limpo."""
                return

        self._server = ThreadingHTTPServer((self.host, self.port), _HealthHandler)
        self._server.daemon_threads = True
        bound_port = int(self._server.server_address[1])
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="minha-casa-health-http",
            daemon=True,
        )
        self._thread.start()
        logger.info("Healthcheck loopback ativo em http://%s:%s/health", self.host, bound_port)
        return bound_port

    def stop(self) -> None:
        """Encerra o servidor HTTP loopback de forma segura ao finalizar o bot."""
        if self._server is not None:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
