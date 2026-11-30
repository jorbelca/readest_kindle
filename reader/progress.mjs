export function progressKey(file) {
  const descriptor = [
    file.name,
    file.size,
    file.lastModified || 0
  ].map(String).join(':');
  return `readest-kindle:progress:${encodeURIComponent(descriptor)}`;
}

export function parseSavedFraction(value) {
  if (typeof value !== 'string' || value.trim() === '') return null;
  const fraction = Number(value);
  return Number.isFinite(fraction) && fraction >= 0 && fraction <= 1
    ? fraction
    : null;
}

export function parseSavedPosition(value) {
  if (typeof value !== 'string' || value.trim() === '') return null;

  let position;
  try {
    position = JSON.parse(value);
  } catch (error) {
    const fraction = parseSavedFraction(value);
    return fraction === null ? null : { cfi: null, fraction };
  }

  if (typeof position === 'number') {
    const fraction = parseSavedFraction(value);
    return fraction === null ? null : { cfi: null, fraction };
  }
  if (!position || typeof position !== 'object') return null;
  const fraction = parseSavedFraction(String(position.fraction));
  if (fraction === null) return null;
  return {
    cfi: typeof position.cfi === 'string' && position.cfi.length
      ? position.cfi
      : null,
    fraction
  };
}

export function getSavedPosition(storage, key) {
  return parseSavedPosition(storage.getItem(key));
}

export function savePosition(storage, key, position) {
  if (!Number.isFinite(position.fraction)
      || position.fraction < 0 || position.fraction > 1) {
    throw new RangeError('Reading progress must be a finite fraction between 0 and 1.');
  }
  if (typeof position.cfi !== 'string' || position.cfi.length === 0) {
    throw new TypeError('Reading position must include a CFI.');
  }
  storage.setItem(key, JSON.stringify({
    cfi: position.cfi,
    fraction: position.fraction
  }));
}
