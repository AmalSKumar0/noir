import test from 'node:test';
import assert from 'node:assert/strict';
import { apiFetch, getApiBaseUrl } from '../src/utils/api.ts';

test('backend mutations send JSON, preserve multipart boundaries and propagate aborts', async t => {
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: { getItem: () => 'test-session' } });
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => new Response(null, { status: 201 }));
  try {
    await apiFetch('/api/project/1/ml/models/train/', { method: 'POST', body: JSON.stringify({ capability: 'Noir-Detect' }) });
    const [url, options] = fetchMock.mock.calls[0].arguments as unknown as [URL, RequestInit];
    assert.equal(url.href, getApiBaseUrl() + '/api/project/1/ml/models/train/');
    assert.equal(new Headers(options.headers).get('content-type'), 'application/json');
    assert.equal(new Headers(options.headers).get('authorization'), 'Bearer test-session');
    await apiFetch('/upload/', { method: 'POST', body: new FormData() });
    assert.equal(new Headers(fetchMock.mock.calls[1].arguments[1]?.headers).has('content-type'), false);
    await apiFetch('https://example.org/resource');
    assert.equal(new Headers(fetchMock.mock.calls[2].arguments[1]?.headers).has('authorization'), false);
    fetchMock.mock.mockImplementation(async () => { throw new DOMException('Cancelled', 'AbortError'); });
    await assert.rejects(apiFetch('/upload/'), { name: 'AbortError' });
  } finally {
    Reflect.deleteProperty(globalThis, 'localStorage');
  }
});
