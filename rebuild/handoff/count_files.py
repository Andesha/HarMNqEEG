import collections, sys, zipfile
counts = collections.Counter()
for name in zipfile.ZipFile(sys.argv[1]).namelist():
    parts = name.split("/")
    if parts[0] == "fsroot" and len(parts) > 2 and parts[1] not in (".META", ".matlab", "toolbox"):
        counts["/".join(parts[2:-1]) or "(top level)"] += 1
for folder, n in sorted(counts.items()):
    print(n, folder)
