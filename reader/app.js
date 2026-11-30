import '../vendor/foliate-js/view.js';
import { getSavedPosition, progressKey, savePosition } from './progress.mjs';

const fileInput = document.getElementById('book-input');
const reader = document.getElementById('reader');
const previousButton = document.getElementById('previous');
const nextButton = document.getElementById('next');
const tocSelect = document.getElementById('toc');
const titleElement = document.getElementById('book-title');
const emptyState = document.getElementById('empty-state');
const statusElement = document.getElementById('status');
const progressElement = document.getElementById('progress');
const progressLabel = document.getElementById('progress-label');

let activeProgressKey = null;
let storageAvailable = true;
let storageWarning = null;

function setStatus(message) {
  statusElement.textContent = message;
}

function titleForBook(book) {
  const title = book.metadata && book.metadata.title;
  if (typeof title === 'string') return title;
  if (title && typeof title === 'object') {
    const values = Object.keys(title).map((key) => title[key]);
    if (values.length) return values[0];
  }
  return 'Untitled book';
}

function appendTOC(items, depth) {
  items.forEach((item) => {
    if (item.href) {
      const option = document.createElement('option');
      option.value = item.href;
      option.textContent = `${'— '.repeat(depth)}${item.label || 'Section'}`;
      tocSelect.appendChild(option);
    }
    if (item.subitems) appendTOC(item.subitems, depth + 1);
  });
}

function saveReadingPosition(location) {
  if (typeof location.fraction !== 'number'
      || !Number.isFinite(location.fraction)) return;
  progressElement.value = location.fraction;
  progressLabel.textContent = `${Math.round(location.fraction * 100)}%`;

  if (!activeProgressKey || !storageAvailable) return;
  try {
    savePosition(window.localStorage, activeProgressKey, {
      cfi: location.cfi,
      fraction: location.fraction
    });
  } catch (error) {
    storageAvailable = false;
    storageWarning = `Progress could not be saved: ${error.message}`;
    setStatus(`Reading works, but ${storageWarning.toLowerCase()}`);
  }
}

reader.addEventListener('relocate', (event) => {
  saveReadingPosition(event.detail);
});

fileInput.addEventListener('change', async () => {
  const file = fileInput.files && fileInput.files[0];
  if (!file) return;

  const key = progressKey(file);
  let savedPosition = null;
  storageAvailable = true;
  storageWarning = null;
  try {
    savedPosition = getSavedPosition(window.localStorage, key);
  } catch (error) {
    storageAvailable = false;
    storageWarning = `Saved progress could not be read: ${error.message}`;
    setStatus(`Reading works, but ${storageWarning.toLowerCase()}`);
  }

  try {
    if (reader.book) reader.close();
    activeProgressKey = key;
    reader.hidden = false;
    emptyState.hidden = true;
    previousButton.disabled = false;
    nextButton.disabled = false;
    await reader.open(file);
    titleElement.textContent = titleForBook(reader.book);
    tocSelect.replaceChildren(tocSelect.options[0]);
    appendTOC(reader.book.toc || [], 0);
    tocSelect.disabled = tocSelect.options.length <= 1;
    if (savedPosition && savedPosition.cfi) {
      await reader.goTo(savedPosition.cfi);
    } else {
      await reader.goToFraction(savedPosition ? savedPosition.fraction : 0);
    }
    if (storageWarning) {
      setStatus(`EPUB opened. ${storageWarning}`);
    } else {
      setStatus(savedPosition === null
        ? 'EPUB opened. Progress will be saved on this device.'
        : 'EPUB opened. Restored the saved reading position.');
    }
  } catch (error) {
    reader.hidden = true;
    previousButton.disabled = true;
    nextButton.disabled = true;
    tocSelect.disabled = true;
    emptyState.hidden = false;
    setStatus(`Could not open this EPUB: ${error.message}`);
  }
});

previousButton.addEventListener('click', () => reader.goLeft());
nextButton.addEventListener('click', () => reader.goRight());
tocSelect.addEventListener('change', () => {
  if (tocSelect.value) reader.goTo(tocSelect.value);
});
