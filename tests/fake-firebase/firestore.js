/* 테스트용 가짜 Firestore.
   - 기본(메모리): 페이지 안에서만 문서를 들고 있음. 네트워크 없이 앱 흐름만 검증.
   - window.__FS_BACKEND === 'server': 테스트 서버(POST /__fs)에 문서를 두고
     400ms마다 읽어 onSnapshot처럼 전달 → 기기 여러 대·새로고침 상황을 흉내 냄. */
const SERVER = (typeof window !== 'undefined') && window.__FS_BACKEND === 'server';
const BASE = '/__fs';
const MEM = (globalThis.__FAKEFS = globalThis.__FAKEFS || { docs: {}, listeners: new Map() });
const listeners = MEM.listeners;
const lastJson = new Map();

function permError() {
  const e = new Error('Missing or insufficient permissions.');
  e.code = 'permission-denied';
  return e;
}

function makeSnap(data, pending) {
  const has = data !== undefined && data !== null;
  return {
    exists: function () { return has; },
    data: function () { return has ? JSON.parse(JSON.stringify(data)) : undefined; },
    id: '',
    metadata: { hasPendingWrites: !!pending, fromCache: false }
  };
}

function call(path, body) {
  return fetch(BASE + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  }).then(function (r) { return r.json(); });
}

function read(path) {
  if (!SERVER) return Promise.resolve(MEM.docs[path] === undefined ? null : MEM.docs[path]);
  return call('/read', { path: path }).then(function (j) {
    if (j && j.error === 'permission-denied') throw permError();
    return j && j.exists ? j.data : null;
  });
}

function write(path, data) {
  if (!SERVER) {
    MEM.docs[path] = data;
    return Promise.resolve({ ok: true });
  }
  return call('/write', { path: path, data: data }).then(function (j) {
    if (j && j.error === 'permission-denied') throw permError();
    return j;
  });
}

function emit(path, data, pending) {
  (listeners.get(path) || []).forEach(function (l) {
    try { l.cb(makeSnap(data, pending)); } catch (e) { /* noop */ }
  });
}

function poll(path) {
  const arr = listeners.get(path);
  if (!arr || !arr.length) return;
  read(path).then(function (data) {
    const key = JSON.stringify(data === null ? null : data);
    if (lastJson.get(path) !== key) {
      lastJson.set(path, key);
      emit(path, data, false);
    }
  }).catch(function (err) {
    (listeners.get(path) || []).forEach(function (l) { if (l.err) l.err(err); });
    listeners.delete(path);
  });
}

export function getFirestore(app) { return { app: app, kind: 'firestore' }; }
export function doc(db, col, id) { return { path: col + '/' + id, col: col, id: id }; }

export function getDoc(ref) {
  return read(ref.path).then(function (d) { return makeSnap(d === null ? undefined : d, false); });
}

export function setDoc(ref, data) {
  const copy = JSON.parse(JSON.stringify(data));
  return write(ref.path, copy).then(function () {
    lastJson.set(ref.path, JSON.stringify(copy));
    emit(ref.path, copy, true);
    setTimeout(function () { emit(ref.path, copy, false); }, 120);
    return undefined;
  });
}

export function onSnapshot(ref, cb, errCb) {
  const path = ref.path;
  const arr = listeners.get(path) || [];
  arr.push({ cb: cb, err: errCb });
  listeners.set(path, arr);
  read(path).then(function (d) {
    lastJson.set(path, JSON.stringify(d === null ? null : d));
    cb(makeSnap(d === null ? undefined : d, false));
  }).catch(function (e) { if (errCb) errCb(e); });
  const timer = SERVER ? setInterval(function () { poll(path); }, 400) : null;
  return function () {
    if (timer) clearInterval(timer);
    const now = (listeners.get(path) || []).filter(function (l) { return l.cb !== cb; });
    listeners.set(path, now);
  };
}
