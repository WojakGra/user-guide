// Draws a frame and a step number over an element, for a screenshot of a guide step.
// Evaluate this file's text in the page, again after every page load. A <script> tag would
// be blocked by a strict CSP.
//   userGuideMark("button[type=submit]", 2)   frame with the number 2 (selector or element)
//   userGuideMark(element)                    frame without a number, e.g. around a result
//   userGuideMark.clear()                     removes every mark
// Returns the frame's rectangle in page coordinates.
(() => {
  const CLASS = "user-guide-mark";
  const COLOR = "#d6006c";
  const PAD = 4; // gap between the element and the frame
  const BADGE = 24;

  function mark(target, number) {
    const el = typeof target === "string" ? document.querySelector(target) : target;
    if (!el) throw new Error(`userGuideMark: nothing matches ${target}`);
    // Scroll only as far as needed, so the marks already drawn for this picture stay in view.
    // The margin leaves room for the frame and the number. instant: with smooth scrolling
    // the rectangle below would be measured mid-scroll.
    const margin = el.style.scrollMargin;
    el.style.scrollMargin = `${BADGE}px`;
    el.scrollIntoView({ block: "nearest", inline: "nearest", behavior: "instant" });
    el.style.scrollMargin = margin;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) throw new Error(`userGuideMark: ${target} is not visible`);

    const rect = {
      x: Math.round(r.left + window.scrollX - PAD),
      y: Math.round(r.top + window.scrollY - PAD),
      width: Math.round(r.width + 2 * PAD),
      height: Math.round(r.height + 2 * PAD),
    };
    const frame = document.createElement("div");
    frame.className = CLASS;
    // the white ring keeps the frame visible on a background of its own colour
    frame.style.cssText =
      `position:absolute;z-index:2147483647;pointer-events:none;box-sizing:border-box;margin:0;` +
      `left:${rect.x}px;top:${rect.y}px;width:${rect.width}px;height:${rect.height}px;` +
      `border:3px solid ${COLOR};border-radius:6px;box-shadow:0 0 0 2px #fff;background:none;`;

    if (number !== undefined && number !== null) {
      const badge = document.createElement("div");
      // Centred on the frame's top-right corner: a field's label sits above its left end,
      // and the top-left corner would cover it. At the page's edge, where the number would
      // be cut off, on the opposite corner instead.
      const pageWidth = document.documentElement.scrollWidth;
      const right = rect.x + rect.width + BADGE / 2 <= pageWidth;
      const dx = right ? rect.width - BADGE / 2 : -BADGE / 2;
      const dy = rect.y >= BADGE / 2 ? -BADGE / 2 : rect.height - BADGE / 2;
      badge.style.cssText =
        `position:absolute;left:${dx - 3}px;top:${dy - 3}px;box-sizing:border-box;` +
        `min-width:${BADGE}px;height:${BADGE}px;padding:0 6px;border-radius:${BADGE / 2}px;` +
        `background:${COLOR};color:#fff;box-shadow:0 0 0 2px #fff;text-align:center;` +
        `font:700 14px/${BADGE}px system-ui,sans-serif;`;
      badge.textContent = String(number);
      frame.appendChild(badge);
    }
    // on <html>, not <body>: a positioned body would shift an absolutely placed frame
    document.documentElement.appendChild(frame);
    return rect;
  }

  mark.clear = () => document.querySelectorAll(`.${CLASS}`).forEach((n) => n.remove());
  window.userGuideMark = mark;
})();
