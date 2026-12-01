/** A single authenticated HTTP boundary; user ownership is never sent as input. */
export class Api {
  constructor(private token: string = "") {}
  async request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
    const response = await fetch(`/api${path}`, {
      method,
      headers: {
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
        ...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      const detail = error.detail;
      throw new Error(
        Array.isArray(detail)
          ? detail
              .map((d) => `${d.loc?.slice(1).join(".")}: ${d.msg}`)
              .join("; ")
          : detail || `Request failed (${response.status})`,
      );
    }
    return response.status === 204 ? (undefined as T) : response.json();
  }
  async download(requestId: string, taskId: string, filename: string) {
    const response = await fetch(`/api/exports/${requestId}/files/${taskId}`, {
      headers: { Authorization: `Bearer ${this.token}` },
    });
    if (!response.ok)
      throw new Error(
        "Download unavailable. Please sign in again if your session expired.",
      );
    const url = URL.createObjectURL(await response.blob());
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}
