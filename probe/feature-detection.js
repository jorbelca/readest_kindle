(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory;
  } else {
    root.ReadestKindleFeatureDetection = factory;
  }
}(typeof window !== 'undefined' ? window : this, function detectFeatures(environment) {
  function hasProperty(name) {
    try {
      return typeof environment[name] !== 'undefined';
    } catch (error) {
      return false;
    }
  }

  function hasNestedProperty(objectName, propertyName) {
    try {
      return typeof environment[objectName] !== 'undefined'
        && typeof environment[objectName][propertyName] !== 'undefined';
    } catch (error) {
      return false;
    }
  }

  function hasNestedMethod(objectName, methodName) {
    try {
      return typeof environment[objectName] !== 'undefined'
        && typeof environment[objectName][methodName] === 'function';
    } catch (error) {
      return false;
    }
  }

  function supportsModules() {
    try {
      return !!environment.document
        && 'noModule' in environment.document.createElement('script');
    } catch (error) {
      return false;
    }
  }

  function supportsShadowDOM() {
    try {
      return typeof environment.Element === 'function'
        && typeof environment.Element.prototype.attachShadow === 'function';
    } catch (error) {
      return false;
    }
  }

  function supportsBlobArrayBuffer() {
    try {
      return typeof environment.Blob === 'function'
        && typeof environment.Blob.prototype.arrayBuffer === 'function';
    } catch (error) {
      return false;
    }
  }

  function canParse(source) {
    try {
      new environment.Function(source);
      return true;
    } catch (error) {
      return false;
    }
  }

  function canConstructEvent() {
    try {
      return typeof environment.Event === 'function'
        && new environment.Event('click').type === 'click';
    } catch (error) {
      return false;
    }
  }

  return [
    { id: 'arrow', label: 'Sintaxis ES2015: funciones flecha', available: canParse('return (() => 1)();') },
    { id: 'async', label: 'Sintaxis async/await', available: canParse('return (async function () { await 1; });') },
    { id: 'optional-chaining', label: 'Sintaxis optional chaining', available: canParse('return ({ value: 1 })?.value;') },
    { id: 'es-modules', label: 'JavaScript modules', available: supportsModules() },
    { id: 'custom-elements', label: 'Custom Elements', available: hasNestedMethod('customElements', 'define') },
    { id: 'shadow-dom', label: 'Shadow DOM', available: supportsShadowDOM() },
    { id: 'promise', label: 'Promise', available: hasProperty('Promise') },
    { id: 'fetch', label: 'Fetch API', available: hasProperty('fetch') },
    { id: 'url', label: 'URL API', available: hasProperty('URL') },
    { id: 'blob', label: 'Blob API', available: hasProperty('Blob') },
    { id: 'blob-arraybuffer', label: 'Blob.arrayBuffer()', available: supportsBlobArrayBuffer() },
    { id: 'typed-arrays', label: 'Typed arrays', available: hasProperty('Uint8Array') },
    { id: 'webassembly', label: 'WebAssembly', available: hasProperty('WebAssembly') },
    { id: 'indexeddb', label: 'IndexedDB', available: hasProperty('indexedDB') },
    { id: 'localstorage', label: 'localStorage', available: hasProperty('localStorage') },
    { id: 'service-worker', label: 'Service Worker', available: hasNestedProperty('navigator', 'serviceWorker') },
    { id: 'file-reader', label: 'FileReader', available: hasProperty('FileReader') },
    { id: 'event-constructor', label: 'Constructor Event', available: canConstructEvent() },
    { id: 'pointer-events', label: 'Pointer Events', available: hasProperty('PointerEvent') },
    { id: 'touch-events', label: 'Touch Events', available: hasProperty('ontouchstart') },
    { id: 'animation-frame', label: 'requestAnimationFrame', available: hasProperty('requestAnimationFrame') }
  ];
}));
