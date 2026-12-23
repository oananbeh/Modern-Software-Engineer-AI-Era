"""Six automated WCAG 2.2 checks on the rendered, signed-in dashboard.

A1 1.1.1  image without a text alternative
A2 3.3.2  form field without a programmatic label (a placeholder is not a label)
A3 4.1.2  button or link without an accessible name
A4 1.4.3  text contrast below 4.5:1 (3:1 for large text)
A5 2.1.1  React click handler on an element the keyboard cannot reach
A6 2.5.8  control smaller than 24 by 24 CSS pixels
Usage: python3 a11y_check.py [replacement.tsx ...]   (each replaces the file of that name)
"""
import sys
from pathlib import Path

import harness

CHECKS = r"""
() => {
  const out = [];
  const say = (id, el, msg) => out.push(`${id} <${el.tagName.toLowerCase()}> ${msg}`);
  const text = (el) => (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim();
  const named = (el) => text(el) || el.getAttribute("aria-label") || el.getAttribute("title")
    || (el.getAttribute("aria-labelledby") && document.getElementById(el.getAttribute("aria-labelledby")));
  for (const img of document.querySelectorAll("img, svg[role=img]"))
    if (!img.getAttribute("alt") && !img.getAttribute("aria-label")) say("A1 1.1.1", img, "no text alternative");
  for (const f of document.querySelectorAll("input, select, textarea")) {
    const labelled = f.closest("label") || (f.id && document.querySelector(`label[for="${f.id}"]`))
      || f.getAttribute("aria-label") || f.getAttribute("aria-labelledby");
    if (!labelled) say("A2 3.3.2", f, `no label (placeholder "${f.placeholder}")`);
  }
  for (const b of document.querySelectorAll("button, a[href], [role=button]"))
    if (!/[A-Za-z0-9]/.test(named(b) || "")) say("A3 4.1.2", b, `no accessible name (shows "${text(b)}")`);
  const rgb = (s) => (s.match(/[\d.]+/g) || []).map(Number);
  const lum = ([r, g, b]) => { const c = [r, g, b].map((v) => { v /= 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
  const bg = (el) => { for (; el; el = el.parentElement) { const c = rgb(getComputedStyle(el).backgroundColor);
    if (c.length === 3 || c[3] > 0) return c.slice(0, 3); } return [255, 255, 255]; };
  const hex = (c) => "#" + c.map((v) => v.toString(16).padStart(2, "0")).join("");
  for (const el of document.querySelectorAll("body *")) {
    if (![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const s = getComputedStyle(el), fg = rgb(s.color).slice(0, 3), b = bg(el);
    const [hi, lo] = [lum(fg), lum(b)].sort((x, y) => y - x), ratio = (hi + 0.05) / (lo + 0.05);
    const px = parseFloat(s.fontSize), large = px >= 24 || (px >= 18.66 && +s.fontWeight >= 700);
    if (ratio < (large ? 3 : 4.5))
      say("A4 1.4.3", el, `${ratio.toFixed(2)}:1 ${hex(fg)} on ${hex(b)} "${text(el).slice(0, 24).trim()}"`);
  }
  const interactive = "a[href], button, input, select, textarea, summary, [tabindex]";
  for (const el of document.querySelectorAll("body *")) {
    const key = Object.keys(el).find((k) => k.startsWith("__reactProps"));
    if (key && el[key].onClick && !el.matches(interactive))
      say("A5 2.1.1", el, `click handler, not focusable "${text(el).slice(0, 24).trim()}"`);
  }
  for (const el of document.querySelectorAll("button, input, select, a[href]")) {
    const r = el.getBoundingClientRect();
    if (r.width < 24 || r.height < 24) say("A6 2.5.8", el, `${Math.round(r.width)}x${Math.round(r.height)} px`);
  }
  return out;
}
"""


def check(dist: Path) -> list[str]:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p, harness.running(dist) as (base, _):
        b = harness.browser(p)
        page = b.new_page(viewport={"width": 1280, "height": 900})
        harness.sign_in(page, base)
        page.get_by_text("MUG-01").first.wait_for()
        found = page.evaluate(CHECKS)
        b.close()
    return found


if __name__ == "__main__":
    swaps = {Path(a).name if not Path(a).name.endswith("Panel.tsx") else f"panels/{Path(a).name}": Path(a)
             for a in sys.argv[1:]}
    found = check(harness.variant(swaps))
    groups: dict[str, list[str]] = {}
    for f in found:                       # group findings that differ only in the quoted text
        i = f.rfind(' "') if f.endswith('"') else len(f)
        groups.setdefault(f[:i], []).append(f[i + 2:-1])
    for key, quotes in groups.items():
        more = f"  (x{len(quotes)})" if len(quotes) > 1 else ""
        print(f'{key} "{quotes[0][:22]}"{more}' if quotes[0] else key + more)
    print(f"a11y_check: {len(found)} findings" if found else "a11y_check: no findings")
    sys.exit(1 if found else 0)
