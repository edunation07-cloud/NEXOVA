import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import ContentStudioPage from "./page";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("Content Studio", () => {
  it("labels missing integrations as not configured", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({ hindsight_configured: false, groq_configured: false }) }));
    render(<ContentStudioPage />);
    await waitFor(() => expect(screen.getByText("Hindsight: not configured")).toBeInTheDocument());
    expect(screen.getByText("Groq: not configured")).toBeInTheDocument();
  });

  it("does not report a brand as retained when the API rejects it", async () => {
    vi.stubGlobal("fetch", vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ hindsight_configured: false, groq_configured: false }) })
      .mockResolvedValueOnce({ ok: false, json: async () => ({ detail: "Hindsight is not configured" }) }));
    render(<ContentStudioPage />);
    await waitFor(() => expect(screen.getByText("Groq: not configured")).toBeInTheDocument());
    for (const [label, value] of [["Brand workspace ID", "north"], ["Brand name", "North"], ["Audience", "Readers"], ["Tone", "Warm"], ["Preferred content style", "Stories"], ["Things to avoid", "Hype"]]) {
      fireEvent.change(screen.getByLabelText(label), { target: { value } });
    }
    fireEvent.click(screen.getByRole("button", { name: "Save brand to Hindsight" }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Hindsight is not configured"));
    expect(screen.queryByText(/confirmed the brand information was retained/i)).not.toBeInTheDocument();
  });
});
