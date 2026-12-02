import { mountSpeech } from './low-vision-speech.js';

const lowVisionKey = 'csdbf16-low-vision';
const settingsKey = 'csdbf16-low-vision-settings';
const cookieNoticeKey = 'csdbf16-cookie-notice-dismissed';
const root = document.documentElement;
const lowVisionButtons = [...document.querySelectorAll('[data-low-vision-toggle]')];
const panel = document.querySelector('#low-vision-panel');
const settings = panel.querySelector('details');
const form = settings.querySelector('form');
const controls = [...form.querySelectorAll('select, input')];
const mobileMenu = document.querySelector('[data-mobile-menu]');
const cookieNotice = document.querySelector('[data-cookie-notice]');
const stopSpeech = mountSpeech(panel);

function storedValue(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function storeValue(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Storage can be disabled by the browser.
  }
}

export function lowVisionEnabled() {
  return root.classList.contains('low-vision');
}

function setLowVision(enabled, returnFocus = panel.contains(document.activeElement)) {
  const wasEnabled = lowVisionEnabled();
  root.classList.toggle('low-vision', enabled);
  panel.hidden = !enabled;
  for (const button of lowVisionButtons) {
    button.setAttribute('aria-pressed', String(enabled));
  }
  if (enabled && !wasEnabled) settings.open = true;
  if (!enabled && wasEnabled) stopSpeech();
  if (!enabled && returnFocus) {
    const visibleButton = lowVisionButtons.find(button =>
      !button.closest('details:not([open])') && button.getClientRects().length
    );
    (visibleButton ?? mobileMenu.querySelector('summary')).focus({ preventScroll: true });
  }
}

function applySettings(save = false) {
  const values = Object.fromEntries(controls.map(control => [
    control.name, control.type === 'checkbox' ? control.checked : control.value,
  ]));
  root.dataset.lowVisionSize = values.size;
  root.dataset.lowVisionFont = values.font;
  root.dataset.lowVisionTheme = values.theme;
  root.toggleAttribute('data-low-vision-hide-images', !values.images);
  if (save) storeValue(settingsKey, JSON.stringify(values));
}

function restoreSettings() {
  form.reset();
  try {
    const saved = JSON.parse(storedValue(settingsKey));
    for (const control of controls) {
      const value = saved?.[control.name];
      if (control.type === 'checkbox') {
        if (typeof value === 'boolean') control.checked = value;
      } else if ([...control.options].some(option => option.value === value)) {
        control.value = value;
      }
    }
  } catch {
    // Invalid stored settings leave the form defaults in place.
  }
  applySettings();
}

function restorePreferences() {
  restoreSettings();
  setLowVision(storedValue(lowVisionKey) === '1');
  cookieNotice.hidden = storedValue(cookieNoticeKey) === '1';
}

restorePreferences();
for (const button of lowVisionButtons) {
  button.hidden = false;
  button.addEventListener('click', () => {
    const enabled = !lowVisionEnabled();
    setLowVision(enabled);
    storeValue(lowVisionKey, enabled ? '1' : '0');
    if (enabled) {
      mobileMenu.open = false;
      window.scrollTo({ top: 0, behavior: 'instant' });
      settings.querySelector('summary').focus({ preventScroll: true });
    }
  });
}

form.addEventListener('change', () => applySettings(true));
form.querySelector('[data-low-vision-reset]').addEventListener('click', () => {
  form.reset();
  applySettings(true);
});
form.querySelector('[data-low-vision-exit]').addEventListener('click', () => {
  setLowVision(false, true);
  storeValue(lowVisionKey, '0');
});

cookieNotice.querySelector('[data-cookie-dismiss]').addEventListener('click', () => {
  cookieNotice.hidden = true;
  storeValue(cookieNoticeKey, '1');
});

addEventListener('storage', event => {
  if (event.key === null) restorePreferences();
  if (event.key === settingsKey) restoreSettings();
  if (event.key === lowVisionKey) setLowVision(storedValue(lowVisionKey) === '1');
  if (event.key === cookieNoticeKey) cookieNotice.hidden = storedValue(cookieNoticeKey) === '1';
});
addEventListener('pageshow', event => {
  if (event.persisted) restorePreferences();
});
