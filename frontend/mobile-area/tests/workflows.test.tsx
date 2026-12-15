import { beforeEach, describe, expect, it, jest } from "@jest/globals";
import { render, screen, userEvent, within } from "@testing-library/react-native";

import { logout } from "@/api/auth";
import { listWorkflows, setWorkflowOn, type Workflow } from "@/api/workflows";
import Workflows from "@/app/(tabs)/workflows";

const mockReplace = jest.fn();

jest.mock("expo-router", () => ({ router: { replace: (href: string) => mockReplace(href) } }));
jest.mock("@/api/auth", () => ({ logout: jest.fn() }));
jest.mock("@/api/workflows", () => ({ listWorkflows: jest.fn(), setWorkflowOn: jest.fn() }));

const mockList = jest.mocked(listWorkflows);
const mockSetOn = jest.mocked(setWorkflowOn);
const mockLogout = jest.mocked(logout);

const recently = new Date(Date.now() - 5 * 60_000).toISOString();

function workflow(id: number, name: string, enable: boolean): Workflow {
  return { id, name, enable, created_at: recently, updated_at: recently };
}

const mailAlert = workflow(1, "Mail alert", true);
const morningReminder = workflow(2, "Morning reminder", false);

async function renderWorkflows() {
  await render(<Workflows />);
  return userEvent.setup();
}

beforeEach(() => {
  mockReplace.mockClear();
  mockList.mockReset();
  mockSetOn.mockReset();
  mockLogout.mockReset().mockResolvedValue(undefined);
});

describe("automations screen", () => {
  it("lists the automations with their state", async () => {
    mockList.mockResolvedValue([mailAlert, morningReminder]);
    await renderWorkflows();

    const card = within(await screen.findByTestId("workflow-1"));
    expect(card.getByRole("header", { name: "Mail alert" })).toBeOnTheScreen();
    expect(card.getByText("On")).toBeOnTheScreen();
    expect(card.getByText(" · updated 5 minutes ago")).toBeOnTheScreen();
    expect(screen.getByRole("switch", { name: "Mail alert" })).toBeChecked();
    expect(screen.getByRole("switch", { name: "Morning reminder" })).not.toBeChecked();
  });

  it("says when there is no automation", async () => {
    mockList.mockResolvedValue([]);
    await renderWorkflows();

    expect(await screen.findByText("No automations yet.")).toBeOnTheScreen();
  });

  it("offers to try again when the list can't be loaded", async () => {
    mockList.mockRejectedValueOnce(new TypeError("Network request failed")).mockResolvedValue([mailAlert]);
    const user = await renderWorkflows();

    await user.press(await screen.findByRole("button", { name: "Try again" }));

    expect(await screen.findByRole("switch", { name: "Mail alert" })).toBeOnTheScreen();
  });

  it("goes back to the login screen when the token is no longer valid", async () => {
    mockList.mockResolvedValue({ status: 401 });
    await renderWorkflows();

    await screen.findByLabelText("Loading");
    expect(mockLogout).toHaveBeenCalled();
    expect(mockReplace).toHaveBeenCalledWith("/login");
  });

  it("turns an automation off, then undoes it", async () => {
    mockList.mockResolvedValue([mailAlert]);
    mockSetOn.mockResolvedValue(true);
    const user = await renderWorkflows();

    await user.press(await screen.findByRole("switch", { name: "Mail alert" }));

    expect(mockSetOn).toHaveBeenLastCalledWith(1, false);
    expect(await screen.findByText('"Mail alert" turned off.')).toBeOnTheScreen();
    expect(screen.getByRole("switch", { name: "Mail alert" })).not.toBeChecked();

    await user.press(screen.getByRole("button", { name: "Undo" }));

    expect(mockSetOn).toHaveBeenLastCalledWith(1, true);
    expect(await screen.findByText('"Mail alert" turned on.')).toBeOnTheScreen();
    expect(screen.getByRole("switch", { name: "Mail alert" })).toBeChecked();
  });

  it("puts the switch back when the server refuses", async () => {
    mockList.mockResolvedValue([mailAlert]);
    mockSetOn.mockResolvedValue(false);
    const user = await renderWorkflows();

    await user.press(await screen.findByRole("switch", { name: "Mail alert" }));

    expect(await screen.findByText('Couldn\'t turn off "Mail alert". Try again.')).toBeOnTheScreen();
    expect(screen.getByRole("switch", { name: "Mail alert" })).toBeChecked();
  });
});
