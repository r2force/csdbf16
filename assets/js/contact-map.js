const style = 'https://tiles.openfreemap.org/styles/bright';
const colors = [
  ['background', 'background-color', '#fff4df'],
  ['landuse-residential', 'fill-color', '#fff0d8'],
  ['park', 'fill-color', '#c4e9a9'],
  ['water', 'fill-color', '#9cdef4'],
  ['building', 'fill-color', '#f4d0ad'],
];

export async function mountMap(root) {
  const container = root.querySelector('[data-map-view]');
  const center = [Number(root.dataset.longitude), Number(root.dataset.latitude)];
  const { Map, setWorkerUrl } = await import('./vendor/maplibre-gl/maplibre-gl.mjs');
  setWorkerUrl(new URL('./vendor/maplibre-gl/maplibre-gl-worker.mjs', import.meta.url).href);
  const map = new Map({ container, style, center, zoom: 16, interactive: false, attributionControl: false });
  map.once('style.load', () => {
    for (const [layer, property, color] of colors) {
      if (map.getLayer(layer)) map.setPaintProperty(layer, property, color);
    }
  });

  let failed = false;
  map.on('error', () => {
    failed = true;
    container.classList.remove('map-ready');
  });
  map.on('webglcontextlost', () => container.classList.remove('map-ready'));
  map.on('idle', () => {
    if (!failed) container.classList.add('map-ready');
  });
}
