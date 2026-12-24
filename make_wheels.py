# Packs three installed Python packages into the folder "wheels", for the live demo.
# A wheel is a zip file with a Python package. The demo loads these from our own page.
# Run it again after you change a version in requirements.txt:  python make_wheels.py

import base64
import hashlib
import zipfile
from importlib.metadata import distribution

from config import PROJECT_FOLDER

PACKAGES = ["pdfplumber", "pdfminer.six", "rank-bm25"]  # stlite does not have these three
NOT_NEEDED = "pdfminer/cmap/"  # Letter tables for Chinese, Japanese and Korean: 6 MB for every visitor


def main():
    """Make one wheel file per package."""
    (PROJECT_FOLDER / "wheels").mkdir(exist_ok=True)
    for name in PACKAGES:
        path = make_wheel(name)
        print(f"{path.name}: {path.stat().st_size / 1_000_000:.1f} MB")


def make_wheel(name):
    """Pack one installed package into a wheel file. Return the path of the file."""
    package = distribution(name)
    file_name = f"{name.replace('.', '_').replace('-', '_')}-{package.version}-py3-none-any.whl"
    path = PROJECT_FOLDER / "wheels" / file_name
    record = []  # The list of files, which every wheel must contain
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as wheel:
        for file in sorted(package.files):
            inside = file.as_posix()
            if inside.startswith(("..", NOT_NEEDED)) or "__pycache__" in inside:
                continue  # Skip programs, big tables and temporary files
            if inside.endswith(".dist-info/RECORD"):
                record_path = inside  # We write our own list at the end
                continue
            content = file.locate().read_bytes()
            if inside.endswith(".dist-info/METADATA"):
                content = remove_requirements(content)
            wheel.writestr(inside, content)
            record.append(f"{inside},sha256={make_checksum(content)},{len(content)}")
        wheel.writestr(record_path, "\n".join([*record, f"{record_path},,"]) + "\n")
    return path


def remove_requirements(metadata):
    """Remove the list of needed packages. index.html names them, in versions that a browser has."""
    lines = metadata.decode("utf-8").splitlines(keepends=True)
    return "".join(line for line in lines if not line.startswith("Requires-Dist:")).encode("utf-8")


def make_checksum(content):
    """Return the checksum of a file in the form that the wheel format wants."""
    return base64.urlsafe_b64encode(hashlib.sha256(content).digest()).rstrip(b"=").decode()


if __name__ == "__main__":
    main()
