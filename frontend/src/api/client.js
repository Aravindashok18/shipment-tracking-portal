import axios from "axios";

const TOKEN_KEY = "shiptrack.tokens";
const baseURL = import.meta.env.VITE_API_URL || "/api";

export const tokenStore = {
  get() {
    try {
      return JSON.parse(localStorage.getItem(TOKEN_KEY));
    } catch {
      return null;
    }
  },
  set(tokens) {
    localStorage.setItem(TOKEN_KEY, JSON.stringify(tokens));
  },
  clear() {
    localStorage.removeItem(TOKEN_KEY);
  },
};

const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const tokens = tokenStore.get();
  if (tokens?.access) {
    config.headers.Authorization = `Bearer ${tokens.access}`;
  }
  return config;
});

// When the access token expires, swap the refresh token for a new one and
// replay the request once. Concurrent 401s share a single refresh call.
const NO_REFRESH = ["/auth/login/", "/auth/register/", "/auth/refresh/"];
let refreshing = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const tokens = tokenStore.get();
    const canRetry =
      error.response?.status === 401 &&
      tokens?.refresh &&
      !original._retry &&
      !NO_REFRESH.some((path) => original.url.endsWith(path));

    if (!canRetry) return Promise.reject(error);

    original._retry = true;
    try {
      refreshing ??= axios
        .post(`${baseURL}/auth/refresh/`, { refresh: tokens.refresh })
        .finally(() => {
          refreshing = null;
        });
      const { data } = await refreshing;
      tokenStore.set({ ...tokens, access: data.access });
      original.headers.Authorization = `Bearer ${data.access}`;
      return api(original);
    } catch (refreshError) {
      tokenStore.clear();
      window.dispatchEvent(new Event("auth:logout"));
      return Promise.reject(refreshError);
    }
  }
);

/** Turn a DRF error response into one readable sentence. */
export function errorMessage(error, fallback = "Something went wrong. Please try again.") {
  const data = error?.response?.data;
  if (!data || typeof data !== "object") return error?.message || fallback;
  if (data.detail) return data.detail;

  const [field, value] = Object.entries(data)[0] || [];
  if (!field) return fallback;
  let message = Array.isArray(value) ? value[0] : value;
  if (message && typeof message === "object") message = Object.values(message).flat()[0];
  if (field === "non_field_errors") return message;
  return `${field.replace(/_/g, " ")}: ${message}`;
}

export default api;
