const assert = require('node:assert/strict');
const test = require('node:test');
const detectFeatures = require('../probe/feature-detection.js');

function makeEnvironment(overrides = {}) {
  function Blob() {}
  Blob.prototype.arrayBuffer = function () {};

  function Element() {}
  Element.prototype.attachShadow = function () {};

  const storageValues = new Map();
  const style = {
    display: '',
    columnCount: '',
    webkitColumnCount: ''
  };

  return Object.assign({
    Function,
    Promise,
    fetch: function () {},
    XMLHttpRequest: function () {},
    URL: function () {},
    Blob,
    Element,
    document: {
      createElement(name) {
        return name === 'script' ? { noModule: true } : { style };
      }
    },
    customElements: { define: function () {} },
    Uint8Array,
    WebAssembly,
    indexedDB: {},
    localStorage: {
      getItem: (key) => storageValues.get(key) ?? null,
      setItem: (key, value) => storageValues.set(key, value),
      removeItem: (key) => storageValues.delete(key)
    },
    navigator: { serviceWorker: {}, maxTouchPoints: 1 },
    FileReader: function () {},
    MutationObserver: function () {},
    Event: function Event(type) {
      this.type = type;
    },
    PointerEvent: function () {},
    ontouchstart: null,
    requestAnimationFrame: function () {}
  }, overrides);
}

function featureById(features, id) {
  return features.find((feature) => feature.id === id);
}

test('reports available APIs and modern syntax', () => {
  const features = detectFeatures(makeEnvironment());

  assert.equal(featureById(features, 'arrow').available, true);
  assert.equal(featureById(features, 'async').available, true);
  assert.equal(featureById(features, 'optional-chaining').available, true);
  assert.equal(featureById(features, 'es-modules').available, true);
  assert.equal(featureById(features, 'custom-elements').available, true);
  assert.equal(featureById(features, 'shadow-dom').available, true);
  assert.equal(featureById(features, 'blob-arraybuffer').available, true);
  assert.equal(featureById(features, 'xhr').available, true);
  assert.equal(featureById(features, 'mutation-observer').available, true);
  assert.equal(featureById(features, 'css-flexbox').available, true);
  assert.equal(featureById(features, 'css-grid').available, true);
  assert.equal(featureById(features, 'css-columns').available, true);
  assert.equal(featureById(features, 'localstorage').available, true);
  assert.equal(featureById(features, 'touch-events').available, true);
  assert.equal(featureById(features, 'webassembly').available, true);
  assert.equal(featureById(features, 'event-constructor').available, true);
});

test('reports missing browser APIs and syntax without throwing', () => {
  const environment = makeEnvironment({
    Function: function (source) {
      if (source.indexOf('=>') !== -1) {
        throw new SyntaxError('unsupported syntax');
      }
      return Function(source);
    },
    Promise: undefined,
    fetch: undefined,
    Blob: undefined,
    WebAssembly: undefined,
    document: undefined,
    customElements: undefined,
    Element: undefined,
    XMLHttpRequest: undefined,
    MutationObserver: undefined,
    navigator: {},
    Event: undefined,
    ontouchstart: undefined
  });

  const features = detectFeatures(environment);

  assert.equal(featureById(features, 'arrow').available, false);
  assert.equal(featureById(features, 'promise').available, false);
  assert.equal(featureById(features, 'fetch').available, false);
  assert.equal(featureById(features, 'webassembly').available, false);
  assert.equal(featureById(features, 'es-modules').available, false);
  assert.equal(featureById(features, 'custom-elements').available, false);
  assert.equal(featureById(features, 'shadow-dom').available, false);
  assert.equal(featureById(features, 'blob-arraybuffer').available, false);
  assert.equal(featureById(features, 'xhr').available, false);
  assert.equal(featureById(features, 'mutation-observer').available, false);
  assert.equal(featureById(features, 'css-flexbox').available, false);
  assert.equal(featureById(features, 'css-grid').available, false);
  assert.equal(featureById(features, 'css-columns').available, false);
  assert.equal(featureById(features, 'localstorage').available, true);
  assert.equal(featureById(features, 'touch-events').available, false);
  assert.equal(featureById(features, 'service-worker').available, false);
  assert.equal(featureById(features, 'event-constructor').available, false);
});

test('reports inaccessible browser properties as unavailable', () => {
  const environment = makeEnvironment();
  Object.defineProperty(environment, 'localStorage', {
    get() {
      throw new Error('storage is disabled');
    }
  });

  const features = detectFeatures(environment);

  assert.equal(featureById(features, 'localstorage').available, false);
});

test('exposes all 16 features required by the M1 evidence contract', () => {
  const expected = [
    'es2015_sintaxis', 'modulos_es', 'promesas', 'fetch', 'xhr',
    'custom_elements', 'shadow_dom', 'blob_arraybuffer', 'filereader',
    'mutation_observer', 'typed_arrays', 'css_flexbox', 'css_grid',
    'css_columnas', 'eventos_tactiles', 'localstorage'
  ];
  const features = detectFeatures(makeEnvironment());
  const actual = features
    .filter((feature) => feature.contract)
    .map((feature) => feature.contract)
    .sort();

  assert.deepEqual(actual, expected.slice().sort());
});

test('uses an explicit DPR estimate only when the browser does not report one', () => {
  const screen = { width: 1072, height: 1448 };
  assert.deepEqual(detectFeatures.getScreenMetrics({ screen, devicePixelRatio: 2 }), {
    ancho: 1072,
    alto: 1448,
    dpr: 2,
    dpr_estimado: false
  });
  assert.deepEqual(detectFeatures.getScreenMetrics({ screen }), {
    ancho: 1072,
    alto: 1448,
    dpr: 1,
    dpr_estimado: true
  });
});
