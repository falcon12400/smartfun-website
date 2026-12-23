// 評分存在 Firebase Realtime Database：smartfunTrip/votes/{名字}/s{景點編號} = 1~5
const Store = (() => {
  const base = window.SMARTFUN_FIREBASE_CONFIG.databaseURL.replace(/\/$/, '') + '/smartfunTrip/votes';
  let votes = {}, onData = () => {}, onError = () => {}, writing = Promise.resolve();
  const pending = new Map(); // 尚未寫完的分數，避免被較舊的讀取結果蓋掉
  const emit = () => {
    pending.forEach(({ person, spotId, stars }) => { (votes[person] = votes[person] || {})[spotId] = stars; });
    onData(votes);
  };
  async function refresh() {
    try {
      const r = await fetch(base + '.json', { cache: 'no-store' });
      if (!r.ok) throw new Error(r.status);
      const data = (await r.json()) || {};
      votes = {};
      for (const [person, spots] of Object.entries(data))
        votes[person] = Object.fromEntries(Object.entries(spots).map(([k, v]) => [k.slice(1), v]));
      emit();
    } catch (e) { onError(e); }
  }
  return {
    watch(cb, err) {
      onData = cb; onError = err || onError;
      refresh();
      setInterval(() => { if (!document.hidden) refresh(); }, 15000);
      document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
    },
    save(person, spotId, stars) {
      const key = person + '/' + spotId, item = { person, spotId, stars };
      pending.set(key, item); emit();
      const run = async () => {
        const r = await fetch(`${base}/${encodeURIComponent(person)}/s${spotId}.json`, { method: 'PUT', body: JSON.stringify(stars) });
        if (!r.ok) throw new Error(r.status);
      };
      const done = writing.then(run, run).then(() => { if (pending.get(key) === item) pending.delete(key); });
      writing = done;
      return done;
    },
  };
})();
