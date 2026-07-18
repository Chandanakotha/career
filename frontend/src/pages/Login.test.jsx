import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Login } from "./Login";
import authService from "../services/authService";

const navigate = vi.fn();
const loginUser = vi.fn();

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual("react-router-dom");
  return { ...actual, useNavigate: () => navigate };
});

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ loginUser }),
}));

vi.mock("../services/authService", () => ({
  default: { login: vi.fn() },
}));

vi.mock("../components/ui/Toast", () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}));

const renderLogin = () =>
  render(
    <MemoryRouter>
      <Login />
    </MemoryRouter>,
  );

// Exact labels, not /password/i — the page also has a "Forgot password?" link
// and a "Toggle password visibility" button, so a loose matcher is ambiguous.
const emailField = () => screen.getByLabelText("Email Address");
const passwordField = () => screen.getByLabelText("Password");

const fillAndSubmit = async (user, email, password) => {
  await user.type(emailField(), email);
  await user.type(passwordField(), password);
  await user.click(screen.getByRole("button", { name: /sign in|log in/i }));
};

describe("Login form", () => {
  beforeEach(() => {
    navigate.mockReset();
    loginUser.mockReset();
    authService.login.mockReset();
  });

  it("rejects an invalid email without calling the API", async () => {
    const user = userEvent.setup();
    renderLogin();

    await fillAndSubmit(user, "not-an-email", "secret123");

    expect(await screen.findByText(/valid email/i)).toBeInTheDocument();
    expect(authService.login).not.toHaveBeenCalled();
  });

  it("rejects a short password without calling the API", async () => {
    const user = userEvent.setup();
    renderLogin();

    await fillAndSubmit(user, "a@b.com", "123");

    expect(await screen.findByText(/at least 6 characters/i)).toBeInTheDocument();
    expect(authService.login).not.toHaveBeenCalled();
  });

  it("logs in and navigates to the dashboard on success", async () => {
    const user = userEvent.setup();
    authService.login.mockResolvedValue({
      access_token: "tok",
      user: { email: "a@b.com" },
    });
    renderLogin();

    await fillAndSubmit(user, "a@b.com", "secret123");

    await waitFor(() => expect(loginUser).toHaveBeenCalledWith("tok", { email: "a@b.com" }));
    expect(navigate).toHaveBeenCalledWith("/dashboard");
  });

  it("shows the API error message on bad credentials", async () => {
    const user = userEvent.setup();
    authService.login.mockRejectedValue(new Error("Incorrect email or password."));
    renderLogin();

    await fillAndSubmit(user, "a@b.com", "wrongpass");

    expect(await screen.findByText(/incorrect email or password/i)).toBeInTheDocument();
    expect(navigate).not.toHaveBeenCalled();
  });

  it("routes an unverified user to the verification page", async () => {
    const user = userEvent.setup();
    authService.login.mockRejectedValue(
      new Error("Your email address is not verified. Please verify your email first."),
    );
    renderLogin();

    await fillAndSubmit(user, "a@b.com", "secret123");

    await waitFor(() =>
      expect(navigate).toHaveBeenCalledWith("/verify-email", {
        state: { email: "a@b.com" },
      }),
    );
  });

  it("does not leak the password into the DOM as plain text", async () => {
    const user = userEvent.setup();
    renderLogin();

    const password = passwordField();
    await user.type(password, "secret123");

    expect(password).toHaveAttribute("type", "password");
  });
});
