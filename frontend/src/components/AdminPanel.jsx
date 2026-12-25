import React, { useEffect, useState } from 'react';
import { apiFetch } from '../api';

async function request(path, options = {}) {
  const res = await apiFetch('/api/admin' + path, {
    ...options, headers: { 'Content-Type': 'application/json' }
  });
  const data = await res.json();
  if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'İşlem başarısız.');
  return data;
}

export default function AdminPanel({ onLogout }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [code, setCode] = useState('');
  const [hours, setHours] = useState(24);
  const [uses, setUses] = useState(1);
  const [busy, setBusy] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  async function load() {
    setData(await request('/overview'));
  }
  useEffect(() => { load().catch(e => setError(e.message)); }, []);

  async function action(fn) {
    setBusy(true);
    setError('');
    try { await fn(); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }
  function update(id, fields) {
    return action(() => request('/users/' + id, { method: 'PATCH', body: JSON.stringify(fields) }));
  }
  function invite(e) {
    e.preventDefault();
    action(async () => {
      const result = await request('/invitations', { method: 'POST', body: JSON.stringify({ hours, max_uses: uses }) });
      setCode(result.code);
    });
  }
  async function changePassword(e) {
    e.preventDefault();
    if (newPassword !== confirmPassword) { setError('Yeni parolalar eşleşmiyor.'); return; }
    setBusy(true);
    setError('');
    try {
      const res = await apiFetch('/api/auth/change-password', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword })
      });
      const result = await res.json();
      if (!res.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Parola değiştirilemedi.');
      onLogout();
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }
  const button = 'rounded-lg bg-indigo-600 px-3 py-2 text-sm text-white disabled:opacity-50';
  const box = 'rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-3';
  return (
    <section className="space-y-5">
      <h1 className="text-2xl font-bold">Yönetici paneli</h1>
      {error && <p role="alert" className="text-red-300">{error}</p>}
      {!data && <p>Veriler yükleniyor...</p>}
      <details className={box}>
        <summary className="cursor-pointer">Yönetici parolasını değiştir</summary>
        <form onSubmit={changePassword} className="space-y-2">
          {[[currentPassword, setCurrentPassword, 'Mevcut parola'], [newPassword, setNewPassword, 'Yeni parola'],
            [confirmPassword, setConfirmPassword, 'Yeni parola tekrar']].map(([value, setter, label], index) => (
            <label key={label} className="block text-sm">{label}
              <input type="password" required minLength={index ? 10 : 1} maxLength={128}
                autoComplete={index ? 'new-password' : 'current-password'} value={value}
                onChange={e => setter(e.target.value)} className="block bg-slate-800 rounded p-2 w-full" />
            </label>
          ))}
          <button className={button} disabled={busy}>Parolayı değiştir ve çıkış yap</button>
        </form>
      </details>
      {data && <>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          {Object.entries({ 'Toplam üye': data.stats.users, 'Onay bekleyen': data.stats.pending,
            'Onaylı': data.stats.approved, 'Premium': data.stats.premium,
            'PDF': data.stats.documents, 'Sınav sonucu': data.stats.quiz_results }).map(([label, value]) => (
            <div className={box} key={label}><p className="text-slate-400 text-sm">{label}</p><p className="text-2xl">{value}</p></div>
          ))}
        </div>
        <div className={box}>
          <h2 className="text-lg font-semibold">Üyeler</h2>
          {data.users.map(user => (
            <div key={user.id} className="flex flex-wrap items-center gap-2 border-t border-slate-800 pt-3">
              <span className="me-auto">{user.username} · {user.role} · {user.status}</span>
              {user.role !== 'admin' && <>
                <select disabled={busy} value={user.status} aria-label={user.username + ' durumu'}
                  className="bg-slate-800 rounded p-2" onChange={e => update(user.id, { status: e.target.value })}>
                  <option value="pending">Bekliyor</option><option value="approved">Onaylı</option><option value="blocked">Engelli</option>
                </select>
                <select disabled={busy} value={user.plan} aria-label={user.username + ' planı'}
                  className="bg-slate-800 rounded p-2" onChange={e => update(user.id, { plan: e.target.value })}>
                  <option value="free">Ücretsiz</option><option value="premium">Premium</option>
                </select>
              </>}
            </div>
          ))}
        </div>
        <div className={box}>
          <h2 className="text-lg font-semibold">Davet kodları</h2>
          <form onSubmit={invite} className="flex flex-wrap gap-3 items-center">
            <label>Süre (saat) <input className="bg-slate-800 rounded p-2 w-20" type="number" min="1" max="720" required value={hours} onChange={e => setHours(Number(e.target.value))} /></label>
            <label>Kullanım <input className="bg-slate-800 rounded p-2 w-20" type="number" min="1" max="100" required value={uses} onChange={e => setUses(Number(e.target.value))} /></label>
            <button className={button} disabled={busy}>Kod oluştur</button>
          </form>
          {code && <p className="break-all text-emerald-300">Bu kod yalnızca şimdi gösterilir. Kopyalayın. <strong>{code}</strong></p>}
          {data.invitations.map(inv => (
            <div key={inv.id} className="flex flex-wrap gap-3 items-center border-t border-slate-800 pt-2 text-sm">
              <span>{inv.id.slice(0, 8)} · {new Date(inv.expires_at * 1000).toLocaleString()} · {inv.uses}/{inv.max_uses}</span>
              {inv.revoked ? <span>İptal edildi</span> : <button disabled={busy} className={button}
                onClick={() => action(() => request('/invitations/' + inv.id, { method: 'DELETE' }))}>İptal et</button>}
            </div>
          ))}
        </div>
      </>}
    </section>
  );
}
