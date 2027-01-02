#!/usr/bin/env python3
"""Universal smali/XML patcher for MIUISystemUIPlugin (Android 15/16/17).

Supports 3 independent, idempotent mod handlers:
  1. patch_slider_percent  - Control Center slider % + Volume Panel column %
  2. patch_liquid_glass    - Control Center Liquid Glass rim/blend + rounded slider dimens
  3. patch_media_blur      - Blurred GPU album art + expanded Media Player UI upgrades
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Callable


_DEX_MARKER = ".hyperur_plugin_dex"

_SLIDER_DIMENS_UPDATES: dict[str, dict[str, str]] = {
    "values/dimens.xml": {
        "brightness_panel_slider_clip_radius_large": "18.0dp",
        "brightness_panel_slider_clip_radius_small": "16.0dp",
        "toggle_slider_clip_round_corner_radius": "18.0dp",
    },
    "values-sw340dp/dimens.xml": {
        "toggle_slider_clip_round_corner_radius": "18.0dp",
    },
    "values-sw304dp/dimens.xml": {
        "toggle_slider_clip_round_corner_radius": "14.0dp",
    },
}


# ---------------------------------------------------------------------------
# Generic smali & DEX helpers
# ---------------------------------------------------------------------------

def _iter_dex_dirs(apk_src_dir: Path) -> list[Path]:
    smali_root = apk_src_dir / "smali"
    if not smali_root.is_dir():
        return []
    dirs: list[tuple[int, Path]] = []
    for child in smali_root.iterdir():
        if not child.is_dir():
            continue
        if child.name == "classes":
            dirs.append((1, child))
        else:
            m = re.fullmatch(r"classes(\d+)", child.name)
            if m:
                dirs.append((int(m.group(1)), child))
    dirs.sort(key=lambda item: item[0])
    return [d for _, d in dirs]


def _find_smali(apk_src_dir: Path, rel_path: str) -> Path | None:
    rel = Path(rel_path)
    for dex_dir in _iter_dex_dirs(apk_src_dir):
        candidate = dex_dir / rel
        if candidate.is_file():
            return candidate
    return None


def _get_or_create_extension_dex(apk_src_dir: Path) -> Path:
    dex_dirs = _iter_dex_dirs(apk_src_dir)
    for d in dex_dirs:
        if (d / _DEX_MARKER).exists():
            return d
    max_num = 1
    for d in dex_dirs:
        if d.name == "classes":
            max_num = max(max_num, 1)
        else:
            m = re.fullmatch(r"classes(\d+)", d.name)
            if m:
                max_num = max(max_num, int(m.group(1)))
    ext_dex = apk_src_dir / "smali" / f"classes{max_num + 1}"
    ext_dex.mkdir(parents=True, exist_ok=True)
    (ext_dex / _DEX_MARKER).write_text("hyperur\n", encoding="utf-8")
    return ext_dex


def _stage_helper_smalis(
    apk_src_dir: Path,
    payload_dir: Path,
    rel_paths: list[str],
) -> list[str]:
    smali_payload_root = payload_dir / "smali"
    staged: list[str] = []
    ext_dex: Path | None = None
    for rel_str in rel_paths:
        src = smali_payload_root / Path(rel_str)
        if not src.is_file():
            raise FileNotFoundError(f"Missing helper smali payload: {src}")
        existing = _find_smali(apk_src_dir, rel_str)
        if existing is not None:
            dst = existing
        else:
            if ext_dex is None:
                ext_dex = _get_or_create_extension_dex(apk_src_dir)
            dst = ext_dex / Path(rel_str)
            dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        staged.append(dst.relative_to(apk_src_dir / "smali").as_posix())
    return staged


def _read_super_class(smali_text: str) -> str:
    m = re.search(r"^\.super\s+(L[^;\s]+;)", smali_text, re.M)
    if not m:
        raise RuntimeError("Could not determine .super class in smali file")
    return m.group(1)


def _patch_method(
    text: str,
    header_regex: str,
    transform: Callable[[str], tuple[str, str]],
) -> tuple[str, str]:
    """Find first method matching header_regex and transform its full block.

    Returns (new_text, status) where status in {"applied", "already", "missing", "unmatched"}.
    """
    pattern = re.compile(
        r"(\.method[^\n]*" + header_regex + r"[^\n]*\n.*?\.end method)",
        re.S,
    )
    m = pattern.search(text)
    if not m:
        return text, "missing"
    block = m.group(1)
    new_block, status = transform(block)
    if status == "applied" and new_block != block:
        return text[: m.start(1)] + new_block + text[m.end(1) :], "applied"
    return text, status


def _bump_locals(block: str, delta: int) -> tuple[str, int]:
    """Increase `.locals N` by delta and return (updated_block, old_N)."""
    m = re.search(r"^(\s*\.locals\s+)(\d+)", block, re.M)
    if not m:
        raise RuntimeError("Missing .locals directive in method block")
    old_n = int(m.group(2))
    new_n = old_n + delta
    updated = block[: m.start(2)] + str(new_n) + block[m.end(2) :]
    return updated, old_n


def _ensure_min_locals(block: str, minimum: int) -> str:
    m = re.search(r"^(\s*\.locals\s+)(\d+)", block, re.M)
    if not m:
        return block
    old_n = int(m.group(2))
    if old_n >= minimum:
        return block
    return block[: m.start(2)] + str(minimum) + block[m.end(2) :]


def _insert_after_locals(block: str, snippet: str) -> str:
    m = re.search(r"^(\s*\.locals\s+\d+\s*\n)", block, re.M)
    if not m:
        raise RuntimeError("Missing .locals directive in method block")
    return block[: m.end(1)] + "\n" + snippet + "\n" + block[m.end(1) :]


def _insert_before_last_return_void(block: str, snippet: str) -> str | None:
    matches = list(re.finditer(r"^\s*return-void\b", block, re.M))
    if not matches:
        return None
    last = matches[-1]
    return block[: last.start()] + snippet + "\n\n" + block[last.start() :]


def _hook_default_blend_tokens(block: str) -> tuple[str, str]:
    marker = "LiquidGlassHelper;->getDefaultBlendToken"
    if marker in block:
        return block, "already"
    pat = re.compile(
        r"(invoke-virtual \{[^}]+\}, Lmiui/systemui/util/MiuiColorBlendToken;->"
        r"getCC_TILE_DEFAULT_BLEND_COLORS\(\)Lmiuix/theme/token/ColorBlendToken;"
        r"\s+move-result-object (?P<tok>[vp]\d+))"
    )
    if not pat.search(block):
        return block, "unmatched"

    def _repl(m: re.Match[str]) -> str:
        tok = m.group("tok")
        return (
            m.group(1)
            + "\n\n"
            + f"    invoke-static {{p0, {tok}}}, "
            + "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
            + "getDefaultBlendTokenForTarget(Ljava/lang/Object;Lmiuix/theme/token/ColorBlendToken;)"
            + "Lmiuix/theme/token/ColorBlendToken;\n\n"
            + f"    move-result-object {tok}"
        )

    return pat.sub(_repl, block), "applied"


def _record(summary: dict, status: str, label: str) -> None:
    if status == "applied":
        summary["applied"] += 1
        summary["details"].append(f"[OK] {label}")
    elif status == "already":
        summary["already"] += 1
        summary["details"].append(f"[ALREADY] {label}")
    else:
        summary["skipped"] += 1
        summary["details"].append(f"[SKIP] {label} ({status})")


def _save_if_changed(path: Path, original: str, updated: str) -> None:
    if updated != original:
        path.write_text(updated, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# 1. Slider & Volume Column Percentage
# ---------------------------------------------------------------------------

def patch_slider_percent(apk_src_dir: Path, payload_dir: Path) -> dict:
    summary = {"applied": 0, "already": 0, "skipped": 0, "details": []}

    # --- A. System Volume Panel column percentage (A15/A16/A17) ---
    vol_frame = _find_smali(
        apk_src_dir, "com/android/systemui/miui/volume/widget/VolumeBlurFrameLayout.smali"
    )
    vol_prog = _find_smali(
        apk_src_dir, "com/android/systemui/miui/volume/MiuiVolumeSeekBarProgressView.smali"
    )

    if vol_frame is not None:
        _stage_helper_smalis(
            apk_src_dir,
            payload_dir,
            ["com/android/systemui/miui/volume/VolumeColumnPercentHelper.smali"],
        )
        orig = vol_frame.read_text(encoding="utf-8", errors="ignore")
        txt = orig
        if "VolumeColumnPercentHelper;->drawPercent" in txt:
            _record(summary, "already", "VolumeBlurFrameLayout.dispatchDraw")
        elif re.search(r"\.method[^\n]*\bdispatchDraw\(Landroid/graphics/Canvas;\)V", txt):
            def _tf_dd(block: str) -> tuple[str, str]:
                if "VolumeColumnPercentHelper;->drawPercent" in block:
                    return block, "already"
                snip = (
                    "    invoke-static {p0, p1}, "
                    "Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;->"
                    "drawPercent(Landroid/view/ViewGroup;Landroid/graphics/Canvas;)V"
                )
                res = _insert_before_last_return_void(block, snip)
                return (res, "applied") if res else (block, "unmatched")

            txt, st = _patch_method(txt, r"\bdispatchDraw\(Landroid/graphics/Canvas;\)V", _tf_dd)
            _record(summary, st, "VolumeBlurFrameLayout.dispatchDraw")
        else:
            super_cls = _read_super_class(txt)
            method_code = (
                "\n.method public dispatchDraw(Landroid/graphics/Canvas;)V\n"
                "    .locals 0\n\n"
                f"    invoke-super {{p0, p1}}, {super_cls}->dispatchDraw(Landroid/graphics/Canvas;)V\n\n"
                "    invoke-static {p0, p1}, "
                "Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;->"
                "drawPercent(Landroid/view/ViewGroup;Landroid/graphics/Canvas;)V\n\n"
                "    return-void\n"
                ".end method\n"
            )
            txt = txt.rstrip() + "\n" + method_code
            _record(summary, "applied", "VolumeBlurFrameLayout.dispatchDraw")
        _save_if_changed(vol_frame, orig, txt)
    else:
        _record(summary, "missing", "VolumeBlurFrameLayout.smali")

    if vol_prog is not None:
        orig = vol_prog.read_text(encoding="utf-8", errors="ignore")
        txt = orig

        def _tf_set_prog(block: str) -> tuple[str, str]:
            if "VolumeColumnPercentHelper;->invalidateFromProgressView" in block:
                return block, "already"
            pat = re.compile(
                r"(invoke-virtual \{p0, p1\}, "
                r"Lcom/android/systemui/miui/volume/MiuiVolumeSeekBarProgressView;->setRoundRect\(I\)V)"
            )
            if not pat.search(block):
                return block, "unmatched"
            new_b = pat.sub(
                r"\1\n\n    invoke-static {p0}, "
                r"Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;->"
                r"invalidateFromProgressView(Landroid/view/View;)V",
                block,
                count=1,
            )
            return new_b, "applied"

        txt, st = _patch_method(txt, r"\bsetProgress\(I\)V", _tf_set_prog)
        _record(summary, st, "MiuiVolumeSeekBarProgressView.setProgress")

        def _tf_upd_h(block: str) -> tuple[str, str]:
            if "VolumeColumnPercentHelper;->invalidateFromProgressView" in block:
                return block, "already"
            snip = (
                "    invoke-static {p0}, "
                "Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;->"
                "invalidateFromProgressView(Landroid/view/View;)V"
            )
            res = _insert_before_last_return_void(block, snip)
            return (res, "applied") if res else (block, "unmatched")

        txt, st = _patch_method(
            txt, r"\bupdateProgressHeight\((?:Landroid/widget/SeekBar;|I)\)V", _tf_upd_h
        )
        _record(summary, st, "MiuiVolumeSeekBarProgressView.updateProgressHeight")
        _save_if_changed(vol_prog, orig, txt)
    else:
        _record(summary, "missing", "MiuiVolumeSeekBarProgressView.smali")

    # --- B. Control Center ToggleSlider % (A16/A17) ---
    binding_cls = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/databinding/ToggleSliderItemViewBinding.smali"
    )
    slider_vh = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder.smali"
    )
    slider_cb = _find_smali(
        apk_src_dir,
        "miui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder$1$1.smali",
    )

    if binding_cls is None or slider_vh is None or slider_cb is None:
        _record(summary, "a15_or_unsupported", "ToggleSliderViewHolder slider_percent")
        return summary

    _stage_helper_smalis(
        apk_src_dir,
        payload_dir,
        ["miui/systemui/controlcenter/panel/main/recyclerview/SliderPercentHelper.smali"],
    )

    orig_vh = slider_vh.read_text(encoding="utf-8", errors="ignore")
    txt_vh = orig_vh

    # <init>
    def _tf_init(block: str) -> tuple[str, str]:
        if "SliderPercentHelper;->updateFromHolder" in block:
            return block, "already"
        snip = (
            "    invoke-static {p0}, "
            "Lmiui/systemui/controlcenter/panel/main/recyclerview/SliderPercentHelper;->"
            "updateFromHolder(Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;)V"
        )
        res = _insert_before_last_return_void(block, snip)
        return (res, "applied") if res else (block, "unmatched")

    txt_vh, st = _patch_method(txt_vh, r"\bconstructor <init>\(", _tf_init)
    _record(summary, st, "ToggleSliderViewHolder.<init>")

    # onConfigurationChanged(I)V - save p0 in fresh local because A17 clobbers p0 with itemView
    def _tf_cfg(block: str) -> tuple[str, str]:
        if "SliderPercentHelper;->updateFromHolder" in block:
            return block, "already"
        b, old_n = _bump_locals(block, 1)
        if old_n >= 16:
            return block, "locals_overflow"
        b = _insert_after_locals(b, f"    move-object v{old_n}, p0")
        snip = (
            f"    invoke-static {{v{old_n}}}, "
            "Lmiui/systemui/controlcenter/panel/main/recyclerview/SliderPercentHelper;->"
            "updateFromHolder(Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;)V"
        )
        res = _insert_before_last_return_void(b, snip)
        return (res, "applied") if res else (block, "unmatched")

    txt_vh, st = _patch_method(txt_vh, r"\bonConfigurationChanged\(I\)V", _tf_cfg)
    _record(summary, st, "ToggleSliderViewHolder.onConfigurationChanged")

    # setTopTextVisible(ZLjava/lang/String;)V - save p0 and p2 because A17 clobbers both
    def _tf_top_text(block: str) -> tuple[str, str]:
        if "SliderPercentHelper;->onSetTopTextVisible" in block:
            return block, "already"
        b, old_n = _bump_locals(block, 2)
        if old_n + 1 >= 16:
            return block, "locals_overflow"
        v_self = f"v{old_n}"
        v_str = f"v{old_n + 1}"
        b = _insert_after_locals(b, f"    move-object {v_self}, p0\n\n    move-object {v_str}, p2")
        snip = (
            f"    invoke-static {{{v_self}, p1, {v_str}}}, "
            "Lmiui/systemui/controlcenter/panel/main/recyclerview/SliderPercentHelper;->"
            "onSetTopTextVisible(Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;"
            "ZLjava/lang/String;)V"
        )
        res = _insert_before_last_return_void(b, snip)
        return (res, "applied") if res else (block, "unmatched")

    txt_vh, st = _patch_method(txt_vh, r"\bsetTopTextVisible\(ZLjava/lang/String;\)V", _tf_top_text)
    _record(summary, st, "ToggleSliderViewHolder.setTopTextVisible")
    _save_if_changed(slider_vh, orig_vh, txt_vh)

    # ToggleSliderViewHolder$1$1.onProgressChanged(II)V
    orig_cb = slider_cb.read_text(encoding="utf-8", errors="ignore")
    txt_cb = orig_cb

    def _tf_prog_cb(block: str) -> tuple[str, str]:
        if "SliderPercentHelper;->onProgressChanged" in block:
            return block, "already"
        b, old_n = _bump_locals(block, 1)
        v_holder = f"v{old_n}"
        pat = re.compile(
            r"(iget-object (?P<reg>[vp]\d+), [vp]\d+, "
            r"Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder\$1\$1;->"
            r"this\$0:Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;)"
        )
        m = pat.search(b)
        if not m:
            return block, "unmatched"
        reg = m.group("reg")
        b = b[: m.end(1)] + f"\n\n    move-object {v_holder}, {reg}" + b[m.end(1) :]
        snip = (
            f"    invoke-static {{{v_holder}, p1, p2}}, "
            "Lmiui/systemui/controlcenter/panel/main/recyclerview/SliderPercentHelper;->"
            "onProgressChanged(Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;II)V"
        )
        res = _insert_before_last_return_void(b, snip)
        return (res, "applied") if res else (block, "unmatched")

    txt_cb, st = _patch_method(txt_cb, r"\bonProgressChanged\(II\)V", _tf_prog_cb)
    _record(summary, st, "ToggleSliderViewHolder$1$1.onProgressChanged")
    _save_if_changed(slider_cb, orig_cb, txt_cb)

    return summary


# ---------------------------------------------------------------------------
# 2. Control Center Liquid Glass + Rounded Sliders
# ---------------------------------------------------------------------------

def _patch_slider_dimens(apk_src_dir: Path, summary: dict) -> None:
    res_root = apk_src_dir / "resources" / "package_1" / "res"
    if not res_root.is_dir():
        _record(summary, "missing", "resources/package_1/res")
        return
    for rel_xml, updates in _SLIDER_DIMENS_UPDATES.items():
        xml_path = res_root / Path(rel_xml)
        if not xml_path.is_file():
            _record(summary, "missing", rel_xml)
            continue
        orig = xml_path.read_text(encoding="utf-8", errors="ignore")
        txt = orig
        changed = 0
        already = 0
        for dimen_name, target_val in updates.items():
            pat = re.compile(
                rf'(<dimen\s+name="{re.escape(dimen_name)}"[^>]*>)([^<]+)(</dimen>)'
            )
            m = pat.search(txt)
            if not m:
                continue
            if m.group(2).strip() == target_val:
                already += 1
            else:
                txt = txt[: m.start(2)] + target_val + txt[m.end(2) :]
                changed += 1
        if changed > 0:
            xml_path.write_text(txt, encoding="utf-8", newline="\n")
            _record(summary, "applied", f"{rel_xml} ({changed} dimens)")
        elif already > 0:
            _record(summary, "already", f"{rel_xml} ({already} dimens)")
        else:
            _record(summary, "unmatched", rel_xml)


def patch_liquid_glass(apk_src_dir: Path, payload_dir: Path) -> dict:
    summary = {"applied": 0, "already": 0, "skipped": 0, "details": []}

    # --- A. XML rounded slider dimens (A15/A16/A17) ---
    _patch_slider_dimens(apk_src_dir, summary)

    # --- B. Smali Liquid Glass rim & blend (A16/A17) ---
    color_blend = _find_smali(apk_src_dir, "miuix/theme/token/ColorBlendToken.smali")
    slider_binding = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/databinding/ToggleSliderItemViewBinding.smali"
    )
    if color_blend is None or slider_binding is None:
        _record(summary, "a15_or_unsupported", "LiquidGlassHelper smali hooks")
        return summary

    _stage_helper_smalis(
        apk_src_dir,
        payload_dir,
        [
            "miui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper.smali",
            "miui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable.smali",
        ],
    )

    # 1) MainPanelItemViewHolder.updateBlendBlur(Z?)V
    main_vh = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/panel/main/recyclerview/MainPanelItemViewHolder.smali"
    )
    if main_vh is not None:
        orig = main_vh.read_text(encoding="utf-8", errors="ignore")
        txt, st = _patch_method(orig, r"\bupdateBlendBlur\(Z?\)V", _hook_default_blend_tokens)
        _record(summary, st, "MainPanelItemViewHolder.updateBlendBlur")
        _save_if_changed(main_vh, orig, txt)

    # 2) ToggleSliderViewHolder (setOutlineRadius + updateBlendBlur)
    slider_vh = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder.smali"
    )
    if slider_vh is not None:
        orig = slider_vh.read_text(encoding="utf-8", errors="ignore")
        txt = orig

        def _tf_outline(block: str) -> tuple[str, str]:
            if "LiquidGlassHelper;->applySliderGlass" in block:
                return block, "already"
            pat = re.compile(
                r"(iput p1, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/"
                r"ToggleSliderViewHolder;->outlineRadius:F)"
            )
            if not pat.search(block):
                return block, "unmatched"
            new_b = pat.sub(
                r"\1\n\n    invoke-static {p0}, "
                r"Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                r"applySliderGlass(Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;)V",
                block,
                count=1,
            )
            return new_b, "applied"

        txt, st = _patch_method(txt, r"\bsetOutlineRadius\(F\)V", _tf_outline)
        _record(summary, st, "ToggleSliderViewHolder.setOutlineRadius")

        def _tf_slider_blur(block: str) -> tuple[str, str]:
            changed = False
            already = False
            if "LiquidGlassHelper;->applySliderGlass" in block:
                already = True
            else:
                block = _insert_after_locals(
                    block,
                    "    invoke-static {p0}, "
                    "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                    "applySliderGlass(Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;)V",
                )
                changed = True
            block2, tok_st = _hook_default_blend_tokens(block)
            if tok_st == "applied":
                block = block2
                changed = True
            elif tok_st == "already":
                already = True
            if changed:
                return block, "applied"
            return block, "already" if already else "unmatched"

        txt, st = _patch_method(txt, r"\bupdateBlendBlur\(Z?\)V", _tf_slider_blur)
        _record(summary, st, "ToggleSliderViewHolder.updateBlendBlur")
        _save_if_changed(slider_vh, orig, txt)

    # 3) DeviceCenterEntryViewHolder.updateBlendBlur(Z?)V
    dc_vh = _find_smali(
        apk_src_dir,
        "miui/systemui/controlcenter/panel/main/devicecenter/entry/DeviceCenterEntryViewHolder.smali",
    )
    if dc_vh is not None:
        orig = dc_vh.read_text(encoding="utf-8", errors="ignore")

        def _tf_dc(block: str) -> tuple[str, str]:
            changed = False
            already = False
            block2, tok_st = _hook_default_blend_tokens(block)
            if tok_st == "applied":
                block = block2
                changed = True
            elif tok_st == "already":
                already = True
            if "LiquidGlassHelper;->applyCardGlass" in block:
                already = True
            else:
                if "iget-object p0, p0, Landroidx/recyclerview/widget/RecyclerView$ViewHolder;->itemView:Landroid/view/View;" in block:
                    snip = (
                        "    invoke-static {p0}, "
                        "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                        "applyCardGlass(Landroid/view/View;)V"
                    )
                else:
                    block = _ensure_min_locals(block, 1)
                    snip = (
                        "    iget-object v0, p0, Landroidx/recyclerview/widget/RecyclerView$ViewHolder;->itemView:Landroid/view/View;\n\n"
                        "    invoke-static {v0}, "
                        "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                        "applyCardGlass(Landroid/view/View;)V"
                    )
                res = _insert_before_last_return_void(block, snip)
                if res:
                    block = res
                    changed = True
            if changed:
                return block, "applied"
            return block, "already" if already else "unmatched"

        txt, st = _patch_method(orig, r"\bupdateBlendBlur\(Z?\)V", _tf_dc)
        _record(summary, st, "DeviceCenterEntryViewHolder.updateBlendBlur")
        _save_if_changed(dc_vh, orig, txt)

    # 4) DeviceControlsEntryController$DeviceControlEntryViewHolder
    dctrl_vh = _find_smali(
        apk_src_dir,
        "miui/systemui/controlcenter/panel/main/devicecontrol/"
        "DeviceControlsEntryController$DeviceControlEntryViewHolder.smali",
    )
    if dctrl_vh is not None:
        orig = dctrl_vh.read_text(encoding="utf-8", errors="ignore")
        txt = orig

        def _tf_dctrl_init(block: str) -> tuple[str, str]:
            if "LiquidGlassHelper;->applyCardGlass" in block:
                return block, "already"
            pat = re.compile(
                r"(invoke-virtual \{(?P<v>[vp]\d+), p0\}, Landroid/view/View;->"
                r"setOnTouchListener\(Landroid/view/View\$OnTouchListener;\)V)"
            )
            m = pat.search(block)
            if not m:
                return block, "unmatched"
            v = m.group("v")
            new_b = (
                block[: m.end(1)]
                + f"\n\n    invoke-static {{{v}}}, "
                + "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                + "applyCardGlass(Landroid/view/View;)V"
                + block[m.end(1) :]
            )
            return new_b, "applied"

        txt, st = _patch_method(txt, r"\bconstructor <init>\(", _tf_dctrl_init)
        _record(summary, st, "DeviceControlEntryViewHolder.<init>")

        if re.search(r"\.method[^\n]*\bupdateBlendBlur\(Z?\)V", txt):
            def _tf_dctrl_blur(block: str) -> tuple[str, str]:
                if "LiquidGlassHelper;->applyCardGlass" in block:
                    return block, "already"
                block = _ensure_min_locals(block, 1)
                snip = (
                    "    iget-object v0, p0, Landroidx/recyclerview/widget/RecyclerView$ViewHolder;->itemView:Landroid/view/View;\n\n"
                    "    invoke-static {v0}, "
                    "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                    "applyCardGlass(Landroid/view/View;)V"
                )
                res = _insert_before_last_return_void(block, snip)
                return (res, "applied") if res else (block, "unmatched")

            txt, st = _patch_method(txt, r"\bupdateBlendBlur\(Z?\)V", _tf_dctrl_blur)
            _record(summary, st, "DeviceControlEntryViewHolder.updateBlendBlur")
        _save_if_changed(dctrl_vh, orig, txt)

    # 5) MediaPlayerController$MediaPlayerViewHolder.updateBlendBlur(Z?)V
    media_vh = _find_smali(
        apk_src_dir,
        "miui/systemui/controlcenter/panel/main/media/MediaPlayerController$MediaPlayerViewHolder.smali",
    )
    if media_vh is not None:
        orig = media_vh.read_text(encoding="utf-8", errors="ignore")

        def _tf_media_blur(block: str) -> tuple[str, str]:
            if "LiquidGlassHelper;->applyGlass" in block:
                return block, "already"
            block = _ensure_min_locals(block, 2)
            snip = (
                "    iget-object v0, p0, Landroidx/recyclerview/widget/RecyclerView$ViewHolder;->itemView:Landroid/view/View;\n\n"
                "    iget v1, p0, Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$MediaPlayerViewHolder;->_cornerRadius:F\n\n"
                "    invoke-static {v0, v1}, "
                "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                "applyGlass(Landroid/view/View;F)V"
            )
            res = _insert_before_last_return_void(block, snip)
            return (res, "applied") if res else (block, "unmatched")

        txt, st = _patch_method(orig, r"\bupdateBlendBlur\(Z?\)V", _tf_media_blur)
        _record(summary, st, "MediaPlayerViewHolder.updateBlendBlur")
        _save_if_changed(media_vh, orig, txt)

    # 6) QSCardItemView (updateBlurBlendBackground + setCornerRadius + updateBackground)
    qs_card = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/qs/tileview/QSCardItemView.smali"
    )
    if qs_card is not None:
        orig = qs_card.read_text(encoding="utf-8", errors="ignore")
        txt = orig

        def _tf_qscard_blend(block: str) -> tuple[str, str]:
            changed = False
            already = False
            if "LiquidGlassHelper;->applyGlass" in block:
                already = True
            else:
                pat = re.compile(
                    r"(invoke-virtual \{p0, [vp]\d+\}, Landroid/widget/LinearLayout;->"
                    r"setOutlineProvider\(Landroid/view/ViewOutlineProvider;\)V)"
                )
                m = pat.search(block)
                if m:
                    block, old_n = _bump_locals(block, 1)
                    if old_n < 16:
                        m = pat.search(block)
                        v_r = f"v{old_n}"
                        block = (
                            block[: m.end(1)]
                            + f"\n\n    iget {v_r}, p0, Lmiui/systemui/controlcenter/qs/tileview/QSCardItemView;->_cornerRadius:F\n\n"
                            + f"    invoke-static {{p0, {v_r}}}, "
                            + "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                            + "applyGlass(Landroid/view/View;F)V"
                            + block[m.end(1) :]
                        )
                        changed = True
            block2, tok_st = _hook_default_blend_tokens(block)
            if tok_st == "applied":
                block = block2
                changed = True
            elif tok_st == "already":
                already = True
            if changed:
                return block, "applied"
            return block, "already" if already else "unmatched"

        txt, st = _patch_method(txt, r"\bupdateBlurBlendBackground\(Z\)V", _tf_qscard_blend)
        _record(summary, st, "QSCardItemView.updateBlurBlendBackground")

        def _tf_qscard_rad(block: str) -> tuple[str, str]:
            if "LiquidGlassHelper;->applyGlass" in block:
                return block, "already"
            pat = re.compile(
                r"(iput p1, p0, Lmiui/systemui/controlcenter/qs/tileview/QSCardItemView;->_cornerRadius:F)"
            )
            if not pat.search(block):
                return block, "unmatched"
            new_b = pat.sub(
                r"\1\n\n    invoke-static {p0, p1}, "
                r"Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                r"applyGlass(Landroid/view/View;F)V",
                block,
                count=1,
            )
            return new_b, "applied"

        txt, st = _patch_method(txt, r"\bsetCornerRadius\(F\)V", _tf_qscard_rad)
        _record(summary, st, "QSCardItemView.setCornerRadius")

        def _tf_qscard_bg(block: str) -> tuple[str, str]:
            if "LiquidGlassHelper;->applyGlass" in block:
                return block, "already"
            block = _ensure_min_locals(block, 1)
            snip = (
                "    iget v0, p0, Lmiui/systemui/controlcenter/qs/tileview/QSCardItemView;->_cornerRadius:F\n\n"
                "    invoke-static {p0, v0}, "
                "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                "applyGlass(Landroid/view/View;F)V"
            )
            res = _insert_before_last_return_void(block, snip)
            return (res, "applied") if res else (block, "unmatched")

        txt, st = _patch_method(txt, r"\bupdateBackground\(ZZ?\)V", _tf_qscard_bg)
        _record(summary, st, "QSCardItemView.updateBackground")
        _save_if_changed(qs_card, orig, txt)

    # 7) QSTileItemIconView (applyTileBackgroundStyle/applyBlendColor + updateResources)
    qs_tile = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/qs/tileview/QSTileItemIconView.smali"
    )
    if qs_tile is not None:
        orig = qs_tile.read_text(encoding="utf-8", errors="ignore")
        txt = orig

        if re.search(r"\.method[^\n]*\bapplyTileBackgroundStyle\(FF\)V", txt):
            txt, st = _patch_method(txt, r"\bapplyTileBackgroundStyle\(FF\)V", _hook_default_blend_tokens)
            _record(summary, st, "QSTileItemIconView.applyTileBackgroundStyle")

        def _tf_tile_blend(block: str) -> tuple[str, str]:
            changed = False
            already = False
            block2, tok_st = _hook_default_blend_tokens(block)
            if tok_st == "applied":
                block = block2
                changed = True
            elif tok_st == "already":
                already = True
            if "LiquidGlassHelper;->applyGlass" in block:
                already = True
            else:
                block = _ensure_min_locals(block, 2)
                snip = (
                    "    iget-object v0, p0, Lmiui/systemui/controlcenter/qs/tileview/QSTileItemIconView;->icon:Lmiui/systemui/widget/ImageView;\n\n"
                    "    invoke-virtual {p0}, Lmiui/systemui/controlcenter/qs/tileview/QSTileItemIconView;->getCornerRadius()F\n\n"
                    "    move-result v1\n\n"
                    "    invoke-static {v0, v1}, "
                    "Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                    "applyGlass(Landroid/view/View;F)V"
                )
                block = _insert_after_locals(block, snip)
                changed = True
            if changed:
                return block, "applied"
            return block, "already" if already else "unmatched"

        txt, st = _patch_method(
            txt, r"\bapplyBlendColor\(Lcom/android/systemui/plugins/qs/QSTile\$State;Z\)V", _tf_tile_blend
        )
        _record(summary, st, "QSTileItemIconView.applyBlendColor")

        def _tf_tile_res(block: str) -> tuple[str, str]:
            if "LiquidGlassHelper;->applyGlass" in block:
                return block, "already"
            pat = re.compile(
                r"(invoke-direct \{p0\}, Lmiui/systemui/controlcenter/qs/tileview/"
                r"QSTileItemIconView;->updateColor\(\)V)"
            )
            if not pat.search(block):
                return block, "unmatched"
            block = _ensure_min_locals(block, 2)
            new_b = pat.sub(
                r"\1\n\n"
                r"    iget-object v0, p0, Lmiui/systemui/controlcenter/qs/tileview/QSTileItemIconView;->icon:Lmiui/systemui/widget/ImageView;\n\n"
                r"    invoke-virtual {p0}, Lmiui/systemui/controlcenter/qs/tileview/QSTileItemIconView;->getCornerRadius()F\n\n"
                r"    move-result v1\n\n"
                r"    invoke-static {v0, v1}, "
                r"Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->"
                r"applyGlass(Landroid/view/View;F)V",
                block,
                count=1,
            )
            return new_b, "applied"

        txt, st = _patch_method(txt, r"\bupdateResources\(\)V", _tf_tile_res)
        _record(summary, st, "QSTileItemIconView.updateResources")
        _save_if_changed(qs_tile, orig, txt)

    return summary


# ---------------------------------------------------------------------------
# 3. Media Player Blurred Album Art + Expanded Detail UI Upgrades
# ---------------------------------------------------------------------------

def patch_media_blur(apk_src_dir: Path, payload_dir: Path) -> dict:
    summary = {"applied": 0, "already": 0, "skipped": 0, "details": []}

    color_blend = _find_smali(apk_src_dir, "miuix/theme/token/ColorBlendToken.smali")
    panel_ctrl = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/panel/secondary/media/MediaPanelController.smali"
    )
    if color_blend is None or panel_ctrl is None:
        _record(summary, "a15_or_unsupported", "MediaArtBlurHelper & MediaDetailUiHelper")
        return summary

    # MediaArtBlurHelper & MediaDetailUiHelper invoke LiquidGlassHelper.isEnabled/applyGlass,
    # so stage LiquidGlassHelper + LiquidGlassRimDrawable as dependencies too.
    _stage_helper_smalis(
        apk_src_dir,
        payload_dir,
        [
            "miui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper.smali",
            "miui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable.smali",
            "miui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper.smali",
            "miui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper$RoundedOutline.smali",
            "miui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper.smali",
        ],
    )

    # 1) MediaPlayerController$MediaPlayerViewHolder
    media_vh = _find_smali(
        apk_src_dir,
        "miui/systemui/controlcenter/panel/main/media/MediaPlayerController$MediaPlayerViewHolder.smali",
    )
    if media_vh is not None:
        orig = media_vh.read_text(encoding="utf-8", errors="ignore")
        txt = orig

        def _tf_set_cover(block: str) -> tuple[str, str]:
            if "MediaArtBlurHelper;->updateArtwork" in block:
                return block, "already"
            block = _ensure_min_locals(block, 1)
            snip = (
                "    iget-object v0, p0, Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$MediaPlayerViewHolder;->binding:"
                "Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerController$GenericMediaPlayerBinding;\n\n"
                "    invoke-virtual {v0}, Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$GenericMediaPlayerBinding;->getRoot()"
                "Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerPanel;\n\n"
                "    move-result-object v0\n\n"
                "    invoke-static {v0, p1}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
                "updateArtwork(Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerPanel;"
                "Landroid/graphics/Bitmap;)V"
            )
            res = _insert_before_last_return_void(block, snip)
            return (res, "applied") if res else (block, "unmatched")

        txt, st = _patch_method(txt, r"\bsetCover\(Landroid/graphics/Bitmap;Z\)V", _tf_set_cover)
        _record(summary, st, "MediaPlayerViewHolder.setCover")

        def _tf_corner(block: str) -> tuple[str, str]:
            if "MediaArtBlurHelper;->updateCornerRadius" in block:
                return block, "already"
            pat = re.compile(
                r"(iput p1, p0, Lmiui/systemui/controlcenter/panel/main/media/"
                r"MediaPlayerController\$MediaPlayerViewHolder;->_cornerRadius:F)"
            )
            if not pat.search(block):
                return block, "unmatched"
            block = _ensure_min_locals(block, 1)
            new_b = pat.sub(
                r"\1\n\n"
                r"    iget-object v0, p0, Lmiui/systemui/controlcenter/panel/main/media/"
                r"MediaPlayerController$MediaPlayerViewHolder;->binding:"
                r"Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerController$GenericMediaPlayerBinding;\n\n"
                r"    invoke-virtual {v0}, Lmiui/systemui/controlcenter/panel/main/media/"
                r"MediaPlayerController$GenericMediaPlayerBinding;->getRoot()"
                r"Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerPanel;\n\n"
                r"    move-result-object v0\n\n"
                r"    invoke-static {v0, p1}, "
                r"Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
                r"updateCornerRadius(Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerPanel;F)V",
                block,
                count=1,
            )
            return new_b, "applied"

        txt, st = _patch_method(txt, r"\bsetCornerRadius\(F\)V", _tf_corner)
        _record(summary, st, "MediaPlayerViewHolder.setCornerRadius")

        def _tf_meta_clear(block: str) -> tuple[str, str]:
            if "MediaArtBlurHelper;->clearArtwork" in block:
                return block, "already"
            pat = re.compile(
                r"(invoke-direct \{p0, [vp]\d+\}, Lmiui/systemui/controlcenter/panel/main/media/"
                r"MediaPlayerController\$MediaPlayerViewHolder;->setPreNextBlur\(Z\)V)"
            )
            matches = list(pat.finditer(block))
            if not matches:
                return block, "unmatched"
            last = matches[-1]
            snip = (
                "\n\n    iget-object p1, p0, Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$MediaPlayerViewHolder;->binding:"
                "Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerController$GenericMediaPlayerBinding;\n\n"
                "    invoke-virtual {p1}, Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$GenericMediaPlayerBinding;->getRoot()"
                "Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerPanel;\n\n"
                "    move-result-object p1\n\n"
                "    invoke-static {p1}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
                "clearArtwork(Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerPanel;)V"
            )
            return block[: last.end(1)] + snip + block[last.end(1) :], "applied"

        txt, st = _patch_method(
            txt,
            r"\bupdateMetaData\(Lmiui/systemui/controlcenter/media/MediaPlayerMetaData;\)V",
            _tf_meta_clear,
        )
        _record(summary, st, "MediaPlayerViewHolder.updateMetaData")
        _save_if_changed(media_vh, orig, txt)

    # 2) MediaPlayerController$MediaPlayerViewHolder$updateMetaData$1$1.invokeSuspend
    meta_coro = _find_smali(
        apk_src_dir,
        "miui/systemui/controlcenter/panel/main/media/"
        "MediaPlayerController$MediaPlayerViewHolder$updateMetaData$1$1.smali",
    )
    if meta_coro is not None:
        orig = meta_coro.read_text(encoding="utf-8", errors="ignore")

        def _tf_coro(block: str) -> tuple[str, str]:
            if "MediaArtBlurHelper;->updateArtwork" in block:
                return block, "already"
            pat = re.compile(
                r"(invoke-static \{(?P<holder>[vp]\d+), (?P<zero>[vp]\d+)\}, "
                r"Lmiui/systemui/controlcenter/panel/main/media/"
                r"MediaPlayerController\$MediaPlayerViewHolder;->access\$setHasCover\$p\("
                r"Lmiui/systemui/controlcenter/panel/main/media/"
                r"MediaPlayerController\$MediaPlayerViewHolder;Z\)V)"
            )
            m = pat.search(block)
            if not m:
                return block, "unmatched"
            holder = m.group("holder")
            zero = m.group("zero")
            tmp = "p1" if holder != "p1" and zero != "p1" else "v1"
            if tmp == holder or tmp == zero:
                block, old_n = _bump_locals(block, 1)
                m = pat.search(block)
                tmp = f"v{old_n}"
            snip = (
                f"\n\n    invoke-static {{{holder}}}, "
                "Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$MediaPlayerViewHolder;->access$getBinding$p("
                "Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$MediaPlayerViewHolder;)"
                "Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$GenericMediaPlayerBinding;\n\n"
                f"    move-result-object {tmp}\n\n"
                f"    invoke-virtual {{{tmp}}}, Lmiui/systemui/controlcenter/panel/main/media/"
                "MediaPlayerController$GenericMediaPlayerBinding;->getRoot()"
                "Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerPanel;\n\n"
                f"    move-result-object {tmp}\n\n"
                f"    invoke-static {{{tmp}, {zero}}}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
                "updateArtwork(Lmiui/systemui/controlcenter/panel/main/media/MediaPlayerPanel;"
                "Landroid/graphics/Bitmap;)V"
            )
            return block[: m.end(1)] + snip + block[m.end(1) :], "applied"

        txt, st = _patch_method(orig, r"\binvokeSuspend\(Ljava/lang/Object;\)Ljava/lang/Object;", _tf_coro)
        _record(summary, st, "MediaPlayerViewHolder$updateMetaData$1$1.invokeSuspend")
        _save_if_changed(meta_coro, orig, txt)

    # 3) MediaPanelController (onSecondaryVisible + prepareShow + optional setContentBgRadius)
    orig_pc = panel_ctrl.read_text(encoding="utf-8", errors="ignore")
    txt_pc = orig_pc

    def _tf_sec_vis(block: str) -> tuple[str, str]:
        if "MediaArtBlurHelper;->syncDetailPanelFromViewModel" in block:
            return block, "already"
        pat = re.compile(
            r"(invoke-super \{p0, p1, p2\}, Lmiui/systemui/controlcenter/panel/secondary/"
            r"SecondaryPanelControllerBase;->onSecondaryVisible\(ZZ\)V)"
        )
        if not pat.search(block):
            return block, "unmatched"
        block = _ensure_min_locals(block, 1)
        new_b = pat.sub(
            r"\1\n\n"
            r"    if-eqz p1, :cond_ur_vis_skip\n\n"
            r"    invoke-virtual {p0}, Lmiui/systemui/controlcenter/panel/secondary/media/"
            r"MediaPanelController;->getContentBg()Lmiui/systemui/widget/FrameLayout;\n\n"
            r"    move-result-object v0\n\n"
            r"    invoke-static {v0}, "
            r"Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
            r"syncDetailPanelFromViewModel(Landroid/view/View;)V\n\n"
            r"    :cond_ur_vis_skip",
            block,
            count=1,
        )
        return new_b, "applied"

    txt_pc, st = _patch_method(txt_pc, r"\bonSecondaryVisible\(ZZ\)V", _tf_sec_vis)
    _record(summary, st, "MediaPanelController.onSecondaryVisible")

    def _tf_prep_show(block: str) -> tuple[str, str]:
        if "MediaArtBlurHelper;->syncDetailPanelFromViewModel" in block:
            return block, "already"
        pat = re.compile(
            r"(invoke-super \{p0, p1\}, Lmiui/systemui/controlcenter/panel/secondary/"
            r"SecondaryPanelControllerBase;->prepareShow\("
            r"Lmiui/systemui/controlcenter/panel/secondary/SecondaryParams;\)Z)"
        )
        if not pat.search(block):
            return block, "unmatched"
        block = _ensure_min_locals(block, 1)
        new_b = pat.sub(
            r"    invoke-virtual {p0}, Lmiui/systemui/controlcenter/panel/secondary/media/"
            r"MediaPanelController;->getContentBg()Lmiui/systemui/widget/FrameLayout;\n\n"
            r"    move-result-object v0\n\n"
            r"    invoke-static {v0}, "
            r"Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
            r"syncDetailPanelFromViewModel(Landroid/view/View;)V\n\n"
            r"    \1",
            block,
            count=1,
        )
        return new_b, "applied"

    txt_pc, st = _patch_method(
        txt_pc,
        r"\bprepareShow\(Lmiui/systemui/controlcenter/panel/secondary/MediaPanelParams;\)Z",
        _tf_prep_show,
    )
    _record(summary, st, "MediaPanelController.prepareShow")

    if re.search(r"\.method[^\n]*\bsetContentBgRadius\(F\)V", txt_pc):
        def _tf_bg_rad(block: str) -> tuple[str, str]:
            if "MediaArtBlurHelper;->updateDetailRadius" in block:
                return block, "already"
            block = _ensure_min_locals(block, 1)
            snip = (
                "    invoke-virtual {p0}, Lmiui/systemui/controlcenter/panel/secondary/media/"
                "MediaPanelController;->getContentBg()Lmiui/systemui/widget/FrameLayout;\n\n"
                "    move-result-object v0\n\n"
                "    invoke-static {v0, p1}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
                "updateDetailRadius(Landroid/view/View;F)V"
            )
            res = _insert_before_last_return_void(block, snip)
            return (res, "applied") if res else (block, "unmatched")

        txt_pc, st = _patch_method(txt_pc, r"\bsetContentBgRadius\(F\)V", _tf_bg_rad)
        _record(summary, st, "MediaPanelController.setContentBgRadius")
    _save_if_changed(panel_ctrl, orig_pc, txt_pc)

    # 4) MediaPanelAnimator.frameCallback()V - sync detail art bounds
    panel_anim = _find_smali(
        apk_src_dir, "miui/systemui/controlcenter/panel/secondary/media/MediaPanelAnimator.smali"
    )
    if panel_anim is not None:
        orig = panel_anim.read_text(encoding="utf-8", errors="ignore")

        def _tf_anim(block: str) -> tuple[str, str]:
            if "MediaArtBlurHelper;->syncDetailBounds" in block:
                return block, "already"
            pat = re.compile(
                r"(invoke-virtual \{[^}]+\}, Lmiui/systemui/controlcenter/panel/secondary/media/"
                r"MediaPanelController;->getContentBg\(\)Lmiui/systemui/widget/FrameLayout;"
                r"\s+move-result-object (?P<bg>[vp]\d+)"
                r"(?:.(?!\.end method)){0,400}?"
                r"invoke-virtual \{(?P=bg), [vp]\d+, [vp]\d+, (?P<w>[vp]\d+), (?P<h>[vp]\d+)\}, "
                r"Landroid/widget/FrameLayout;->setLeftTopRightBottom\(IIII\)V)",
                re.S,
            )
            m = pat.search(block)
            if not m:
                return block, "unmatched"
            bg, w, h = m.group("bg"), m.group("w"), m.group("h")
            snip = (
                f"\n\n    invoke-static {{{bg}, {w}, {h}}}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
                "syncDetailBounds(Landroid/view/View;II)V"
            )
            return block[: m.end(1)] + snip + block[m.end(1) :], "applied"

        txt, st = _patch_method(orig, r"\bframeCallback\(\)V", _tf_anim)
        _record(summary, st, "MediaPanelAnimator.frameCallback")
        _save_if_changed(panel_anim, orig, txt)

    # 5) MiPlayExtentionsKt.setItemViewBlurAndBackground(Landroid/view/View;Z)V
    miplay_ext = _find_smali(apk_src_dir, "com/android/systemui/MiPlayExtentionsKt.smali")
    if miplay_ext is not None:
        orig = miplay_ext.read_text(encoding="utf-8", errors="ignore")

        def _tf_ext(block: str) -> tuple[str, str]:
            if "MediaDetailUiHelper;->styleDeviceItem" in block:
                return block, "already"
            block, old_n = _bump_locals(block, 1)
            if old_n >= 16:
                return block, "locals_overflow"
            v_sel = f"v{old_n}"
            block = _insert_after_locals(block, f"    move {v_sel}, p1")
            # A16 ColorBlendToken branch (optional; A17 uses MaterialBackgroundExt)
            tok_pat = re.compile(
                r"(invoke-virtual \{[^}]+\}, Lmiui/systemui/util/MiuiColorBlendToken;->"
                r"getCC_DETAIL_PANEL_LIST_ISSELECTED_BLEND_COLORS\(\)Lmiuix/theme/token/ColorBlendToken;"
                r"\s+move-result-object (?P<tok>[vp]\d+))"
            )
            if tok_pat.search(block) and "getSelectedDeviceBlendToken" not in block:
                block = tok_pat.sub(
                    lambda m: (
                        m.group(1)
                        + "\n\n    invoke-static {v0, "
                        + m.group("tok")
                        + "}, Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->"
                        + "getSelectedDeviceBlendToken(Landroid/content/Context;Lmiuix/theme/token/ColorBlendToken;)"
                        + "Lmiuix/theme/token/ColorBlendToken;\n\n    move-result-object "
                        + m.group("tok")
                    ),
                    block,
                    count=1,
                )
            snip = (
                f"    invoke-static {{p0, {v_sel}}}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->"
                "styleDeviceItem(Landroid/view/View;Z)V"
            )
            res = _insert_before_last_return_void(block, snip)
            return (res, "applied") if res else (block, "unmatched")

        txt, st = _patch_method(orig, r"\bsetItemViewBlurAndBackground\(Landroid/view/View;Z\)V", _tf_ext)
        _record(summary, st, "MiPlayExtentionsKt.setItemViewBlurAndBackground")
        _save_if_changed(miplay_ext, orig, txt)

    # 6) MiPlayVolumeBar.onDraw
    vol_bar = _find_smali(apk_src_dir, "com/android/systemui/MiPlayVolumeBar.smali")
    if vol_bar is not None:
        orig = vol_bar.read_text(encoding="utf-8", errors="ignore")
        if "MediaDetailUiHelper;->drawVolumeBar" in orig:
            _record(summary, "already", "MiPlayVolumeBar.onDraw")
        elif re.search(r"\.method[^\n]*\bonDraw\(Landroid/graphics/Canvas;\)V", orig):
            _record(summary, "existing_ondraw", "MiPlayVolumeBar.onDraw")
        else:
            super_cls = _read_super_class(orig)
            method_code = (
                "\n.method protected declared-synchronized onDraw(Landroid/graphics/Canvas;)V\n"
                "    .locals 1\n\n"
                "    monitor-enter p0\n\n"
                "    :try_start_0\n"
                "    invoke-static {p0, p1}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->"
                "drawVolumeBar(Lcom/android/systemui/MiPlayVolumeBar;Landroid/graphics/Canvas;)Z\n\n"
                "    move-result v0\n\n"
                "    if-nez v0, :cond_0\n\n"
                f"    invoke-super {{p0, p1}}, {super_cls}->onDraw(Landroid/graphics/Canvas;)V\n"
                "    :try_end_0\n"
                "    .catchall {:try_start_0 .. :try_end_0} :catchall_0\n\n"
                "    :cond_0\n"
                "    monitor-exit p0\n\n"
                "    return-void\n\n"
                "    :catchall_0\n"
                "    move-exception p1\n\n"
                "    monitor-exit p0\n\n"
                "    throw p1\n"
                ".end method\n"
            )
            txt = orig.rstrip() + "\n" + method_code
            _save_if_changed(vol_bar, orig, txt)
            _record(summary, "applied", "MiPlayVolumeBar.onDraw")

    # 7) MiPlaySeekBar.onDraw
    seek_bar = _find_smali(apk_src_dir, "com/android/systemui/MiPlaySeekBar.smali")
    if seek_bar is not None:
        orig = seek_bar.read_text(encoding="utf-8", errors="ignore")
        if "MediaDetailUiHelper;->drawSquigglySeekBar" in orig:
            _record(summary, "already", "MiPlaySeekBar.onDraw")
        elif re.search(r"\.method[^\n]*\bonDraw\(Landroid/graphics/Canvas;\)V", orig):
            _record(summary, "existing_ondraw", "MiPlaySeekBar.onDraw")
        else:
            super_cls = _read_super_class(orig)
            method_code = (
                "\n.method public declared-synchronized onDraw(Landroid/graphics/Canvas;)V\n"
                "    .locals 1\n\n"
                "    monitor-enter p0\n\n"
                "    :try_start_0\n"
                "    invoke-static {p0, p1}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->"
                "drawSquigglySeekBar(Lcom/android/systemui/MiPlaySeekBar;Landroid/graphics/Canvas;)Z\n\n"
                "    move-result v0\n\n"
                "    if-nez v0, :cond_0\n\n"
                f"    invoke-super {{p0, p1}}, {super_cls}->onDraw(Landroid/graphics/Canvas;)V\n"
                "    :try_end_0\n"
                "    .catchall {:try_start_0 .. :try_end_0} :catchall_0\n\n"
                "    :cond_0\n"
                "    monitor-exit p0\n\n"
                "    return-void\n\n"
                "    :catchall_0\n"
                "    move-exception p1\n\n"
                "    monitor-exit p0\n\n"
                "    throw p1\n"
                ".end method\n"
            )
            txt = orig.rstrip() + "\n" + method_code
            _save_if_changed(seek_bar, orig, txt)
            _record(summary, "applied", "MiPlaySeekBar.onDraw")

    # 8) QSControlMiPlayDetailHeader (init + setCover + setCoverRadius)
    detail_hdr = _find_smali(apk_src_dir, "com/android/systemui/QSControlMiPlayDetailHeader.smali")
    if detail_hdr is not None:
        orig = detail_hdr.read_text(encoding="utf-8", errors="ignore")
        txt = orig

        def _tf_hdr_init(block: str) -> tuple[str, str]:
            if "MediaDetailUiHelper;->styleHeader" in block:
                return block, "already"
            snip = (
                "    invoke-static {p0}, "
                "Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->"
                "styleHeader(Lcom/android/systemui/QSControlMiPlayDetailHeader;)V"
            )
            res = _insert_before_last_return_void(block, snip)
            return (res, "applied") if res else (block, "unmatched")

        txt, st = _patch_method(txt, r"private final init\(\)V", _tf_hdr_init)
        _record(summary, st, "QSControlMiPlayDetailHeader.init")

        def _tf_hdr_cover(block: str) -> tuple[str, str]:
            if "MediaArtBlurHelper;->updateDetailPanelFromHeader" in block:
                return block, "already"
            pat = re.compile(
                r"(iput-boolean [vp]\d+, p0, Lcom/android/systemui/QSControlMiPlayDetailHeader;->hasCover:Z)"
            )
            if not pat.search(block):
                return block, "unmatched"
            new_b = pat.sub(
                r"\1\n\n    invoke-static {p0, p1}, "
                r"Lmiui/systemui/controlcenter/panel/main/media/MediaArtBlurHelper;->"
                r"updateDetailPanelFromHeader(Landroid/view/View;Landroid/graphics/Bitmap;)V",
                block,
                count=1,
            )
            return new_b, "applied"

        txt, st = _patch_method(txt, r"\bsetCover\(Landroid/graphics/Bitmap;ZZ\)V", _tf_hdr_cover)
        _record(summary, st, "QSControlMiPlayDetailHeader.setCover")

        def _tf_hdr_rad(block: str) -> tuple[str, str]:
            if "MediaDetailUiHelper;->updateHeaderCoverRadius" in block:
                return block, "already"
            pat = re.compile(
                r"(iput p1, p0, Lcom/android/systemui/QSControlMiPlayDetailHeader;->coverRadius:F)"
            )
            if not pat.search(block):
                return block, "unmatched"
            new_b = pat.sub(
                r"\1\n\n    invoke-static {p0, p1}, "
                r"Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->"
                r"updateHeaderCoverRadius(Lcom/android/systemui/QSControlMiPlayDetailHeader;F)V",
                block,
                count=1,
            )
            return new_b, "applied"

        txt, st = _patch_method(txt, r"\bsetCoverRadius\(F\)V", _tf_hdr_rad)
        _record(summary, st, "QSControlMiPlayDetailHeader.setCoverRadius")
        _save_if_changed(detail_hdr, orig, txt)

    return summary
