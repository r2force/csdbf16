const lowVisionKey = 'csdbf16-low-vision';
const cookieNoticeKey = 'csdbf16-cookie-notice-dismissed';
const root = document.documentElement;
const lowVisionButtons = document.querySelectorAll('[data-low-vision-toggle]');
const cookieNotice = document.querySelector('[data-cookie-notice]');

function preference(key) {
  try {
    return localStorage.getItem(key) === '1';
  } catch {
    return false;
  }
}

function savePreference(key, enabled) {
  try {
    localStorage.setItem(key, enabled ? '1' : '0');
  } catch {
    // Storage can be disabled by the browser.
  }
}

export function lowVisionEnabled() {
  return root.classList.contains('low-vision');
}

function setLowVision(enabled) {
  root.classList.toggle('low-vision', enabled);
  for (const button of lowVisionButtons) {
    button.setAttribute('aria-pressed', String(enabled));
  }
}

function restorePreferences() {
  setLowVision(preference(lowVisionKey));
  cookieNotice.hidden = preference(cookieNoticeKey);
}

restorePreferences();
for (const button of lowVisionButtons) {
  button.hidden = false;
  button.addEventListener('click', () => {
    const enabled = !lowVisionEnabled();
    setLowVision(enabled);
    savePreference(lowVisionKey, enabled);
  });
}

cookieNotice.querySelector('[data-cookie-dismiss]').addEventListener('click', () => {
  cookieNotice.hidden = true;
  savePreference(cookieNoticeKey, true);
});

addEventListener('storage', event => {
  if ([null, lowVisionKey, cookieNoticeKey].includes(event.key)) restorePreferences();
});
addEventListener('pageshow', event => {
  if (event.persisted) restorePreferences();
});
