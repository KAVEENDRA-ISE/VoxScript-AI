class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.frame = new Int16Array(1600);
    this.i = 0;
    this.port.onmessage = () => {
      if (this.i) this.port.postMessage(this.frame.slice(0, this.i));
      this.port.postMessage(null);
      this.finished = true;
    };
  }
  process(inputs) {
    if (this.finished) return false;
    for (const sample of inputs[0]?.[0] || []) {
      this.frame[this.i++] = Math.max(-32768, Math.min(32767, sample * 32768));
      if (this.i === 1600) {
        this.port.postMessage(this.frame);
        this.i = 0;
      }
    }
    return true;
  }
}
registerProcessor("capture", Capture);
