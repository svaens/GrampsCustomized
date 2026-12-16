"""Import a trusted Gramps package into an otherwise empty installation."""
import gzip
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET

dbdir = Path(os.environ["GRAMPS_DATABASE_PATH"])
media = Path("/app/media")
if any(dbdir.iterdir()) or any(media.iterdir()):
    sys.exit("Database or media storage is not empty; refusing to import.")

with tempfile.TemporaryDirectory(prefix="gramps-import-") as temp:
    staging = Path(temp)
    with tarfile.open(sys.argv[1], "r:gz") as archive:
        names = set()
        for item in archive:
            path = PurePosixPath(item.name)
            if (path.is_absolute() or ".." in path.parts or not path.parts
                    or not (item.isfile() or item.isdir()) or item.name in names):
                sys.exit(f"Unsupported or unsafe package entry: {item.name}")
            names.add(item.name)
            dest = staging.joinpath(*path.parts)
            if item.isdir():
                dest.mkdir(parents=True, exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(item) as source, dest.open("xb") as target:
                    shutil.copyfileobj(source, target)
    xml = staging / "data.gramps"
    if not xml.is_file():
        sys.exit("Package does not contain data.gramps.")
    with xml.open("rb") as f:
        compressed = f.read(2) == b"\x1f\x8b"
    with (gzip.open(xml, "rb") if compressed else xml.open("rb")) as f:
        root = ET.parse(f).getroot()
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1] != "file" or "src" not in element.attrib:
            continue
        src = element.attrib["src"]
        path = PurePosixPath(src.replace("\\", "/"))
        if path.is_absolute() or ".." in path.parts or ":" in src:
            sys.exit(f"Media path is not relative and portable: {src}")
        if not staging.joinpath(*path.parts).is_file():
            print(f"Warning: package does not contain media file {src}", file=sys.stderr)

    for item in staging.iterdir():
        if item.name != "data.gramps":
            shutil.move(str(item), str(media / item.name))

    from gramps.gen.config import config
    config.set("database.path", str(dbdir))
    from gramps_webapi.dbmanager import WebDbManager
    WebDbManager(name=os.environ["GRAMPSWEB_TREE"])
    import gramps.grampsapp as app
    # Exporting forces headless mode and provides a check that the tree opens.
    exported = staging / "verification.gramps"
    sys.argv = ["gramps", "-O", os.environ["GRAMPSWEB_TREE"], "-i", str(xml),
                "-e", str(exported)]
    try:
        app.main()
    except SystemExit as exc:
        if exc.code not in (0, None):
            raise
    if not exported.is_file() or not exported.stat().st_size:
        sys.exit("Import verification failed; storage may contain partial data.")
    with gzip.open(exported, "rb") as f:
        result = ET.parse(f).getroot()
    for kind in ("person", "family", "event", "placeobj", "source", "citation", "object", "note", "repository"):
        before = sum(1 for element in root.iter() if element.tag.rsplit("}", 1)[-1] == kind)
        after = sum(1 for element in result.iter() if element.tag.rsplit("}", 1)[-1] == kind)
        if before != after:
            sys.exit(f"Import verification failed for {kind}: expected {before}, got {after}.")
    print("Import completed. Start Gramps Web and verify your tree and media.")
