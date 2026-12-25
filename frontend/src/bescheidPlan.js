// Bescheid'dan gelen alanlar ve saatler yalnızca bu tarayıcıda saklanır; belgenin kendisi saklanmaz.
const KEY = 'sinav_bescheid_plan';

const cleanList = (list) =>
  (Array.isArray(list) ? list : []).filter((i) => typeof i?.id === 'string' && Number.isInteger(i.hours) && i.hours > 0);

export function readPlan() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY));
    const plan = { areas: cleanList(saved?.areas), practical: cleanList(saved?.practical) };
    return plan.areas.length || plan.practical.length ? plan : null;
  } catch {
    return null;
  }
}

export function storePlan(plan) {
  try {
    if (plan) localStorage.setItem(KEY, JSON.stringify(plan));
    else localStorage.removeItem(KEY);
  } catch { /* Saklanamazsa plan bu oturumda geçerli olur. */ }
}
