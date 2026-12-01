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

  function supportsCSSValue(propertyName, value) {
    try {
      var style = environment.document.createElement('div').style;
      style[propertyName] = value;
      return style[propertyName] === value;
    } catch (error) {
      return false;
    }
  }

  function supportsCSSColumns() {
    try {
      var style = environment.document.createElement('div').style;
      style.columnCount = '2';
      if (style.columnCount === '2') return true;
      style.webkitColumnCount = '2';
      return style.webkitColumnCount === '2';
    } catch (error) {
      return false;
    }
  }

  function supportsTouchEvents() {
    try {
      return typeof environment.ontouchstart !== 'undefined'
        || (typeof environment.navigator.maxTouchPoints === 'number'
          && environment.navigator.maxTouchPoints > 0);
    } catch (error) {
      return false;
    }
  }

  function supportsLocalStorage() {
    var storage;
    var key = 'readest-kindle-feature-check';
    try {
      storage = environment.localStorage;
      storage.setItem(key, 'ok');
      return storage.getItem(key) === 'ok';
    } catch (error) {
      return false;
    } finally {
      try {
        if (storage) storage.removeItem(key);
      } catch (error) {
        return false;
      }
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

  function getScreenMetrics(environment) {
    var ratio;
    var estimated;
    try {
      ratio = environment.devicePixelRatio;
    } catch (error) {
      ratio = null;
    }
    estimated = typeof ratio !== 'number' || !isFinite(ratio) || ratio <= 0;
    return {
      ancho: environment.screen.width,
      alto: environment.screen.height,
      dpr: estimated ? 1 : ratio,
      dpr_estimado: estimated
    };
  }

  detectFeatures.getScreenMetrics = getScreenMetrics;

  return [
    { id: 'arrow', contract: 'es2015_sintaxis', label: 'Sintaxis ES2015', available: canParse('return (() => 1)();') },
    { id: 'async', label: 'Sintaxis async/await', available: canParse('return (async function () { await 1; });') },
    { id: 'optional-chaining', label: 'Sintaxis optional chaining', available: canParse('return ({ value: 1 })?.value;') },
    { id: 'es-modules', contract: 'modulos_es', label: 'Módulos ES', available: supportsModules() },
    { id: 'custom-elements', contract: 'custom_elements', label: 'Custom Elements', available: hasNestedMethod('customElements', 'define') },
    { id: 'shadow-dom', contract: 'shadow_dom', label: 'Shadow DOM', available: supportsShadowDOM() },
    { id: 'promise', contract: 'promesas', label: 'Promesas', available: hasProperty('Promise') },
    { id: 'fetch', contract: 'fetch', label: 'Fetch API', available: hasProperty('fetch') },
    { id: 'xhr', contract: 'xhr', label: 'XMLHttpRequest', available: hasProperty('XMLHttpRequest') },
    { id: 'url', label: 'URL API', available: hasProperty('URL') },
    { id: 'blob', label: 'Blob API', available: hasProperty('Blob') },
    { id: 'blob-arraybuffer', contract: 'blob_arraybuffer', label: 'Blob.arrayBuffer()', available: supportsBlobArrayBuffer() },
    { id: 'file-reader', contract: 'filereader', label: 'FileReader', available: hasProperty('FileReader') },
    { id: 'mutation-observer', contract: 'mutation_observer', label: 'MutationObserver', available: hasProperty('MutationObserver') },
    { id: 'typed-arrays', contract: 'typed_arrays', label: 'Arrays tipados', available: hasProperty('Uint8Array') },
    { id: 'css-flexbox', contract: 'css_flexbox', label: 'CSS Flexbox', available: supportsCSSValue('display', 'flex') },
    { id: 'css-grid', contract: 'css_grid', label: 'CSS Grid', available: supportsCSSValue('display', 'grid') },
    { id: 'css-columns', contract: 'css_columnas', label: 'Columnas CSS', available: supportsCSSColumns() },
    { id: 'webassembly', label: 'WebAssembly', available: hasProperty('WebAssembly') },
    { id: 'indexeddb', label: 'IndexedDB', available: hasProperty('indexedDB') },
    { id: 'localstorage', contract: 'localstorage', label: 'localStorage', available: supportsLocalStorage() },
    { id: 'service-worker', label: 'Service Worker', available: hasNestedProperty('navigator', 'serviceWorker') },
    { id: 'event-constructor', label: 'Constructor Event', available: canConstructEvent() },
    { id: 'pointer-events', label: 'Pointer Events', available: hasProperty('PointerEvent') },
    { id: 'touch-events', contract: 'eventos_tactiles', label: 'Eventos táctiles', available: supportsTouchEvents() },
    { id: 'animation-frame', label: 'requestAnimationFrame', available: hasProperty('requestAnimationFrame') }
  ];
}));
