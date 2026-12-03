/* 테스트용 가짜 Firebase App SDK (CDN 대신 이 파일을 응답) */
const apps = {};
export function initializeApp(options, name) {
  const key = name || '[DEFAULT]';
  const app = { options: options, name: key };
  apps[key] = app;
  return app;
}
export function getApp(name) {
  const key = name || '[DEFAULT]';
  if (!apps[key]) {
    const e = new Error('No Firebase App named "' + key + '" has been created');
    e.code = 'app/no-app';
    throw e;
  }
  return apps[key];
}
export function deleteApp(app) { delete apps[app.name]; return Promise.resolve(); }
