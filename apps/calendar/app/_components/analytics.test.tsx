/**
 * T6: the one listener that turns clicks and form submits into events (Beta3-D10).
 *
 * The event builder is mocked, so these tests are about WHICH element is reported and how often, and stay green
 * while Beta3-K1 (what an event says) is open. The expected calls are written from the plan's listener rules.
 */
import { fireEvent, render } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Analytics } from "./analytics";

const { track, hookAtRender } = vi.hoisted(() => ({ track: vi.fn(), hookAtRender: vi.fn() }));

// The stand-in builder names an event after the element's `data-track`, and nothing else.
vi.mock("@/lib/analytics/events", () => ({
  toEvent: (element: Element) => ({ name: element.getAttribute("data-track"), data: {} }),
}));
vi.mock("@/lib/analytics/service", async (original) => {
  const real = await original<typeof import("@/lib/analytics/service")>();
  return { ...real, track };
});
// `next/script` needs Next's runtime. The stand-in records whether the before-send hook existed at the moment the
// script tag was rendered, which is the order that matters.
vi.mock("next/script", () => ({
  default: (props: Record<string, string>) => {
    hookAtRender(typeof (window as unknown as Record<string, unknown>)[props["data-before-send"] ?? ""]);
    return null;
  },
}));

beforeEach(() => {
  track.mockClear();
  document.body.innerHTML = "";
});

// Puts markup on the page beside the mounted listener. Links have no `href`, so jsdom never tries to navigate.
function mount(html: string) {
  const view = render(<Analytics siteId="site-1" />);
  const host = document.createElement("div");
  host.innerHTML = html;
  document.body.appendChild(host);
  return { view, find: (id: string) => host.querySelector(`#${id}`)! };
}
const names = () => track.mock.calls.map(([name]) => name);

// --- clicks ---------------------------------------------------------------------

describe("Analytics clicks", () => {
  it("has the before-send hook installed before the script tag renders", () => {
    // Proves: the script can never send a payload that has not been trimmed (Beta3-D9).
    mount("");
    expect(hookAtRender).toHaveBeenLastCalledWith("function");
  });

  it("reports the tracked ancestor of what was clicked, and nothing for an untracked element", () => {
    // Proves: event delegation works from any child, and plain text is not an event.
    const { find } = mount(`<a data-track="venue-link"><span id="child">x</span></a><p id="plain">y</p>`);
    fireEvent.click(find("child"));
    fireEvent.click(find("plain"));
    expect(names()).toEqual(["venue-link"]);
  });

  it("still counts a click a component stops from bubbling", () => {
    // Proves: the listener is in the capture phase, so a control library cannot hide a click.
    const { find } = mount(`<button id="b" data-track="clear-filters">x</button>`);
    find("b").addEventListener("click", (event) => event.stopPropagation());
    fireEvent.click(find("b"));
    expect(names()).toEqual(["clear-filters"]);
  });

  it("counts a middle click and ignores other auxiliary buttons", () => {
    // Proves: "open in a new tab" is counted; a right click, which only opens a menu, is not.
    const { find } = mount(`<a id="a" data-track="artist-link">x</a>`);
    fireEvent(find("a"), new MouseEvent("auxclick", { bubbles: true, button: 1 }));
    fireEvent(find("a"), new MouseEvent("auxclick", { bubbles: true, button: 2 }));
    expect(names()).toEqual(["artist-link"]);
  });

  it("removes its listeners when it unmounts", () => {
    // Proves: no second listener is left behind to count every click twice.
    const { view, find } = mount(`<button id="b" data-track="clear-filters">x</button>`);
    view.unmount();
    fireEvent.click(find("b"));
    expect(names()).toEqual([]);
  });
});

// --- forms (Beta3-D10) ----------------------------------------------------------

describe("Analytics forms", () => {
  it("counts a form on submit, not on a click inside it", () => {
    // Proves: clicking into a field is not the form being used.
    const { find } = mount(`<form id="f" data-track="gate-submit"><input id="i" /></form>`);
    fireEvent.click(find("i"));
    expect(names()).toEqual([]);
    fireEvent.submit(find("f"));
    expect(names()).toEqual(["gate-submit"]);
  });

  it("counts one submit by a tracked button once", () => {
    // Proves: one action is one event, not the button's click plus the form's submit. The click on a real submit
    // button makes jsdom submit the form, with the button as the submitter, as a browser does.
    const { find } = mount(
      `<form id="f" data-track="gate-submit"><button id="b" type="submit" data-track="gate-submit">x</button></form>`,
    );
    const submitted = vi.fn((event: Event) => event.preventDefault());
    find("f").addEventListener("submit", submitted);
    fireEvent.click(find("b"));
    expect(submitted).toHaveBeenCalledOnce();
    expect(names()).toEqual(["gate-submit"]);
  });
});
