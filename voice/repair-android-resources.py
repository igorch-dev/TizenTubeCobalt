"""List the pinned upstream shell locales in the Android resource target."""
import pathlib
import sys

project = pathlib.Path(sys.argv[1]).resolve()
shell = project / "cobalt/shell/android"
build = shell / "BUILD.gn"
names = ["de", "es", "fr", "it", "pl", "pl-rSP", "szl"]
files = [f"java/res/values-{name}/strings.xml" for name in names]
if not all((shell / source).is_file() for source in files):
    raise SystemExit("Expected pinned Cobalt locale resources are missing")
src = build.read_text(encoding="utf-8")
start_anchor = 'android_resources("cobalt_shell_java_resources") {'
end_anchor = 'android_library("cobalt_shell_java") {'
if src.count(start_anchor) != 1 or src.count(end_anchor) != 1:
    raise SystemExit("Unexpected Android build targets")
start = src.index(start_anchor)
end = src.index(end_anchor, start)
target = src[start:end]
insert_after = '    "java/res/values/strings.xml",\n'
if target.count(insert_after) != 1:
    raise SystemExit("Unexpected Android resource sources")
present = [target.count(f'"{p}"') for p in files]
if present == [1] * len(files):
    print("Cobalt shell locale resource list already complete.")
elif not any(present):
    added = "".join(f'    "{p}",\n' for p in files)
    build.write_text(src[:start] + target.replace(insert_after, insert_after + added) + src[end:], encoding="utf-8", newline="\n")
    print("Registered seven existing Cobalt shell locale resources.")
else:
    raise SystemExit("Inconsistent Android resource sources")
