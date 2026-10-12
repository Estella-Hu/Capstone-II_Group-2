import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { AnalysisDetailsPanel } from "../AnalysisDetailsPanel";

function Harness() {
  const [tab, setTab] = useState<"analysis" | "memory">("analysis");
  return <AnalysisDetailsPanel open visible tab={tab} onTabChange={setTab} onClose={jest.fn()}
    analysis={<p>Execution results</p>} memory={<p>Saved scope</p>} />;
}

test("switching tabs reveals memory without placing it in the chat composer", async () => {
  render(<Harness />);
  expect(screen.getByText("Execution results")).toBeVisible();
  await userEvent.click(screen.getByRole("tab", { name: "Schema Memory" }));
  expect(screen.getByText("Saved scope")).toBeVisible();
  expect(screen.queryByText("Execution results")).not.toBeInTheDocument();
});

test("arrow keys move focus and select the adjacent tab", async () => {
  render(<Harness />);
  screen.getByRole("tab", { name: "Analysis", exact: true }).focus();
  await userEvent.keyboard("{ArrowRight}");
  expect(screen.getByRole("tab", { name: "Schema Memory" })).toHaveFocus();
  expect(screen.getByText("Saved scope")).toBeVisible();
});

test("closed desktop panel renders no content", () => {
  render(<AnalysisDetailsPanel open={false} visible={false} tab="memory" onTabChange={jest.fn()} onClose={jest.fn()}
    analysis={<p>Execution</p>} memory={<p>Saved scope</p>} />);
  expect(screen.queryByText("Saved scope")).not.toBeInTheDocument();
});
