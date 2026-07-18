import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";

// jsdom implements neither of these, and Radix primitives (Select, Dialog,
// Tooltip) call them during layout. Without the stubs any component tree
// containing one throws before a single assertion runs.
if (!window.matchMedia) {
  window.matchMedia = (query) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  });
}

if (!window.ResizeObserver) {
  window.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
}

window.scrollTo = vi.fn();

// Node 22+ defines its own experimental `localStorage` on globalThis, which is
// undefined unless the process was started with --localstorage-file. Under
// Vitest's jsdom environment `window` *is* globalThis, so Node's property wins
// over jsdom's implementation and every `localStorage.x` call throws "Cannot
// read properties of undefined" — from setup, before any test body runs.
//
// Installing our own in-memory Storage sidesteps the collision and makes the
// behaviour identical regardless of Node version or CLI flags.
class MemoryStorage {
  #data = new Map();

  get length() {
    return this.#data.size;
  }

  key(index) {
    return Array.from(this.#data.keys())[index] ?? null;
  }

  getItem(key) {
    // Real Storage returns null for a miss and coerces values to strings.
    return this.#data.has(String(key)) ? this.#data.get(String(key)) : null;
  }

  setItem(key, value) {
    this.#data.set(String(key), String(value));
  }

  removeItem(key) {
    this.#data.delete(String(key));
  }

  clear() {
    this.#data.clear();
  }
}

const memoryStorage = new MemoryStorage();
for (const target of new Set([globalThis, window])) {
  Object.defineProperty(target, "localStorage", {
    configurable: true,
    writable: true,
    value: memoryStorage,
  });
}

beforeEach(() => {
  // Auth state lives in localStorage, so leaking it between tests would make a
  // test's result depend on which tests ran before it.
  window.localStorage.clear();
  // Unstubbed fetch means a test that forgets to mock it hits the real network,
  // hangs, and fails somewhere unrelated. Fail loudly at the call site instead.
  vi.spyOn(globalThis, "fetch").mockImplementation((url) => {
    throw new Error(`Unmocked fetch call to ${url}. Mock it in the test.`);
  });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});
