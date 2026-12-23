"use client";

/**
 * Loads the analytics script and listens for every tracked click and form submit on the page. Rendered once by the
 * root layout, only when analytics is on (lib/analytics/config.ts).
 *
 * One listener on the document instead of a handler per link, so the Server Components that hold most links stay
 * Server Components: an element is tracked by giving it a `data-track` attribute, nothing more.
 */
import Script from "next/script";
import { useEffect } from "react";
import { toEvent } from "@/lib/analytics/events";
import { installBeforeSend, scriptProps, track } from "@/lib/analytics/service";

// At module load, not in an effect: the hook must exist before the script can run, or a first page view would go
// out untrimmed. There is no `window` when this module is evaluated on the server.
if (typeof window !== "undefined") installBeforeSend(window);

function report(element: Element | null | undefined) {
  if (!element) return;
  const event = toEvent(element, window.location.pathname);
  if (event) track(event.name, event.data);
}

const trackedAncestor = (target: EventTarget | null) =>
  target instanceof Element ? target.closest("[data-track]") : null;

export function Analytics({ siteId }: { siteId: string }) {
  useEffect(() => {
    // A click inside a tracked form is not the form being used; its submit is (Beta3-D10).
    const onClick = (event: MouseEvent) => {
      // `auxclick` also fires for the right button, which only opens a menu.
      if (event.type === "auxclick" && event.button !== 1) return;
      const element = trackedAncestor(event.target);
      if (element?.tagName !== "FORM") report(element);
    };
    // One submit is one event: a tracked button has already been counted by its click.
    const onSubmit = (event: SubmitEvent) => {
      if (event.submitter?.hasAttribute("data-track")) return;
      report(trackedAncestor(event.target));
    };

    // The capture phase, so a component that stops propagation cannot hide a click.
    document.addEventListener("click", onClick, true);
    document.addEventListener("auxclick", onClick, true);
    document.addEventListener("submit", onSubmit, true);
    return () => {
      document.removeEventListener("click", onClick, true);
      document.removeEventListener("auxclick", onClick, true);
      document.removeEventListener("submit", onSubmit, true);
    };
  }, []);

  return <Script {...scriptProps(siteId)} strategy="afterInteractive" />;
}
