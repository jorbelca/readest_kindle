const assert = require('node:assert/strict');
const test = require('node:test');
const detectFeatures = require('../probe/feature-detection.js');

function makeEnvironment(overrides = {}) {
  function Blob() {}
  Blob.prototype.arrayBuffer = function () {};

  function Element() {}
  Element.prototype.attachShadow = function () {};

  return Object.assign({
    Function,
    Promise,
    fetch: function () {},
    URL: function () {},
    Blob,
    Element,
    document: {
      createElement() {
        return { noModule: true };
      }
    },
    customElements: { define: function () {} },
    Uint8Array,
    WebAssembly,
    indexedDB: {},
    localStorage: {},
    navigator: { serviceWorker: {} },
    FileReader: function () {},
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
  assert.equal(featureById(features, 'service-worker').available, false);
  assert.equal(featureById(features, 'event-constructor').available, false);
  assert.equal(featureById(features, 'touch-events').available, false);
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
