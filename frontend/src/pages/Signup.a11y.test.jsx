import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { Signup } from "./Signup";
import { AuthProvider } from "../context/AuthContext";

vi.mock("../services/authService", () => ({ default: { signup: vi.fn() } }));
vi.mock("../components/ui/Toast", () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}));

const renderSignup = () =>
  render(
    <MemoryRouter>
      <AuthProvider>
        <Signup />
      </AuthProvider>
    </MemoryRouter>,
  );

describe("Signup accessibility", () => {
  // getByLabelText only resolves when the label is genuinely associated with the
  // control (htmlFor/id, aria-labelledby, or wrapping). These captions rendered
  // fine visually while being invisible to a screen reader.
  it.each([
    ["Full Name", "signup-fullname"],
    ["Email Address", "signup-email"],
    ["Password", "signup-password"],
    ["Confirm Password", "signup-confirm-password"],
  ])("associates the %s label with its input", (label, id) => {
    renderSignup();
    const field = screen.getByLabelText(label, { exact: true });
    expect(field).toHaveAttribute("id", id);
  });

  it("gives every visible text input an accessible name", () => {
    const { container } = renderSignup();
    const inputs = container.querySelectorAll(
      'input:not([type="hidden"]):not([type="checkbox"])',
    );
    expect(inputs.length).toBeGreaterThan(0);

    for (const input of inputs) {
      const named =
        input.getAttribute("aria-label") ||
        input.getAttribute("aria-labelledby") ||
        (input.id && container.querySelector(`label[for="${input.id}"]`));
      expect(named, `input#${input.id || "(no id)"} has no accessible name`).toBeTruthy();
    }
  });
});
