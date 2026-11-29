// The stand-in ptarmigan: a few simple shapes, walked with the keyboard.
// It follows the real ground (terrain.heightAt) and stays inside the terrain's walkable bounds.

import * as THREE from 'three';

function buildBird() {
  const bird = new THREE.Group();
  const plumage = new THREE.MeshLambertMaterial({ color: '#e9e4da' });
  const dark = new THREE.MeshLambertMaterial({ color: '#2a2622' });
  const red = new THREE.MeshLambertMaterial({ color: '#c8322a' });

  const body = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), plumage);
  body.scale.set(1, 0.8, 1.3);
  body.position.y = 1;

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.5, 12, 10), plumage);
  head.position.set(0, 1.7, 1);

  const beak = new THREE.Mesh(new THREE.ConeGeometry(0.12, 0.3, 6), dark);
  beak.rotation.x = Math.PI / 2;
  beak.position.set(0, 1.65, 1.55);

  // The red comb above the eye.
  const comb = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.12, 0.25), red);
  comb.position.set(0, 2.05, 1.05);

  const tail = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.2, 0.5), dark);
  tail.position.set(0, 1.1, -1.3);

  bird.add(body, head, beak, comb, tail);
  return bird;
}

export function createBird(config, terrain) {
  const mesh = buildBird();
  // The shapes above are about 2.6 units long; scale them to the bird's real length in metres.
  mesh.scale.setScalar(config.birdLength / 2.6);
  const keys = new Set();
  let heading = config.birdStart.heading;
  let stepPhase = 0;

  // Ignore keys while the year slider has focus, so arrows don't move both.
  window.addEventListener('keydown', (e) => { if (e.target.tagName !== 'INPUT') keys.add(e.code); });
  window.addEventListener('keyup', (e) => keys.delete(e.code));
  window.addEventListener('blur', () => keys.clear());

  const pressed = (...codes) => codes.some((c) => keys.has(c));

  mesh.position.set(config.birdStart.x, 0, config.birdStart.z);

  function update(dt) {
    const turn = (pressed('ArrowLeft', 'KeyA') ? 1 : 0) - (pressed('ArrowRight', 'KeyD') ? 1 : 0);
    const move = (pressed('ArrowUp', 'KeyW') ? 1 : 0) - (pressed('ArrowDown', 'KeyS') ? 1 : 0);
    const speed = pressed('ShiftLeft', 'ShiftRight') ? config.birdRunSpeed : config.birdWalkSpeed;

    heading += turn * config.birdTurnSpeed * dt;
    const x = mesh.position.x + Math.sin(heading) * move * speed * dt;
    const z = mesh.position.z + Math.cos(heading) * move * speed * dt;

    // Stay inside the part of the world with detailed ground.
    const b = terrain.bounds;
    mesh.position.x = THREE.MathUtils.clamp(x, b.minX, b.maxX);
    mesh.position.z = THREE.MathUtils.clamp(z, b.minZ, b.maxZ);

    // A small bob while walking.
    stepPhase += Math.abs(move) * speed * dt * 0.8;
    const bob = move !== 0 ? Math.abs(Math.sin(stepPhase * 6)) * 0.03 : 0;

    mesh.position.y = terrain.heightAt(mesh.position.x, mesh.position.z) + bob;
    mesh.rotation.y = heading;
  }

  return { mesh, update, heading: () => heading };
}
