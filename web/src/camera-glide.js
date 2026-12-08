// After the bird is dropped from the map, the camera flies from where it was down to the bird.
// The follow camera (camera.js) already sits at the new spot; each frame this blends from the old view toward that
// live view, rising in an arc on the way so the flight clears the ridges. At the end the two match exactly, so the
// hand-over has no jump. With reduced motion asked for in the system settings there is no flight: a plain cut.

import * as THREE from 'three';
import { GROUND_CLEARANCE_M } from './camera.js';

export function createCameraGlide({ seconds, lift, heightAt }) {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const fromPosition = new THREE.Vector3();
  const fromRotation = new THREE.Quaternion();
  const toRotation = new THREE.Quaternion();
  let progress = 1; // 1 means no flight under way

  // Call before the follow camera moves to the new spot, so the flight starts from the old view.
  function start(camera) {
    if (reducedMotion.matches) return;
    fromPosition.copy(camera.position);
    fromRotation.copy(camera.quaternion);
    progress = 0;
  }

  // Call each frame after the follow camera has placed itself.
  function apply(camera, dt) {
    if (progress >= 1) return;
    progress = Math.min(1, progress + dt / seconds);
    const t = THREE.MathUtils.smootherstep(progress, 0, 1);
    const distance = fromPosition.distanceTo(camera.position);
    const arc = Math.sin(Math.PI * t) * distance * lift;
    camera.position.lerpVectors(fromPosition, camera.position, t);
    camera.position.y += arc;
    // Never pass under the ground on the way. The same clearance the follow camera keeps, so the end matches.
    camera.position.y = Math.max(camera.position.y, heightAt(camera.position.x, camera.position.z) + GROUND_CLEARANCE_M);
    // Copied first: slerpQuaternions overwrites the camera's rotation before it reads the second one.
    toRotation.copy(camera.quaternion);
    camera.quaternion.slerpQuaternions(fromRotation, toRotation, t);
  }

  return { start, apply, active: () => progress < 1 };
}
