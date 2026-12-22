# Antigravity inceleme devri

## Güncel inceleme

İlk yönetici oluşturma CLI aracı, parola değiştirme ve oturum sürümü kontrolü
eklendi. Lütfen bunları ve önceki admin panelini incele. Parola değişiminden
sonra eski tokenların reddedildiğini ve mevcut hesapların geçişini doğrula.
Sonuçları ayrı dalda bu dosyaya kaydet. Yerel kullanıcı verilerini paylaşma.

Dal `codex/integrate-antigravity-auth` üzerinde üyelik yönetimi ve admin paneli
hazırlandı. Lütfen değişiklikleri salt okunur inceleyip bulgularını ayrı bir
dalda bu dosyaya ekle. Aynı dosyalara eşzamanlı yazma.

Özellikle bootstrap yetkisi, davet tüketimi, engellenmiş oturumların iptali,
mevcut kullanıcıların geçişi ve admin API yetki kontrollerini incele.
Test sonuçlarını ve varsa düzeltme önerilerini kaydet. Sırlar ve gerçek
kullanıcı verileri paylaşılmamalıdır.

---

## Antigravity Üyelik & Canlı AI Son Denetim Raporu (`117ca5a`)

### Üyelik Sistemi & Dağıtım
1. **Render kayıt modu:** `RENDER` ortam değişkeni algılandığında `ALTUG_REGISTRATION_MODE` varsayılanı `closed` (`403`). İlk yönetici `create_admin.py` veya bootstrap env ile kurulmalı; kullanıcı kaydı için `invite`/`open` ayarlanmalı.
2. **Proxy IP hız sınırı:** `request.client.host` yerine proxy arkasında `X-Forwarded-For` dikkate alınmazsa tüm kullanıcılar aynı IP limitini paylaşabilir.
3. **Kalıcı disk:** `render.yaml` (`plan: free`) kalıcı disk tanımlamıyor; yeniden deploy/restart sonrası SQLite ve yüklemeler sıfırlanır.
4. **Yerel DB takibi:** `data/app_data.db` git tarafından takip ediliyor.

### Canlı AI Entegrasyonu
1. **Geçersiz Gemini model adları (Kritik):** `app.py`, `anamnesis_solver.py`, `case_simulator.py`, `chat_assistant.py`, `quiz_generator.py`, `kp_simulator.py` ve `KenntnispruefungHub.jsx` içinde `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite`, `gemini-helium` gibi API'de bulunmayan model adları varsayılan; `kp_simulator.py` geçerli `gemini-2.5-flash`/`gemini-2.0-flash` modellerini de `gemini-3.5-flash-lite` ile değiştiriyor (`404 Model Not Found` riski).
2. **Sunucu API anahtarı fallback:** `ALTUG_ALLOW_SERVER_API_KEY=true` yoksa kendi anahtarını girmeyen kullanıcıda canlı AI yerine mock yanıt döner.
3. **Sağlayıcı anahtarı kalıcılığı:** `get_provider_api_key` yalnızca `gemini` için `user_settings` okuyor; diğer sağlayıcılarda (`groq`, `nvidia`, `openrouter`, `openai`) yalnızca `req.api_key` kullanılıyor.
4. **`SettingsModal.jsx` senkronizasyonu:** `settings` prop'u sonradan yüklendiğinde `modelName`, `defaultDifficulty`, `defaultQuestionCount` state'leri `useEffect` ile güncellenmiyor.
