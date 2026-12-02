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
  const marker = root.querySelector('[data-map-marker]');
  const fallback = root.querySelector('[data-map-fallback]');
  const center = [Number(root.dataset.longitude), Number(root.dataset.latitude)];
  try {
    const { Map, Marker, setWorkerUrl } = await import('./vendor/maplibre-gl/maplibre-gl.mjs');
    setWorkerUrl(new URL('./vendor/maplibre-gl/maplibre-gl-worker.mjs', import.meta.url).href);
    const map = new Map({ container, style, center, zoom: 16, interactive: false });
    map.getCanvas().tabIndex = -1;
    map.once('style.load', () => {
      for (const [layer, property, color] of colors) {
        if (map.getLayer(layer)) map.setPaintProperty(layer, property, color);
      }
    });
    map.once('load', () => {
      new Marker({ element: marker, anchor: 'bottom' }).setLngLat(center).addTo(map);
      marker.hidden = false;
      fallback.hidden = true;
    });
  } catch {
    // Keep the link available when the device cannot initialize WebGL.
  }
}
