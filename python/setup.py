"""Bundles the bloodgraph binary (BLOODGRAPH_BIN, default ../bloodgraph)."""
import os, re, shutil
from setuptools import Distribution, setup
from setuptools.command.bdist_wheel import bdist_wheel

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
binary = os.path.join(here, "src", "bloodgraph", "bin", "bloodgraph")
source = os.environ.get("BLOODGRAPH_BIN", os.path.join(root, "bloodgraph"))
os.makedirs(os.path.dirname(binary), exist_ok=True)
shutil.copyfile(source, binary)
os.chmod(binary, 0o755)
with open(os.path.join(root, "package.blood")) as f:
    version = re.search(r'version: "([^"]+)"', f.read())[1]


class Wheel(bdist_wheel):
    def get_tag(self):  # any Python 3; the binary needs glibc 2.34 on x86-64
        return "py3", "none", "manylinux_2_34_x86_64"


class Binary(Distribution):
    def has_ext_modules(self):  # installs with the platform-specific files
        return True


setup(version=version, distclass=Binary, cmdclass={"bdist_wheel": Wheel})
