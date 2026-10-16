import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { Workspace } from "../app/page";
import { safeUrl } from "../lib/contracts";
const passage = {
  id: "synthetic/version/1",
  node_id: "synthetic/provision",
  verified: true,
  state: "present",
  text: "SYNTHETIC passage <script>alert(1)</script>",
  covered_from: "2025-11-21",
  covered_until: "2025-11-22",
  sources: [{ url: "javascript:alert(1)" }],
};
const answer = {
  status: "ok",
  as_of: "2025-11-21",
  claims: [{ text: "SYNTHETIC released claim", citations: [passage.id] }],
  evidence: [passage],
  rejected_claims: [
    { text: "SYNTHETIC rejected claim", flags: [{ kind: "unsupported" }] },
  ],
  coverage_gaps: [],
  date_warnings: [],
  abstained: false,
};
beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(
      async (url: string) =>
        new Response(
          JSON.stringify(
            url.endsWith("/answer")
              ? answer
              : url.includes("/catalog")
                ? { items: [] }
                : { items: [], status: "unknown" },
          ),
        ),
    ),
  );
});
it("opens citation evidence safely and separates withheld claims", async () => {
  const user = userEvent.setup();
  render(<Workspace />);
  await user.click(screen.getByText("The 2025 edition"));
  await user.click(screen.getByRole("button", { name: "Find an answer ↗" }));
  expect(await screen.findByText("SYNTHETIC released claim")).toBeVisible();
  await user.click(
    screen.getByRole("button", { name: "Inspect evidence 1.1" }),
  );
  expect(screen.getByText(passage.text)).toBeVisible();
  expect(
    screen.queryByRole("link", { name: "Original source ↗" }),
  ).not.toBeInTheDocument();
  expect(screen.getByText("SYNTHETIC rejected claim")).not.toBeVisible();
  await user.click(screen.getByText("1 withheld claim · review warnings"));
  expect(screen.getByText("Withheld — not part of the answer")).toBeVisible();
  expect(screen.getByText("SYNTHETIC rejected claim")).toBeVisible();
});
it("clears an old answer when the collection changes", async () => {
  const user = userEvent.setup();
  render(<Workspace />);
  await user.click(screen.getByText("The 2025 edition"));
  await user.click(screen.getByRole("button", { name: "Find an answer ↗" }));
  await screen.findByText("SYNTHETIC released claim");
  await user.selectOptions(screen.getByLabelText("Collection"), "historical");
  expect(
    screen.queryByText("SYNTHETIC released claim"),
  ).not.toBeInTheDocument();
  expect(screen.queryByText(passage.text)).not.toBeInTheDocument();
});
it("does not release a stale answer after a date change", async () => {
  let release: (v: Response) => void = () => {};
  vi.stubGlobal(
    "fetch",
    vi.fn((url: string) =>
      url.endsWith("/answer")
        ? new Promise<Response>((resolve) => {
            release = resolve;
          })
        : Promise.resolve(new Response(JSON.stringify({ items: [] }))),
    ),
  );
  const user = userEvent.setup();
  render(<Workspace />);
  await user.click(screen.getByText("The 2025 edition"));
  await user.click(screen.getByRole("button", { name: "Find an answer ↗" }));
  fireEvent.change(screen.getByLabelText("As-of date"), {
    target: { value: "2010-04-19" },
  });
  release(new Response(JSON.stringify(answer)));
  await waitFor(() =>
    expect(
      screen.getByRole("button", { name: "Find an answer ↗" }),
    ).toBeEnabled(),
  );
  expect(
    screen.queryByText("SYNTHETIC released claim"),
  ).not.toBeInTheDocument();
});
it("displays provider failure instead of a verified answer", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(
      async (url: string) =>
        new Response(
          JSON.stringify(
            url.endsWith("/answer")
              ? {
                  ...answer,
                  status: "error",
                  claims: [],
                  abstained: true,
                  message: "Provider unavailable",
                  answer: "No verified answer",
                }
              : { items: [] },
          ),
        ),
    ),
  );
  const user = userEvent.setup();
  render(<Workspace />);
  await user.click(screen.getByText("The 2025 edition"));
  await user.click(screen.getByRole("button", { name: "Find an answer ↗" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Provider unavailable",
  );
});
it("allows only http(s) source links", () => {
  expect(safeUrl("javascript:alert(1)")).toBeUndefined();
  expect(safeUrl("file:///secret")).toBeUndefined();
  expect(safeUrl("https://example.org/text")).toBe("https://example.org/text");
});
