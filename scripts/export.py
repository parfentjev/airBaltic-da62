"""Run inside GIMP 3 via make build."""

import os
import shutil
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from gi.repository import Gimp, Gio

TEXTURES = {
    "engn1": ("bc1", 2048),
    "engn2": ("bc1", 2048),
    "fuselage": ("bc1", 4096),
    "prop": ("bc1", 1024),
    "wings_ALPHA": ("bc3", 4096),
}


def export_texture(name, compression, size, destination):
    source = Path("src/objects") / f"{name}.xcf"
    image = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path(str(source.resolve())))
    try:
        layer = image.merge_visible_layers(Gimp.MergeType.CLIP_TO_IMAGE)
        image.set_selected_layers([layer])
        procedure = Gimp.get_pdb().lookup_procedure("file-dds-export")
        config = procedure.create_config()
        choices = Gimp.param_spec_choice_get_choice(config.find_property("compression-format"))
        # Some GIMP versions include punctuation in the compression identifiers.
        nick = next(n for n in choices.list_nicks() if n.strip(" ,") == compression)
        config.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
        config.set_property("image", image)
        config.set_property("file", Gio.File.new_for_path(str(destination)))
        config.set_property("compression-format", nick)
        config.set_property("mipmaps", "generate")
        config.set_property("save-type", "layer")
        if procedure.run(config).index(0) != Gimp.PDBStatusType.SUCCESS:
            raise RuntimeError(f"DDS export failed for {source}")
    finally:
        image.delete()

    with destination.open("rb") as stream:
        header = stream.read(128)
    expected = b"DXT5" if compression == "bc3" else b"DXT1"
    if (header[:4] != b"DDS " or header[84:88] != expected
            or struct.unpack_from("<II8xI", header, 12) != (size, size, size.bit_length())):
        raise ValueError(f"Unexpected DDS format, dimensions, or mipmap count for {name}")
    print(f"Exported {name}.dds")


archive = Path(os.environ["ARCHIVE"]).resolve()
with TemporaryDirectory(dir=archive.parent) as temp:
    root = Path(temp)
    livery = root / "airBaltic - ES-DAZ"
    shutil.copytree("resources", livery)
    for name, (compression, size) in TEXTURES.items():
        export_texture(name, compression, size, livery / "objects" / f"{name}.dds")

    with ZipFile(root / archive.name, "w", ZIP_DEFLATED) as package:
        for path in sorted(livery.rglob("*")):
            if path.is_file():
                package.write(path, path.relative_to(root))
    (root / archive.name).replace(archive)
print(f"Built {archive}")
