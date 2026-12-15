// Local, deterministic portraits from synthetic photographs. The mesh contains
// corresponding landmarks in a 256px square for each 5x5 atlas tile.
(() => {
  "use strict";
  if (customElements.get("mc-dating-portrait")) return;
  const size = 256;
  const atlases = new Map();
  const portraits = new Map();
  let geometry;

  function loadGeometry() {
    if (!geometry) {
      geometry = fetch("/meirchat/dating-faces.json?v=1").then(response => {
        if (!response.ok) throw new Error("Portre verileri yüklenemedi.");
        return response.json();
      }).catch(error => {
        geometry = null;
        throw error;
      });
    }
    return geometry;
  }

  function loadAtlas(index) {
    if (!atlases.has(index)) {
      const image = new Image();
      image.src = "/meirchat/dating-photo-" + index + ".webp?v=1";
      atlases.set(index, image.decode().then(() => image).catch(error => {
        atlases.delete(index);
        throw error;
      }));
    }
    return atlases.get(index);
  }

  function tile(ctx, image, index, points) {
    const width = image.naturalWidth / 5, height = image.naturalHeight / 5;
    ctx.drawImage(image, (index % 5) * width, Math.floor(index % 25 / 5) * height,
      width, height, 0, 0, size, size);
    const pixels = ctx.getImageData(0, 0, size, size).data;
    // Estimate ambient light and complexion on two cheeks and the forehead.
    const tone = [0, 0, 0];
    for (const point of [56, 57, 61]) {
      const x = points[point * 2], y = points[point * 2 + 1];
      for (let j = y - 4; j <= y + 4; j++) {
        for (let i = x - 4; i <= x + 4; i++) {
          for (let c = 0; c < 3; c++) tone[c] += pixels[(j * size + i) * 4 + c] / 243;
        }
      }
    }
    return {pixels, points, tone};
  }

  // Landmark order: 30 silhouette points, brows, eyes, nose, lips, cheeks,
  // chin and forehead. Keep the hairline and the outside of the face fixed.
  function weights(i) {
    if (i < 30) return [0, 0];
    if (i < 36) return [.76, 0];
    if (i < 44) return [1, 0];
    if (i < 46) return [.85, .1];
    if (i < 50) return [.24, .68];
    if (i < 56) return [0, 1];
    if (i < 60) return [.24, .24];
    return i === 60 ? [0, .35] : [.35, 0];
  }

  function landmarks(layers) {
    const base = layers[0].points;
    const result = [];
    for (let i = 0; i < base.length / 2; i++) {
      const [upper, lower] = weights(i);
      let x = base[i * 2], y = base[i * 2 + 1];
      // Align both sources to the bridge of the nose and the same head width.
      for (let j = 1; j <= 2; j++) {
        const p = layers[j].points;
        const scale = (base[48] - base[12]) / (p[48] - p[12]);
        const strength = (j === 1 ? upper : lower) * .58;
        x += strength * (base[88] + (p[i * 2] - p[88]) * scale - base[i * 2]);
        y += strength * (base[89] + (p[i * 2 + 1] - p[89]) * scale - base[i * 2 + 1]);
      }
      result.push({x, y, upper, lower});
    }
    return result;
  }

  function sample(face, a, b, c, u, v, w, channel) {
    const p = face.points;
    const x = u*p[2*a] + v*p[2*b] + w*p[2*c];
    const y = u*p[2*a+1] + v*p[2*b+1] + w*p[2*c+1];
    const offset = (Math.floor(y) * size + Math.floor(x)) * 4 + channel;
    const dx = x - Math.floor(x), dy = y - Math.floor(y);
    const pixels = face.pixels;
    const next = offset + size * 4;
    return (1-dy) * ((1-dx)*pixels[offset] + dx*pixels[offset+4]) +
      dy * ((1-dx)*pixels[next] + dx*pixels[next+4]);
  }

  // Match the ambient light without shifting the black point of pupils or
  // clipping bright teeth. The two linear segments meet at the skin midtone.
  function relight(value, from, to) {
    if (value < from) return value * to / Math.max(1, from);
    return 255 - (255 - value) * (255 - to) / Math.max(1, 255 - from);
  }

  // Rasterize once per visible portrait. Shared triangle edges are sampled
  // directly, avoiding hairline seams from antialiased canvas clip paths.
  function triangle(output, layers, points, a, b, c) {
    const A = points[a], B = points[b], C = points[c];
    const area = (B.y-C.y)*(A.x-C.x) + (C.x-B.x)*(A.y-C.y);
    if (Math.abs(area) < .01) return;
    const left = Math.ceil(Math.min(A.x, B.x, C.x)), right = Math.max(A.x, B.x, C.x);
    const top = Math.ceil(Math.min(A.y, B.y, C.y)), bottom = Math.max(A.y, B.y, C.y);
    const [base, eyes, mouth] = layers;
    for (let y = top; y <= bottom; y++) {
      for (let x = left; x <= right; x++) {
        const u = ((B.y-C.y)*(x-C.x) + (C.x-B.x)*(y-C.y)) / area;
        const v = ((C.y-A.y)*(x-C.x) + (A.x-C.x)*(y-C.y)) / area;
        const w = 1-u-v;
        if (Math.min(u,v,w) < -1e-6) continue;
        const hi = u*A.upper + v*B.upper + w*C.upper;
        const lo = u*A.lower + v*B.lower + w*C.lower;
        for (let k = 0; k < 3; k++) {
          const original = sample(base,a,b,c,u,v,w,k);
          const upper = relight(sample(eyes,a,b,c,u,v,w,k), eyes.tone[k], base.tone[k]);
          const lower = relight(sample(mouth,a,b,c,u,v,w,k), mouth.tone[k], base.tone[k]);
          output[(y*size+x)*4+k] = original*(1-hi-lo) + upper*hi + lower*lo;
        }
      }
    }
  }

  async function compose(ids, id) {
    const [data, ...images] = await Promise.all([loadGeometry(), ...ids.map(i => loadAtlas(Math.floor(i/25)))]);
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = size;
    const ctx = canvas.getContext("2d", {willReadFrequently:true});
    const layers = ids.map((i,j) => tile(ctx, images[j], i, data.faces[i]));
    const output = new ImageData(layers[0].pixels.slice(), size, size);
    const points = landmarks(layers);
    for (let i = 0; i < data.mesh.length; i += 3) {
      triangle(output.data, layers, points, data.mesh[i], data.mesh[i+1], data.mesh[i+2]);
    }
    ctx.putImageData(output, 0, 0);
    // Keep the edge of neighbouring cells outside the finished photograph.
    const frame = document.createElement("canvas");
    frame.width = frame.height = size;
    const view = frame.getContext("2d");
    const margin = 5 + id % 12;
    if (id % 2) {
      view.translate(size, 0);
      view.scale(-1, 1);
    }
    view.drawImage(canvas, margin, margin, size-2*margin, size-2*margin, 0, 0, size, size);
    return frame.toDataURL("image/jpeg", .95);
  }

  const visible = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      visible.unobserve(entry.target);
      entry.target.loadPhoto();
    }
  });

  customElements.define("mc-dating-portrait", class extends HTMLElement {
    connectedCallback() { visible.observe(this); }
    disconnectedCallback() { visible.unobserve(this); }
    async loadPhoto() {
      const ids = this.dataset.faces.split(",").map(Number);
      const id = Number(this.dataset.profile);
      if (!portraits.has(id)) {
        if (portraits.size >= 96) portraits.delete(portraits.keys().next().value);
        portraits.set(id, compose(ids, id));
      }
      try {
        const src = await portraits.get(id);
        this.style.backgroundImage = 'url("' + src + '")';
        this.style.backgroundSize = "cover";
        this.style.backgroundPosition = "center";
      } catch {
        portraits.delete(id);
        this.textContent = "Fotoğraf yüklenemedi";
      }
    }
  });
})();
