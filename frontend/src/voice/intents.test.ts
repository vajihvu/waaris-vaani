import { describe, it, expect } from "vitest";
import { classifyIntent } from "./intents";

describe("classifyIntent (TESTING.md §2.6)", () => {
  it("recognises CONFIRM", () => {
    expect(classifyIntent("theek hai")).toEqual({ intent: "CONFIRM" });
    expect(classifyIntent("Haan sahi hai")).toEqual({ intent: "CONFIRM" });
    expect(classifyIntent("ठीक है")).toEqual({ intent: "CONFIRM" });
  });

  it("recognises CORRECT with payload", () => {
    expect(classifyIntent("nahi, Mahesh chhota hai")).toEqual({
      intent: "CORRECT",
      payload: "nahi, Mahesh chhota hai",
    });
    expect(classifyIntent("badalna hai")).toEqual({
      intent: "CORRECT",
      payload: "badalna hai",
    });
  });

  it("recognises REPLAY and STOP", () => {
    expect(classifyIntent("dobara")).toEqual({ intent: "REPLAY" });
    expect(classifyIntent("phir se")).toEqual({ intent: "REPLAY" });
    expect(classifyIntent("ruko")).toEqual({ intent: "STOP" });
  });

  it("returns UNKNOWN for unrelated text", () => {
    expect(classifyIntent("aaj mausam accha hai")).toEqual({ intent: "UNKNOWN" });
  });
});
