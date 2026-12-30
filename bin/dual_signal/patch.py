"""Inject the HyperOS dual-SIM renderer into the verified SystemUI call sites."""
import argparse
import json
from pathlib import Path
import re
import shutil


HELPER = "Lcom/mod/dualsignal/DualSignal;"
DEBUG_LINES = r"(?:[ \t]*\n|    \.line \d+\n)*"


class UnsupportedLayout(ValueError):
    """SystemUI does not expose a compatible set of hook sites."""


TARGETS = {
    "notify": "com/android/systemui/statusbar/connectivity/MobileSignalController.smali",
    "subs": "com/android/systemui/statusbar/connectivity/NetworkControllerImpl.smali",
    "binder": "com/android/systemui/statusbar/pipeline/mobile/ui/binder/MiuiMobileIconBinder.smali",
    "visible": "com/android/systemui/statusbar/pipeline/mobile/ui/binder/MiuiMobileIconBinder$bind$1$1$1$1.smali",
    "modern": "com/android/systemui/statusbar/pipeline/shared/ui/view/ModernStatusBarView.smali",
}


def class_file(decoded, suffix):
    matches = [p for p in decoded.rglob(Path(suffix).name)
               if p.as_posix().endswith(suffix)]
    if len(matches) != 1:
        raise UnsupportedLayout(f"Expected exactly one {suffix}, found {len(matches)}")
    return matches[0]


def method_span(source, marker):
    start = source.find(marker)
    if start < 0:
        raise UnsupportedLayout("Missing method: " + marker)
    end = source.find(".end method", start)
    if end < 0:
        raise UnsupportedLayout("Unterminated method: " + marker)
    return start, end + len(".end method")


def update_method(source, marker, updater):
    start, end = method_span(source, marker)
    original = source[start:end]
    updated = updater(original)
    if updated == original:
        return source, False
    return source[:start] + updated + source[end:], True


def after_locals(method, code):
    updated, count = re.subn(r"(\n    \.locals \d+\n)", r"\1\n" + code + "\n", method, count=1)
    if not count:
        raise UnsupportedLayout("Missing locals declaration for dual-SIM hook")
    return updated


def after_annotations(method, code):
    ends = list(re.finditer(r"\n    \.end annotation\n", method))
    if ends:
        pos = ends[-1].end()
        return method[:pos] + "\n" + code + "\n" + method[pos:]
    return after_locals(method, code)


def bind_mobile_view(method):
    """Register the root before the stock method uses its local registers."""
    call = f"{HELPER}->onViewBound(Landroid/view/ViewGroup;I)V"
    hook = (f"    move-object/from16 v1, p0\n\n"
            f"    const/4 v0, 0x0\n\n"
            f"    invoke-static {{v1, v0}}, {call}")
    if hook in method:
        return method
    if call in method:
        # Repair APKs already built with the hook after the constructor's
        # argument move. Keep the original move and all of its registers.
        old_hook = re.compile(
            r"(?m)(^    move-object/from16 v2, p0\n)" + DEBUG_LINES
            + r"    const/4 v0, 0x0\n" + DEBUG_LINES
            + r"    invoke-static \{v2, v0\}, " + re.escape(call) + r"\n"
        )
        method, count = old_hook.subn(r"\1", method)
        if count != 1 or call in method:
            raise UnsupportedLayout("Unrecognized existing dual-SIM bind hook")
    locals_match = re.search(r"(?m)^    \.locals (\d+)$", method)
    if not locals_match or int(locals_match[1]) < 2:
        raise UnsupportedLayout("Dual-SIM bind requires two entry locals")
    return after_annotations(method, hook)


def adjust_type_top(method):
    """Hook the dimension feeding topMargin, independent of Xiaomi resource IDs.

    The known layout subtracts half the drawable height from a resource pixel
    size, then writes that same register to topMargin. Require this complete
    def/use chain; never guess that the first dimension belongs to the top edge.
    """
    if f"{HELPER}->adjustTypeTop" in method:
        return method
    signature = re.fullmatch(r"\.method public static updateMobileTypeLayoutParams\("
                             r"(Lcom/(?:miui|android)/systemui/statusbar/views/MobileTypeDrawable;)"
                             r"Ljava/lang/String;Landroid/widget/ImageView;\)V", method.splitlines()[0])
    if not signature:
        raise UnsupportedLayout("Unexpected mobile-type layout signature")
    drawable = signature[1]
    instructions = []
    offset = 0
    for line in method.splitlines(keepends=True):
        code = line.split('#', 1)[0].strip()
        if code and not code.startswith(('.', ':')):
            instructions.append((code, offset, offset + len(line)))
        offset += len(line)
    stores = [(index, re.fullmatch(
        r'iput ([vp]\d+), [vp]\d+, Landroid/view/ViewGroup\$MarginLayoutParams;->topMargin:I', code))
        for index, (code, _, _) in enumerate(instructions)]
    stores = [(index, hit[1]) for index, hit in stores if hit]
    if len(stores) != 1:
        raise UnsupportedLayout("Could not uniquely locate the mobile-type topMargin store")
    store_index, top = stores[0]
    def writes_register(code, register):
        opcode = code.split(' ', 1)[0]
        if opcode.startswith(('invoke-', 'if-', 'iput', 'sput', 'aput', 'return',
                              'throw', 'monitor-', 'goto', 'packed-switch',
                              'sparse-switch', 'fill-array-data')):
            return False
        return re.match(r'\S+ '+re.escape(register)+r'(?:,|$)', code) is not None

    candidates = []
    for index in range(store_index - 1):
        code = instructions[index][0]
        if not re.fullmatch(r'invoke-virtual(?:/range)? \{[^}]+\}, '
                            r'Landroid/content/res/Resources;->getDimensionPixelSize\(I\)I', code):
            continue
        if instructions[index + 1][0] != 'move-result ' + top:
            continue
        writes = []
        for position in range(index + 2, store_index):
            body = instructions[position][0]
            # DEX destination is the first operand except for these read-only
            # instruction families. Include move-result and arithmetic writes.
            if writes_register(body, top):
                writes.append(position)
        if len(writes) != 1:
            continue
        subtract = re.fullmatch(r'sub-int/2addr '+re.escape(top)+r', ([vp]\d+)', instructions[writes[0]][0])
        if not subtract:
            continue
        definitions = [(i, body) for i, (body, _, _) in enumerate(instructions[:writes[0]])
                       if writes_register(body, subtract[1])]
        half = re.fullmatch(r'div-int/lit8 '+re.escape(subtract[1])+r', ([vp]\d+), 0x2', definitions[-1][1]) if definitions else None
        if not half:
            continue
        heights = [body for body, _, _ in instructions[:definitions[-1][0]] if writes_register(body, half[1])]
        if not heights or heights[-1] != f'iget {half[1]}, p0, {drawable}->mHeight:I':
            continue
        candidates.append(instructions[index + 1][2])
    if len(candidates) != 1:
        raise UnsupportedLayout("Could not locate the mobile-type top offset feeding topMargin")
    locals_match = re.search(r'(?m)^\s*\.locals (\d+)\s*$', method)
    if not locals_match:
        raise UnsupportedLayout("Unexpected mobile-type registers declaration")
    locals_count = int(locals_match[1])
    value_register = int(top[1:]) + (locals_count if top.startswith('p') else 0)
    if max(value_register, locals_count + 2) > 15:
        raise UnsupportedLayout("Mobile-type hook operands exceed invoke-static register range")
    pos = candidates[0]
    code = (f"\n    invoke-static {{{top}, p2}}, {HELPER}->adjustTypeTop(ILandroid/view/View;)I\n\n"
            f"    move-result {top}\n")
    return method[:pos] + code + method[pos:]


def filter_visibility(method):
    if f"{HELPER}->filterVisible" in method:
        return method
    declaration = re.search(r"(?m)^    \.locals (\d+)$", method)
    if not declaration or int(declaration[1]) + 3 > 15:
        raise UnsupportedLayout("Unexpected visibility collector register layout")
    local_count = int(declaration[1])
    if any(int(register) >= local_count for register in re.findall(r"\bv(\d+)\b", method)):
        raise UnsupportedLayout("Visibility collector aliases parameters as locals")
    # HyperOS 3 stores the first Boolean in p2; HyperOS 4 uses v0.
    # Leave the later read of the Pair's Boolean for the stock removal animation.
    value = re.search(r"(?m)^    invoke-virtual \{[vp]\d+\}, Ljava/lang/Boolean;->booleanValue\(\)Z\n"
                      + DEBUG_LINES + r"    move-result ([vp]\d+)\n", method)
    if not value:
        raise UnsupportedLayout("Could not locate visibility boolean")
    register = value[1]
    scratch = f"v{local_count}"
    owner = TARGETS["visible"].removesuffix(".smali")
    code = (f"\n    iget-object {scratch}, p0, L{owner};->$view:Landroid/view/ViewGroup;\n\n"
            f"    invoke-static {{{scratch}, {register}}}, {HELPER}->filterVisible(Landroid/view/ViewGroup;Z)Z\n\n"
            f"    move-result {register}\n")
    return (method[:declaration.start(1)] + str(local_count + 1)
            + method[declaration.end(1):value.end()] + code + method[value.end():])


def payload_root(decoded):
    if (decoded / "smali" / "classes").is_dir():
        roots = [p for p in (decoded / "smali").iterdir()
                 if p.is_dir() and re.fullmatch(r"classes(?:\d+)?", p.name)]
        numbers = [1 if p.name == "classes" else int(p.name[7:]) for p in roots]
        return decoded / "smali" / f"classes{max(numbers, default=1) + 1}"
    roots = [p for p in decoded.iterdir()
             if p.is_dir() and re.fullmatch(r"smali(?:_classes\d+)?", p.name)]
    numbers = [1 if p.name == "smali" else int(p.name[13:]) for p in roots]
    return decoded / f"smali_classes{max(numbers, default=1) + 1}"


def patch(decoded, payload=None):
    decoded = Path(decoded)
    payload = Path(payload) if payload else Path(__file__).resolve().parent / "smali"
    helpers = sorted((payload / "com/mod/dualsignal").glob("*.smali"))
    if not helpers or not (payload / "com/mod/dualsignal/DualSignal.smali").is_file():
        raise ValueError("Missing dual-signal helper payload")

    files = {name: class_file(decoded, suffix) for name, suffix in TARGETS.items()}
    sources = {name: path.read_text(encoding="utf-8") for name, path in files.items()}
    changed = set()

    marker = ".method public final notifyListeners(Lcom/android/systemui/statusbar/connectivity/SignalCallback;)V"
    def notify(method):
        if f"{HELPER}->onNotify" in method:
            return method
        return after_locals(method, f"    invoke-static/range {{p0 .. p0}}, {HELPER}->onNotify(Ljava/lang/Object;)V")
    sources["notify"], did = update_method(sources["notify"], marker, notify)
    if did: changed.add("notify")

    marker = ".method public setCurrentSubscriptionsLocked(Ljava/util/List;)V"
    def subscriptions(method):
        if f"{HELPER}->onSubsChanged" not in method:
            method = after_annotations(
                method,
                f"    invoke-static/range {{p0 .. p1}}, {HELPER}->onSubsChanged(Ljava/lang/Object;Ljava/util/List;)V",
            )
        if f"{HELPER}->refreshAll" not in method:
            method = method.replace(
                "    return-void",
                f"    invoke-static {{}}, {HELPER}->refreshAll()V\n\n    return-void",
            )
        return method
    sources["subs"], did = update_method(sources["subs"], marker, subscriptions)
    if did: changed.add("subs")

    marker = ".method public static final bind(Landroid/view/ViewGroup;"
    sources["binder"], did = update_method(sources["binder"], marker, bind_mobile_view)
    if did: changed.add("binder")

    marker = ".method public static updateMobileTypeLayoutParams("
    sources["binder"], did = update_method(sources["binder"], marker, adjust_type_top)
    if did: changed.add("binder")

    marker = ".method public final onLightDarkTintChanged(IIZ)V"
    if marker not in sources["modern"]:
        marker = ".method public final onDarkChanged(Ljava/util/ArrayList;FIIIZ)V"

    def dark(method):
        if f"{HELPER}->onDarkView" in method:
            return method
        bindings = list(re.finditer(
            r"(?m)^    invoke-virtual \{p0\}, Lcom/android/systemui/statusbar/pipeline/shared/ui/view/"
            r"ModernStatusBarView;->getBinding\$[^\n]+\n" + DEBUG_LINES
            + r"    move-result-object ([vp]\d+)\n" + DEBUG_LINES
            + r"    invoke-interface \{\1, ([vp]\d+), ([vp]\d+), ([vp]\d+)\}, "
            r"Lcom/android/systemui/statusbar/pipeline/shared/ui/binder/ModernStatusBarViewBinding;"
            r"->onDarkChanged\(IZZ\)V",
            method,
        ))
        if len(bindings) != 1:
            raise UnsupportedLayout("Could not locate ModernStatusBarView binding lookup")
        binding = bindings[0]
        pos = binding.start()
        color, use_tint, light = binding.group(2, 3, 4)
        code = (f"    invoke-static {{p0, {color}, {use_tint}, {light}}}, {HELPER}"
                "->onDarkView(Landroid/view/View;IZZ)V\n\n")
        return method[:pos] + code + method[pos:]
    sources["modern"], did = update_method(sources["modern"], marker, dark)
    if did: changed.add("modern")

    marker = ".method public final isIconVisible()Z"
    def icon_visible(method):
        if f"{HELPER}->filterIconVisible" in method:
            return method
        method, count = re.subn(r"(\n    \.locals )1(\n)", r"\g<1>2\2\n    move-object v1, p0\n", method, count=1)
        if count != 1:
            raise UnsupportedLayout("Unexpected isIconVisible register layout")
        method, count = re.subn(
            r"(    return p0)",
            f"    invoke-static {{v1, p0}}, {HELPER}->filterIconVisible(Landroid/view/View;Z)Z\n\n"
            "    move-result p0\n\n\\1",
            method,
        )
        if count not in (1, 2) or count != len(re.findall(r"(?m)^    return \S+$", method)):
            raise UnsupportedLayout("Unexpected isIconVisible return layout")
        return method
    sources["modern"], did = update_method(sources["modern"], marker, icon_visible)
    if did: changed.add("modern")

    marker = ".method public final emit(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;"
    sources["visible"], did = update_method(sources["visible"], marker, filter_visibility)
    if did: changed.add("visible")

    for name in changed:
        files[name].write_text(sources[name], encoding="utf-8", newline="\n")

    existing = list(decoded.rglob("com/mod/dualsignal/DualSignal.smali"))
    destination = existing[0].parents[3] if existing else payload_root(decoded)
    for helper in helpers:
        target = destination / helper.relative_to(payload)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(helper, target)

    return {
        "payload": True,
        "files": len(changed),
        "hooks": 7,
        "changed": [str(files[name].relative_to(decoded)) for name in sorted(changed)],
        "payload_root": str(destination.relative_to(decoded)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("decoded", type=Path)
    parser.add_argument("--payload", type=Path)
    args = parser.parse_args()
    print(json.dumps(patch(args.decoded, args.payload), indent=2))
