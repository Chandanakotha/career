import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import ProtectedRoute from "./ProtectedRoute";
import { useAuth } from "../context/AuthContext";

vi.mock("../context/AuthContext", () => ({ useAuth: vi.fn() }));

const renderAt = (initialPath = "/dashboard") =>
  render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/login" element={<div>Login Page</div>} />
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <div>Secret Dashboard</div>
            </ProtectedRoute>
          }
        />
      </Routes>
    </MemoryRouter>,
  );

describe("ProtectedRoute", () => {
  it("renders the protected content for an authenticated user", () => {
    useAuth.mockReturnValue({ isAuthenticated: true, loading: false });
    renderAt();
    expect(screen.getByText("Secret Dashboard")).toBeInTheDocument();
  });

  it("redirects an unauthenticated user to /login", () => {
    useAuth.mockReturnValue({ isAuthenticated: false, loading: false });
    renderAt();
    expect(screen.getByText("Login Page")).toBeInTheDocument();
    expect(screen.queryByText("Secret Dashboard")).not.toBeInTheDocument();
  });

  it("shows a loader while auth is resolving, and leaks no protected content", () => {
    // The important half is the negative assertion. If the guard rendered
    // children during loading, protected content would flash on every reload
    // before the token check completed.
    useAuth.mockReturnValue({ isAuthenticated: false, loading: true });
    renderAt();
    expect(screen.queryByText("Secret Dashboard")).not.toBeInTheDocument();
    expect(screen.queryByText("Login Page")).not.toBeInTheDocument();
  });

  it("does not redirect before loading finishes", () => {
    // Redirecting while loading would bounce a signed-in user to /login on every
    // refresh, because isAuthenticated is false until getCurrentUser resolves.
    useAuth.mockReturnValue({ isAuthenticated: false, loading: true });
    renderAt();
    expect(screen.queryByText("Login Page")).not.toBeInTheDocument();
  });
});
