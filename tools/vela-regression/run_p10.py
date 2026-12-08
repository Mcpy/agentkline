#!/usr/bin/env python3
"""p10 交互页驱动器（0.7.4 起固化）：按 __P10_PHASE 协议代劳真实鼠标动作。

用法：先起 http.server 8799（cd tools/vela-regression），再
    .venv/bin/python tools/vela-regression/run_p10.py
协议：页面把 __P10_PHASE 置为 hover/unhover/click/gear/shot 之一并等待；
驱动器完成对应动作后把 __P10_PHASE 置 null，页面继续。
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runner import _launch, BASE, EV  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402


def drive():
    with sync_playwright() as p:
        br = _launch(p)
        pg = br.new_page(viewport={"width": 1600, "height": 1000})
        logs = []
        pg.on("console", lambda m: logs.append(f"[{m.type}] {m.text}"))
        pg.on("pageerror", lambda e: logs.append(f"[pageerror] {e}"))
        pg.goto(BASE + "p10.html", wait_until="load")

        def clear_phase():
            pg.evaluate("window.__P10_PHASE=null")

        def wait_phase(timeout_ms=30000):
            pg.wait_for_function("window.__P10_PHASE!==null", timeout=timeout_ms)
            return pg.evaluate("window.__P10_PHASE")

        acted = []
        for _ in range(12):
            if pg.evaluate("window.__P10 && window.__P10.done"):
                break
            try:
                phase = wait_phase()
            except Exception:
                break
            acted.append(phase)
            if phase == "hover":
                # 0.10 起 flyout 由点组箭头展开：先试点组按钮，再试点箭头
                opened = False
                for sel in [".vela-dtb-cell .vela-dtb-more", ".vela-dtb-cell button"]:
                    els = pg.query_selector_all(sel)
                    for el in els[:3]:
                        try:
                            el.click()
                            pg.wait_for_timeout(300)
                            if pg.query_selector(".vela-dtb-flyout"):
                                opened = True
                                break
                        except Exception:
                            continue
                    if opened:
                        break
                print("flyout opened:", opened)
            elif phase == "unhover":
                pg.mouse.move(1200, 900)
                pg.wait_for_timeout(200)
                pg.mouse.click(1200, 900)
            elif phase == "click":
                pg.mouse.click(600, 420)
                pg.wait_for_timeout(350)
                pg.mouse.click(950, 300)
                pg.wait_for_timeout(350)
            elif phase == "gear":
                bar = pg.query_selector(".vela-dpop")
                clicked = False
                if bar:
                    for b in bar.query_selector_all("button"):
                        lab = " ".join(filter(None, [b.get_attribute("data-tip"), b.get_attribute("aria-label"), b.get_attribute("title")]))
                        if any(k in lab.lower() for k in ("setting", "gear", "设置")):
                            b.click()
                            clicked = True
                            break
                    if not clicked:
                        bs = bar.query_selector_all("button.vela-dpop-btn")
                        if len(bs) >= 2:
                            bs[-2].click()  # 末位是删除，齿轮在删除前一位
                            clicked = True
                print("gear clicked:", clicked)
            elif phase == "shot":
                pg.screenshot(path=os.path.join(EV, "p10_settings.png"))
            clear_phase()
            pg.wait_for_timeout(250)

        pg.wait_for_function("window.__P10 && window.__P10.done", timeout=30000)
        result = pg.evaluate("window.__P10.result")
        pg.screenshot(path=os.path.join(EV, "p10.png"))
        br.close()
    with open(os.path.join(EV, "p10.log"), "w") as f:
        f.write("\n".join(logs))
    with open(os.path.join(EV, "p10.result.json"), "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("phases driven:", acted)
    print("assertions:", json.dumps(result.get("assertions"), ensure_ascii=False))
    print("RESULT:", "PASS" if result.get("pass") else "PARTIAL/FAIL")
    if result.get("error"):
        print("ERROR:", result["error"])
    return 0 if result.get("pass") else 1


if __name__ == "__main__":
    sys.exit(drive())
