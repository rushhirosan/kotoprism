"""さくらのAI Engine Chat Completions クライアント。自動リトライなし。"""
import json
import urllib.error
import urllib.request


class UpstreamError(Exception):
    """code: UPSTREAM_LIMIT / UPSTREAM_TIMEOUT / UPSTREAM_FAILURE"""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class SakuraClient:
    def __init__(self, api_key, base_url, model, temperature, max_tokens):
        if not api_key:
            raise ValueError("SAKURA_AI_API_KEY が未設定です")
        self.api_key, self.base_url, self.model = api_key, base_url.rstrip("/"), model
        self.temperature, self.max_tokens = temperature, max_tokens

    def chat(self, system, user, timeout):
        """アシスタント本文（文字列）を返す。1回だけ送信し、失敗時も再送しない。"""
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            # ADR-0004 / T01-C: オブジェクトJSONを強制（配列・空応答のばらつきを抑える）
            "response_format": {"type": "json_object"},
        }
        req = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read().decode())
            return data["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            code = "UPSTREAM_LIMIT" if e.code == 429 else ("UPSTREAM_TIMEOUT" if e.code == 504 else "UPSTREAM_FAILURE")
            raise UpstreamError(code, f"upstream status {e.code}") from None
        except TimeoutError:
            raise UpstreamError("UPSTREAM_TIMEOUT", "upstream timeout") from None
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError, TypeError) as e:
            if "timed out" in str(e):
                raise UpstreamError("UPSTREAM_TIMEOUT", "upstream timeout") from None
            raise UpstreamError("UPSTREAM_FAILURE", f"upstream failure: {type(e).__name__}") from None
