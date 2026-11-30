import assert from 'node:assert/strict';
import test from 'node:test';
import {
  getSavedPosition,
  parseSavedFraction,
  parseSavedPosition,
  progressKey,
  savePosition
} from '../reader/progress.mjs';

test('progress keys distinguish files with the same name but different metadata', () => {
  const first = progressKey({ name: 'book.epub', size: 100, lastModified: 1 });
  const second = progressKey({ name: 'book.epub', size: 200, lastModified: 1 });

  assert.notEqual(first, second);
  assert.match(first, /^readest-kindle:progress:/);
});

test('saved fractions accept boundaries and reject malformed or out-of-range values', () => {
  assert.equal(parseSavedFraction('0'), 0);
  assert.equal(parseSavedFraction('1'), 1);
  assert.equal(parseSavedFraction('0.45'), 0.45);
  assert.equal(parseSavedFraction(''), null);
  assert.equal(parseSavedFraction('NaN'), null);
  assert.equal(parseSavedFraction('-0.1'), null);
  assert.equal(parseSavedFraction('1.1'), null);
});

test('saved positions preserve CFI and retain legacy fraction-only progress', () => {
  assert.deepEqual(parseSavedPosition('{"cfi":"epubcfi(/6/4)","fraction":0.45}'), {
    cfi: 'epubcfi(/6/4)',
    fraction: 0.45
  });
  assert.deepEqual(parseSavedPosition('0.45'), { cfi: null, fraction: 0.45 });
  assert.equal(parseSavedPosition('not a position'), null);
});

test('reading positions round-trip through storage and reject invalid writes', () => {
  const values = new Map();
  const storage = {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value)
  };
  const key = 'book';
  const position = { cfi: 'epubcfi(/6/4)', fraction: 0.63 };

  savePosition(storage, key, position);
  assert.deepEqual(getSavedPosition(storage, key), position);
  assert.throws(() => savePosition(storage, key, { ...position, fraction: 1.5 }), RangeError);
  assert.throws(() => savePosition(storage, key, { ...position, fraction: Number.NaN }), RangeError);
  assert.throws(() => savePosition(storage, key, { ...position, cfi: null }), TypeError);
  assert.deepEqual(getSavedPosition(storage, key), position);
});
