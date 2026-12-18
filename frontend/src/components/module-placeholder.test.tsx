import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ModulePlaceholder } from "./module-placeholder";

describe("ModulePlaceholder", () => {
  it("shows module heading and placeholder status", () => {
    render(<ModulePlaceholder title="Analytics" description="Performance data goes here." />);
    expect(screen.getByRole("heading", { name: "Analytics" })).toBeInTheDocument();
    expect(screen.getByText("Foundation preview")).toBeInTheDocument();
  });
});
