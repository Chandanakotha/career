const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// The browser's own message for a server that cannot be reached is "Failed to fetch".
const request = (url, options) =>
  fetch(url, options).catch(() => {
    throw new Error("The server is not answering right now. You can still try the demo from the login page.");
  });

const handleResponse = async (response) => {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const errorMsg = data.detail || "Something went wrong. Please try again.";
    throw new Error(errorMsg);
  }
  return data;
};

export const authService = {
  // Signs up a new user
  async signup(fullName, email, password) {
    const response = await request(`${API_URL}/api/auth/signup`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ full_name: fullName, email, password }),
    });
    return handleResponse(response);
  },

  // Logs in an existing user and returns token
  async login(email, password) {
    const response = await request(`${API_URL}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    return handleResponse(response);
  },

  // Verifies a recovery code and returns a short-lived reset token (no email sent)
  async verifyRecoveryCode(email, recoveryCode) {
    const response = await request(`${API_URL}/api/auth/recovery/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, recovery_code: recoveryCode }),
    });
    return handleResponse(response);
  },

  // Sets a new password using the reset token from verifyRecoveryCode.
  // Returns a freshly rotated recovery_code the user must save.
  async resetPasswordWithRecovery(resetToken, newPassword) {
    const response = await request(`${API_URL}/api/auth/recovery/reset`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reset_token: resetToken, new_password: newPassword }),
    });
    return handleResponse(response);
  },

  // Regenerates the recovery code for the logged-in user (shown once)
  async regenerateRecoveryCode(token) {
    const response = await request(`${API_URL}/api/auth/recovery/regenerate`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
    return handleResponse(response);
  },

  // Retrieves user details for the active session token
  async getCurrentUser(token) {
    const response = await request(`${API_URL}/api/auth/me`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return handleResponse(response);
  },
};
export default authService;
