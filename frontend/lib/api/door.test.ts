import { describe, expect, it } from "vitest";
import { mayPass, passedHeaders } from "./door";

const h = (o: Record<string, string>) => new Headers(o);

describe("the door", () => {
  it("lets our own pages in", () => {
    expect(mayPass("POST", h({ host: "localhost:3090", origin: "http://localhost:3090" }))).toBe(true);
    expect(mayPass("GET", h({ host: "127.0.0.1:3000" }))).toBe(true);
  });
  it("turns another site's page away", () => {
    expect(mayPass("POST", h({ host: "localhost:3090", origin: "https://evil.example" }))).toBe(false);
    expect(mayPass("POST", h({ host: "localhost:3090", origin: "null" }))).toBe(false);
    expect(mayPass("POST", h({ host: "localhost:3090", origin: "http://localhost:9999" }))).toBe(false);
    expect(mayPass("DELETE", h({ host: "localhost:3090", "sec-fetch-site": "cross-site" }))).toBe(false);
  });
  it("turns a rebound domain away, even for reading", () => {
    expect(mayPass("GET", h({ host: "evil.example:3090" }))).toBe(false);
    expect(mayPass("GET", h({ host: "localhost.evil.example" }))).toBe(false);
  });
  it("knows the extra names it was given", () => {
    expect(mayPass("GET", h({ host: "nova.tailnet:3090" }), "nova.tailnet, other")).toBe(true);
  });
  it("passes on only what the backend needs", () => {
    const out = passedHeaders(h({ "content-type": "application/json", cookie: "a=b", origin: "x" }));
    expect([...out.keys()]).toEqual(["content-type"]);
  });
});
