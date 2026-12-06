#!/usr/bin/env python3
"""Packs the Android notification library (see build.sh), or describes one that is packed.

    pack.py <source folder> <folder of compiled classes> <out.aar>
    pack.py --describe <an.aar>

An .aar is a zip: the manifest, the classes in a jar (a zip again), the pictures, and the rules
for shrinking. Every file goes in with the same date and in the same order, so the same source
gives the same file.

--describe prints what matters in one, a line each: the files other than the classes with a
checksum of what they hold, and each class with its fields and methods (their names and types,
not their code: two Java compilers can write the same code a little differently).
"""
import hashlib
import io
import struct
import sys
import zipfile

WHEN = (2026, 1, 1, 0, 0, 0)


def add(archive, name, data):
    info = zipfile.ZipInfo(name, WHEN)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    archive.writestr(info, data)


def pack(source, classes, out):
    import os
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as jar:
        found = []
        for folder, _, files in os.walk(classes):
            for name in files:
                if name.endswith(".class"):
                    path = os.path.join(folder, name)
                    found.append((os.path.relpath(path, classes).replace(os.sep, "/"), path))
        for name, path in sorted(found):
            with open(path, "rb") as handle:
                add(jar, name, handle.read())
    with zipfile.ZipFile(out, "w") as aar:
        for name in ("AndroidManifest.xml", "proguard.txt"):
            with open(os.path.join(source, name), "rb") as handle:
                add(aar, name, handle.read())
        add(aar, "classes.jar", inner.getvalue())
        pictures = os.path.join(source, "res")
        names = []
        for folder, _, files in sorted(os.walk(pictures)):
            for name in sorted(files):
                path = os.path.join(folder, name)
                with open(path, "rb") as handle:
                    add(aar, "res/" + os.path.relpath(path, pictures).replace(os.sep, "/"), handle.read())
                # (What Android's build tools expect a library to list: each picture's kind and name.)
                names.append("int %s %s 0x0" % (os.path.basename(folder).split("-")[0], os.path.splitext(name)[0]))
        add(aar, "R.txt", ("\n".join(sorted(names)) + "\n").encode())


def members(data):
    """The fields and methods of a compiled class, as 'name descriptor' lines."""
    at = 8
    count = struct.unpack(">H", data[at:at + 2])[0]
    at += 2
    pool = [None] * count
    i = 1
    while i < count:
        tag = data[at]
        if tag == 1:
            size = struct.unpack(">H", data[at + 1:at + 3])[0]
            pool[i] = data[at + 3:at + 3 + size].decode("utf-8", "replace")
            at += 3 + size
        elif tag in (5, 6):
            at += 9
            i += 1
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
            at += 5
        elif tag in (7, 8, 16, 19, 20):
            at += 3
        elif tag == 15:
            at += 4
        else:
            raise ValueError("an unknown kind of constant: %d" % tag)
        i += 1
    at += 6
    interfaces = struct.unpack(">H", data[at:at + 2])[0]
    at += 2 + 2 * interfaces
    out = []
    for kind in ("field", "method"):
        number = struct.unpack(">H", data[at:at + 2])[0]
        at += 2
        for _ in range(number):
            _, name, descriptor, attributes = struct.unpack(">HHHH", data[at:at + 8])
            at += 8
            for _ in range(attributes):
                size = struct.unpack(">I", data[at + 2:at + 6])[0]
                at += 6 + size
            if not pool[name].startswith(("lambda$", "access$", "$")):
                out.append("%s %s %s" % (kind, pool[name], pool[descriptor]))
    return sorted(out)


def describe(path):
    with zipfile.ZipFile(path) as aar:
        for name in sorted(aar.namelist()):
            data = aar.read(name)
            if name == "classes.jar":
                with zipfile.ZipFile(io.BytesIO(data)) as jar:
                    for inner in sorted(jar.namelist()):
                        print("class " + inner)
                        for line in members(jar.read(inner)):
                            print("  " + line)
            else:
                print("file %s %s" % (name, hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--describe":
        describe(sys.argv[2])
    elif len(sys.argv) == 4:
        pack(*sys.argv[1:])
    else:
        sys.exit(__doc__)
