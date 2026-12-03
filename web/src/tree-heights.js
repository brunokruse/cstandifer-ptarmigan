// How tall a full-grown tree stands, by the height of the ground under it. The numbers are measured Swiss canopy
// heights (data.json tree_heights_m, FOEN forest lidar); the French side borrows them.
//
// Each ground band gives the middle half of its trees (p25 to p75). A tree's own random number (0 to 1) picks where
// in that range it falls. Between band centres the range slides smoothly, so there is no step at a band edge.

// A band's centre in metres of ground height. An open band (no lower or no upper edge) is centred as far past its
// one edge as the neighbouring closed band's half width, so all centres sit evenly when the bands are even.
function bandCentres(bands) {
  return bands.map((band, i) => {
    if (band.ground_from_m != null && band.ground_to_m != null) return (band.ground_from_m + band.ground_to_m) / 2;
    const neighbour = bands[band.ground_from_m == null ? i + 1 : i - 1];
    const half = (neighbour.ground_to_m - neighbour.ground_from_m) / 2;
    return band.ground_from_m == null ? band.ground_to_m - half : band.ground_from_m + half;
  });
}

// A smooth step from 0 to 1 as t goes from 0 to 1 (flat at both ends, so the slope of the curve has no kink).
function smooth(t) {
  return t * t * (3 - 2 * t);
}

// Returns heightFor(groundM, r): the full-grown height in metres of a tree on ground groundM, for its random r.
export function createTreeHeights(table) {
  const bands = table.bands;
  const centres = bandCentres(bands);
  const last = bands.length - 1;

  // p25 and p75 at this ground height, blended between the two nearest band centres.
  function rangeAt(groundM) {
    if (groundM <= centres[0]) return [bands[0].p25, bands[0].p75];
    if (groundM >= centres[last]) return [bands[last].p25, bands[last].p75];
    let i = 0;
    while (groundM > centres[i + 1]) i++;
    const t = smooth((groundM - centres[i]) / (centres[i + 1] - centres[i]));
    const a = bands[i], b = bands[i + 1];
    return [a.p25 + (b.p25 - a.p25) * t, a.p75 + (b.p75 - a.p75) * t];
  }

  return function heightFor(groundM, r) {
    const [low, high] = rangeAt(groundM);
    return low + (high - low) * r;
  };
}
