// The year clock. It runs on its own like an installation (decision 2026-11-23): 1850 to 2100, then it loops
// back to the first year. At today it pauses and asks for a future; main.js picks one for the visitor if nobody
// answers in time. A hidden year slider can jump to any year for demos.

export function createClock({ firstYear, lastYear, todayYear, yearsPerMinute, onNeedFuture, onLoop }) {
  const state = { year: firstYear, playing: true, future: null, waitingForChoice: false, loops: 0 };

  function setYear(year) {
    let next = Math.min(Math.max(year, firstYear), lastYear);

    // Going back before today clears the future, so running forward asks again.
    if (next < todayYear) state.future = null;

    // No going past today until a future is chosen.
    if (next > todayYear && !state.future) {
      next = todayYear;
      askForFuture();
    }
    state.year = next;
  }

  function askForFuture() {
    if (state.waitingForChoice) return;
    state.waitingForChoice = true;
    state.playing = false;
    onNeedFuture();
  }

  function chooseFuture(future) {
    state.future = future;
    state.waitingForChoice = false;
    state.playing = true;
  }

  function tick(dt) {
    if (!state.playing) return;
    setYear(state.year + (yearsPerMinute / 60) * dt);
    // At the end, start again from the first year.
    if (state.year >= lastYear) {
      state.loops += 1;
      state.future = null;
      state.year = firstYear;
      if (onLoop) onLoop(state.loops);
    }
  }

  function togglePlay() {
    if (state.waitingForChoice) return;
    state.playing = !state.playing;
  }

  return { state, setYear, chooseFuture, tick, togglePlay };
}
