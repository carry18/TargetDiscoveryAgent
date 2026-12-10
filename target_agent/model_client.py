"""OpenAI-compatible model client used by the optional UI connection test."""
import json
import urllib.request
import urllib.error
from urllib.parse import urlsplit


class ModelClient:
    def __init__(self, base_url, api_key, model, timeout=60):
        self.base_url = base_url.strip().rstrip("/")
        if self.base_url.endswith("/chat/completions"):
            self.base_url = self.base_url[:-len("/chat/completions")]
        parsed = urlsplit(self.base_url)
        if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("API Base URL 必须是有效的 HTTP(S) 服务地址，不包含密钥、查询参数或账号密码。")
        self.api_key = api_key.strip()
        if self.api_key.lower().startswith("bearer "):
            self.api_key = self.api_key[7:].strip()
        if not self.api_key or any(c.isspace() for c in self.api_key):
            raise ValueError("API Key 为空或包含内部空白，请重新粘贴服务商提供的完整密钥。")
        self.model = model.strip()
        if not self.model:
            raise ValueError("请填写模型名称。")
        self.timeout = timeout

    def complete(self, messages, temperature=0, max_tokens=2048, tools=None, response_format=None, tool_choice=None):
        body = {"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        if response_format is not None:
            body["response_format"] = response_format
        if tools:
            body["tools"] = tools
            body["tool_choice"] = tool_choice or "auto"
        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read(5_000_001))
        except urllib.error.HTTPError as exc:
            # Never surface raw response bodies: gateways can echo credentials.
            hints = {
                401: "认证失败（HTTP 401）：请确认 API Key 来自当前 Base URL 对应的服务商且仍有效。第三方平台的密钥不能直接用于 DeepSeek 官方地址；请改填该平台提供的兼容 API 地址。",
                402: "额度不足（HTTP 402）：请检查当前服务商的余额或配额。",
                403: "访问被拒绝（HTTP 403）：请检查账号、模型权限或网关限制。",
                404: "接口不存在（HTTP 404）：检查 Base URL 是否需要 /v1，以及模型名称是否受支持。",
                429: "请求受限（HTTP 429）：请稍后重试并检查配额。",
            }
            raise ValueError(hints.get(exc.code, f"模型服务返回 HTTP {exc.code}，请检查服务商状态与接口配置。")) from None
        try:
            return payload["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError("model response has no choices[0].message.content") from exc

    def chat(self, messages, temperature=0, max_tokens=32, response_format=None):
        return self.complete(messages, temperature, max_tokens, response_format=response_format).get("content") or ""

    def test_connection(self):
        return self.chat([{"role": "user", "content": "Reply with exactly OK."}])
