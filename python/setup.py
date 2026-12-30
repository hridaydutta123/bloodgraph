"""Bundles the bloodgraph binary.

BLOODGRAPH_BIN  the binary (default ../bloodgraph)
BLOODGRAPH_TAG  the wheel's platform tag (default manylinux_2_34_x86_64)
"""
import os, re, shutil
from setuptools import Distribution, setup
from setuptools.command.bdist_wheel import bdist_wheel

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
source = os.environ.get("BLOODGRAPH_BIN", os.path.join(root, "bloodgraph"))
tag = os.environ.get("BLOODGRAPH_TAG", "manylinux_2_34_x86_64")
folder = os.path.join(here, "src", "bloodgraph", "bin")
shutil.rmtree(folder, ignore_errors=True)
os.makedirs(folder)
binary = os.path.join(folder, "bloodgraph.exe" if tag.startswith("win") else "bloodgraph")
shutil.copyfile(source, binary)
os.chmod(binary, 0o755)
with open(os.path.join(root, "package.blood")) as f:
    version = re.search(r'version: "([^"]+)"', f.read())[1]


class Wheel(bdist_wheel):
    def get_tag(self):  # works with any Python 3
        return "py3", "none", tag


class Binary(Distribution):
    def has_ext_modules(self):  # installs with the platform-specific files
        return True


setup(version=version, distclass=Binary, cmdclass={"bdist_wheel": Wheel})
