const { test, expect } = require("@playwright/test");

const firstWeek = "2026-11-30";
const rows = [
  {
    id: "lecture:2026-11-30",
    timetable_id: "lecture",
    date: firstWeek,
    day: "Monday",
    course_code: "PCL 401",
    course_title: "Clinical Pharmacology",
    time_slot: "09:00 - 10:30",
    venue: "Lecture Hall",
    start_time: null,
    start_time_local: "09:00:00",
    end_time_local: "10:30:00",
  },
  {
    id: "lab:2026-11-30",
    timetable_id: "lab",
    date: firstWeek,
    day: "Monday",
    course_code: "PCT 401",
    course_title: "Pharmaceutics Lab",
    time_slot: "10:00 - 11:30",
    venue: null,
    start_time: "10:00",
    start_time_local: null,
    end_time_local: null,
  },
];

test.use({ timezoneId: "Africa/Lagos" });

test.beforeEach(async ({ page }) => {
  // 23:35 UTC Sunday is already Monday on the student dashboard.
  await page.clock.setFixedTime(new Date("2026-11-29T23:35:00Z"));
});

test("Home leads to the timetable and day selection does not reload its week", async ({ page }) => {
  const requested = [];
  await page.route("**/api/v1/timetable?**", (route) => {
    const url = new URL(route.request().url());
    const start = url.searchParams.get("start_date");
    requested.push([start, url.searchParams.get("end_date")]);
    return route.fulfill({ json: start === firstWeek ? rows : [] });
  });

  await page.goto("/app?state=classes");
  await expect(page.getByText("Sample pharmacology class", { exact: true }).first()).toBeVisible();
  const opener = page.locator('a[href="?modal=planner&tab=timetable"]:visible').first();
  await opener.click();
  await expect(page).toHaveURL(/modal=planner&tab=timetable/);
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: "Today · Monday 30 November" })).toBeVisible();
  await expect(dialog.getByText("PCL 401 · Lecture Hall", { exact: true })).toBeVisible();
  await expect(dialog.getByText("PCT 401", { exact: true })).toBeVisible();
  await expect(dialog.getByText("09:00 - 10:30", { exact: true })).toBeVisible();
  expect(requested).toContainEqual([firstWeek, "2026-12-06"]);
  const initialRequests = requested.length;
  await dialog.getByRole("button", { name: "Tuesday 1 December", exact: true }).click();
  await expect(dialog.getByText("No classes are scheduled for this day.")).toBeVisible();
  await dialog.getByRole("button", { name: "Today", exact: true }).click();
  await expect(dialog.getByText("Pharmaceutics Lab", { exact: true })).toBeVisible();
  expect(requested).toHaveLength(initialRequests);

  await dialog.getByRole("button", { name: "Next week" }).click();
  await expect(dialog.getByRole("heading", { name: "Week of Dec 7, 2026" })).toBeVisible();
  await expect(dialog.getByText("No classes are scheduled for this day.")).toBeVisible();
  expect(requested.at(-1)).toEqual(["2026-12-07", "2026-12-13"]);
  await dialog.getByRole("button", { name: "Today", exact: true }).click();
  await expect(dialog.getByText("Clinical Pharmacology", { exact: true })).toBeVisible();
  await page.reload();
  await expect(dialog.getByText("Clinical Pharmacology", { exact: true })).toBeVisible();
});

test("narrow mobile distinguishes an outage from an empty day and retries the same week", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 674 });
  let outage = true;
  await page.route("**/api/v1/timetable?**", (route) => {
    return outage
      ? route.fulfill({ status: 503, json: { detail: "Synthetic storage outage" } })
      : route.fulfill({ json: rows });
  });
  await page.goto("/app?modal=planner&tab=timetable");
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("alert")).toHaveText("Your timetable could not be loaded.");
  await expect(dialog.getByText("No classes are scheduled for this day.")).toHaveCount(0);
  outage = false;
  await dialog.getByRole("button", { name: "Retry", exact: true }).click();
  await expect(dialog.getByText("Clinical Pharmacology", { exact: true })).toBeVisible();
  expect(await dialog.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true);
  await page.route("**/api/v1/tasks/page?**", (route) =>
    route.fulfill({ json: { items: [], next_offset: null } })
  );
  await dialog.getByRole("tab", { name: "Timetable" }).press("ArrowRight");
  await expect(dialog.getByRole("tab", { name: "Tasks" })).toHaveAttribute("aria-selected", "true");
  await dialog.getByRole("tab", { name: "Tasks" }).press("Home");
  await expect(dialog.getByRole("tab", { name: "Timetable" })).toBeFocused();
  await expect(dialog.getByText("Clinical Pharmacology", { exact: true })).toBeVisible();
  await dialog.getByRole("button", { name: "Close study planner", exact: true }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page).not.toHaveURL(/modal=planner/);
});

test("Home shows genuine empty states with no Learn link", async ({ page }) => {
  await page.goto("/app");
  await expect(page.getByRole("heading", { name: "Your next session starts here" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Learn preview" })).toHaveCount(0);
  await expect(page.getByText("No chats yet.").first()).toBeVisible();
  await expect(page.locator('a[href="/app/learn"]')).toHaveCount(0);
  await expect(page.locator(".dashboard-sample-badge")).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Study streak" })).toContainText("0 day streak");
  await expect(page.getByRole("heading", { name: "No upcoming classes" })).toBeVisible();
});

test("Home reports unavailable materials and study data without showing empty values", async ({
  page,
}) => {
  await page.goto("/app?state=unavailable");
  await expect(page.getByText("We couldn't load your recent materials.")).toBeVisible();
  await expect(page.getByText("Study activity is unavailable.")).toBeVisible();
  await expect(page.getByText("0 day streak")).toHaveCount(0);
  await expect(page.getByText("Your next session starts here")).toHaveCount(0);
  await expect(page.getByText("Chat history is unavailable.").first()).toBeVisible();
});

test("mobile Chat recents distinguish empty history from an unavailable response", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 740 });
  await page.goto("/app/chat");
  const recent = page.getByRole("region", { name: "Recent", exact: true });
  await expect(recent.getByText("Your chats and opened documents will appear here.")).toBeVisible();
  await expect(recent.locator(".study-chat-recent-card")).toHaveCount(0);

  await page.goto("/app/chat?state=unavailable");
  await expect(recent.getByRole("alert")).toContainText("Some recent activity couldn't be loaded.");
  await expect(recent.getByText("Your chats and opened documents will appear here.")).toHaveCount(
    0
  );
  await expect(recent.locator(".study-chat-recent-card")).toHaveCount(0);
});
