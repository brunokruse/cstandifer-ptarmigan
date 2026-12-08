// Reading the greyscale mask pictures in world/exports/ (forest maps, forest limits, sides, ground changes), and
// finding cells on the grids they sit on. One place for this job, so every file reads masks the same way.
//
// A grid comes from world/exports/vegetation/manifest.json (grids.core_10m, grids.near_1m): `cell_m`, and where its
// top-left corner sits from the pass (`x_min_m_from_pass`, `y_max_m_from_pass`). North is -z in the scene, so row 0 is
// the north edge.

// One greyscale PNG as an array of bytes 0 to 255 (red channel), with its width in pixels (the masks are square).
export async function loadMaskBytes(url) {
  const image = new Image();
  image.src = url;
  await image.decode();
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(image, 0, 0);
  const rgba = ctx.getImageData(0, 0, image.width, image.height).data;
  const bytes = new Uint8Array(image.width * image.height);
  for (let i = 0; i < bytes.length; i++) bytes[i] = rgba[i * 4];
  return { bytes, size: image.width };
}

// The same picture as values 0 to 1.
export async function loadMaskValues(url) {
  const { bytes, size } = await loadMaskBytes(url);
  const values = new Float32Array(bytes.length);
  for (let i = 0; i < bytes.length; i++) values[i] = bytes[i] / 255;
  return { values, size };
}

// The cell holding scene point (x, z): { col, row }. May fall outside the grid; the caller checks.
export function cellAt(grid, x, z) {
  return {
    col: Math.floor((x - grid.x_min_m_from_pass) / grid.cell_m),
    row: Math.floor((grid.y_max_m_from_pass + z) / grid.cell_m),
  };
}

// The scene point [x, z] at the centre of cell (col, row). Fractions are fine (used to place line crossings).
export function cellCentre(grid, col, row) {
  return [grid.x_min_m_from_pass + (col + 0.5) * grid.cell_m, -grid.y_max_m_from_pass + (row + 0.5) * grid.cell_m];
}
