export function speak(text, onend, options = {}) {
  if (!text) return;
  if (!("speechSynthesis" in window)) {
    if (onend) onend();
    return;
  }
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = options.lang || "en-US";
  utter.rate = options.rate || 0.86;
  utter.onend = () => onend && onend();
  window.speechSynthesis.speak(utter);
}

export function canRecognize() {
  return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
}

export function recognizeOnce() {
  return new Promise((resolve, reject) => {
    const Ctor = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Ctor) {
      reject(new Error("no-speech-recognition"));
      return;
    }
    const rec = new Ctor();
    rec.lang = "en-US";
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onresult = (event) => resolve(event.results[0][0].transcript);
    rec.onerror = (event) => reject(event);
    rec.start();
  });
}

const NOTE_FREQ = {
  C4: 261.63, D4: 293.66, E4: 329.63, F4: 349.23, G4: 392.0, A4: 440.0,
};

export function playMelody(melody) {
  if (!melody || !melody.notes) return Promise.resolve();
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const beat = 60 / (melody.tempo || 100);
  melody.notes.forEach((note, index) => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.frequency.value = NOTE_FREQ[note] || 330;
    osc.type = "triangle";
    gain.gain.value = 0.04;
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(ctx.currentTime + index * beat);
    osc.stop(ctx.currentTime + index * beat + beat * 0.85);
  });
  return new Promise((resolve) => setTimeout(resolve, melody.notes.length * beat * 1000));
}
