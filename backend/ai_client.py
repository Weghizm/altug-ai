"""Tüm sağlayıcılar için ortak AI istemcisi: JSON üretimi, fotoğraf desteği ve anahtar testi."""
import asyncio
from typing import Any, Callable, Dict, List, Optional

import httpx

from kp_simulator import _detect_provider, _discover_openai_models, _extract_json

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
CHAT_URLS = {
    "nvidia": "https://integrate.api.nvidia.com/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "openai": "https://api.openai.com/v1/chat/completions",
}
DEFAULT_MODELS = {
    # Kota model başına sayılır; biri dolunca sıradaki denenir.
    "gemini": ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash"],
    "nvidia": ["meta/llama-3.3-70b-instruct"],
    "groq": ["llama-3.3-70b-versatile"],
    "openrouter": ["meta-llama/llama-3.3-70b-instruct:free"],
    "openai": ["gpt-4o-mini"],
}
# Fotoğraf okuyabilen modeller. Metin modeline fotoğraf göndermek hata verir.
VISION_MODELS = {
    "nvidia": ["meta/llama-3.2-90b-vision-instruct"],
    "groq": ["meta-llama/llama-4-scout-17b-16e-instruct"],
    "openrouter": ["google/gemini-2.5-flash"],
    "openai": ["gpt-4o-mini", "gpt-4.1-mini"],
}
RETRY_WAIT = 6.0
MODEL_TIMEOUT = 70.0  # Takılan modeli bekleme, yedeğe geç.
SECOND_REQUEST_AFTER = 20.0  # Ücretsiz modeller ara sıra tek bir istekte takılıyor.

MESSAGES = {
    "invalid_key": "API anahtarı geçersiz veya yetkisiz. Sınavlar bölümündeki yapay zeka ayarlarından anahtarınızı kontrol edin.",
    "quota": "Sağlayıcının kullanım kotası doldu. Biraz bekleyin veya başka bir model ya da sağlayıcı seçin.",
    "too_large": "Bu işlem seçili model için fazla uzun. Daha büyük bir model veya Gemini seçin.",
    "model": "Seçili model bu işlemi desteklemiyor. Başka bir model seçin.",
    "vision": "Seçili sağlayıcı fotoğrafı okuyamadı. Fotoğraflar için Gemini seçin.",
    "network": "Yapay zeka sağlayıcısına ulaşılamadı. Biraz sonra tekrar deneyin.",
    "bad_output": "Model geçerli bir yanıt üretemedi. Tekrar deneyin veya başka bir model seçin.",
}


class AiError(Exception):
    """Kullanıcıya gösterilebilir hata. Sağlayıcının ham yanıtını veya anahtarı içermez."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(MESSAGES[code])

    @property
    def status_code(self) -> int:
        # 401 kullanılmaz: arayüz onu oturum sonu sayar.
        return 429 if self.code == "quota" else 502


def is_gemini(api_key: str, provider: Optional[str] = None) -> bool:
    return _detect_provider(api_key, provider) == "gemini"


def image_parts(images: Optional[List[Dict[str, str]]]) -> List[Dict[str, str]]:
    """Arayüzden gelen görselleri {mime, data} biçimine getirir."""
    result = []
    for img in images or []:
        raw = img.get("base64") or img.get("data")
        if raw:
            result.append({
                "mime": img.get("mime_type") or img.get("mimeType") or "image/jpeg",
                "data": raw.split(",", 1)[1] if "," in raw else raw,
            })
    return result


def _classify(status: int, body: str) -> str:
    text = body.lower()
    if status in (401, 403) or "api_key_invalid" in text or "api key not valid" in text or "invalid api key" in text:
        return "invalid_key"
    if status == 413 or "context_length" in text or "too large" in text:
        return "too_large"
    if status in (402, 429):
        return "quota"
    if status in (400, 404, 422):
        return "model"
    return "network"


def _gemini_request(prompt, images, temperature, plain=False):
    parts: List[Dict[str, Any]] = [{"text": prompt}]
    parts += [{"inline_data": {"mime_type": i["mime"], "data": i["data"]}} for i in images]
    config = {"temperature": temperature}
    if not plain:
        config["responseMimeType"] = "application/json"
    return {"contents": [{"parts": parts}], "generationConfig": config}


def _chat_request(model, prompt, images, temperature, max_tokens=8000, plain=False):
    content: Any = prompt
    if images:
        content = [{"type": "text", "text": prompt}] + [
            {"type": "image_url", "image_url": {"url": f"data:{i['mime']};base64,{i['data']}"}} for i in images]
    return {
        "model": model,
        "messages": ([] if plain else [
            {"role": "system", "content": "Antworte ausschließlich mit gültigem JSON ohne Markdown."},
        ]) + [{"role": "user", "content": content}],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }


def _read_text(provider: str, data: Dict[str, Any], allow_cut: bool = False) -> str:
    if provider == "gemini":
        candidate = (data.get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in (candidate.get("content") or {}).get("parts", []))
        cut = candidate.get("finishReason") == "MAX_TOKENS"
    else:
        choice = (data.get("choices") or [{}])[0]
        text = (choice.get("message") or {}).get("content") or ""
        cut = choice.get("finish_reason") == "length"
    if cut and not allow_cut:
        raise AiError("too_large")
    return text


async def _candidate_models(provider: str, api_key: str, model_name: str, has_images: bool) -> List[str]:
    chosen = (model_name or "").replace("models/", "").strip()
    if provider != "gemini" and chosen.startswith("gemini-"):
        chosen = ""
    if has_images and provider != "gemini":
        vision = VISION_MODELS[provider]
        return ([chosen] if chosen in vision else []) + [m for m in vision if m != chosen]
    models = [chosen, *DEFAULT_MODELS[provider]]
    if provider in ("nvidia", "groq"):
        models += (await _discover_openai_models(CHAT_URLS[provider], api_key))[:2]
    return list(dict.fromkeys(m for m in models if m))


async def _post(client: httpx.AsyncClient, url: str, **request) -> httpx.Response:
    """Yanıt gecikirse aynı isteği bir kez daha gönderir ve ilk başarılı yanıtı döner."""
    running = {asyncio.create_task(client.post(url, **request))}
    try:
        done, running = await asyncio.wait(running, timeout=SECOND_REQUEST_AFTER)
        if not done:
            running.add(asyncio.create_task(client.post(url, **request)))
        while True:
            for task in done:
                if not running or (not task.exception() and task.result().status_code == 200):
                    return task.result()
            done, running = await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in running:
            task.cancel()


async def call_ai_json(
    prompt: str,
    api_key: str,
    model_name: str = "",
    provider: Optional[str] = None,
    images: Optional[List[Dict[str, str]]] = None,
    temperature: float = 0.2,
    timeout: float = 120.0,
    parse: Optional[Callable[[str], Dict[str, Any]]] = None,
    max_tokens: int = 8000,
    plain: bool = False,
) -> Dict[str, Any]:
    """Seçili sağlayıcıdan JSON alır. Model hata verirse yedek modele geçer; başarısızlıkta AiError yükseltir.
    parse verilirse yarım kalan yanıt da ona geçer; boş sözlük geçersiz yanıt sayılır."""
    active = _detect_provider(api_key, provider)
    pictures = image_parts(images)
    models = await _candidate_models(active, api_key, model_name, bool(pictures))
    codes: List[str] = []
    async with httpx.AsyncClient(timeout=timeout) as client:
        for attempt in range(2):
            transient = False
            for position, model in enumerate(models):
                if active == "gemini":
                    url = GEMINI_URL.format(model=model)
                    headers = {"x-goog-api-key": api_key.strip()}
                    payload = _gemini_request(prompt, pictures, temperature, plain)
                else:
                    url = CHAT_URLS[active]
                    headers = {"Authorization": f"Bearer {api_key.strip()}"}
                    payload = _chat_request(model, prompt, pictures, temperature, max_tokens, plain)
                try:
                    has_backup = position < len(models) - 1
                    response = await _post(client, url, headers=headers, json=payload,
                                           timeout=min(timeout, MODEL_TIMEOUT) if has_backup else timeout)
                    if response.status_code == 200:
                        result = (parse or _extract_json)(_read_text(active, response.json(), allow_cut=bool(parse)))
                        if isinstance(result, dict) and (result or not parse):
                            return result
                        codes.append("bad_output")
                        continue
                    code = _classify(response.status_code, response.text)
                    transient = transient or response.status_code in (429, 503)
                except AiError as exc:
                    code = exc.code
                except httpx.HTTPError as exc:
                    if not isinstance(exc, httpx.TimeoutException) or not has_backup or "network" in codes:
                        raise AiError("network") from exc  # Zaman aşımını her modelde tekrar bekletme.
                    code = "network"
                except (ValueError, KeyError, TypeError, AttributeError):
                    code = "bad_output"
                if code == "invalid_key":
                    raise AiError(code)
                codes.append(code)
            # Yalnızca geçici hatalarda bir kez daha dene.
            if attempt == 0 and transient:
                await asyncio.sleep(RETRY_WAIT)
            else:
                break
    # Yedek modelin hatası asıl nedeni (kota) gizlemesin.
    code = "quota" if "quota" in codes else codes[0]
    raise AiError("vision" if pictures and active != "gemini" and code == "model" else code)


async def call_ai_text(prompt: str, api_key: str, model_name: str = "", provider: Optional[str] = None,
                       images: Optional[List[Dict[str, str]]] = None) -> str:
    """Düz metin yanıtı (sohbet). Yarıda kesilen yanıt da gösterilir."""
    result = await call_ai_json(prompt, api_key, model_name, provider, images, temperature=0.4, max_tokens=3000, plain=True,
                                parse=lambda raw: {"text": raw.strip()} if raw.strip() else {})
    return result["text"]


async def check_key(api_key: str, provider: str, model_name: str = "") -> str:
    """Anahtarı çok küçük gerçek bir istekle dener. 'ok' veya MESSAGES içindeki bir kod döner."""
    model = (model_name or "").replace("models/", "").strip() or DEFAULT_MODELS[provider][0]
    if provider == "gemini":
        url = GEMINI_URL.format(model=model)
        headers = {"x-goog-api-key": api_key.strip()}
        payload: Dict[str, Any] = {"contents": [{"parts": [{"text": "OK"}]}], "generationConfig": {"maxOutputTokens": 16}}
    else:
        url = CHAT_URLS[provider]
        headers = {"Authorization": f"Bearer {api_key.strip()}"}
        payload = {"model": model, "messages": [{"role": "user", "content": "OK"}], "max_tokens": 16}
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            response = await client.post(url, headers=headers, json=payload)
    except httpx.HTTPError:
        return "network"
    return "ok" if response.status_code == 200 else _classify(response.status_code, response.text)
